"""Independent historical NEPSE comparison. Never imported by the Desk.

Read three pinned public data files, never the authors' executable code or models.
See README.md for estimands, caveats and reproduction.
"""
import argparse
from hashlib import sha1, sha256
from io import BytesIO
import json
from pathlib import Path
from urllib.request import urlopen

import numpy as np
import pandas as pd
import sklearn
from sklearn.linear_model import LinearRegression, LogisticRegression, Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

HERE = Path(__file__).resolve().parent
REV = '6b3701b80b2115290f79ea924df92f4b8a425734'
URL = ('https://raw.githubusercontent.com/sahajrajmalla/nepse-xgboost-forecasting/'
       + REV + '/results/nepse_xgboost_final/')
SOURCES = {
    'processed/nepse_processed_lag_20.csv': '168a2b5bb7f5552677f024c5dcf2b9ebd0bc4fe3',
    'predictions/forecast_expanding_lag20.csv': '928c96fa08a4f04a0c60e1f3faf3871283123aa2',
    'models/best_params_expanding_lag20.json': '79693295ab60cbb34ac2f635acd7711d0e97d3cf',
}
STEP = 20
SEED = 20261223
LAGS = [f'lag_{k}' for k in range(1, 21)]
EXTRAS = ['vol_5', 'vol_20', 'rsi_14', 'mean_10', 'std_20']


def read_source(folder, name):
    if folder:
        data = (folder / Path(name).name).read_bytes()
    else:
        with urlopen(URL + name, timeout=60) as f:
            data = f.read()
    data = data.replace(b'\r\n', b'\n').rstrip() + (b'\n' if name.endswith('.csv') else b'')
    if sha1(f'blob {len(data)}\0'.encode() + data).hexdigest() != SOURCES[name]:
        raise ValueError(f'Unexpected public input {name}')
    return data


def features(close):
    """Row t forecasts r_t from information available by close t-1."""
    if not (close.index.is_unique and close.index.is_monotonic_increasing
            and np.isfinite(close).all() and (close > 0).all()):
        raise ValueError('Invalid index series')
    r = np.log(close / close.shift())
    d = close.diff().shift()
    gain = d.clip(lower=0).rolling(14).mean()
    loss = (-d.clip(upper=0)).rolling(14).mean()
    x = pd.DataFrame({name: r.shift(k) for k, name in enumerate(LAGS, 1)})
    x['vol_5'] = r.shift().rolling(5).std()
    x['vol_20'] = r.shift().rolling(20).std()
    x['rsi_14'] = 100 - 100 / (1 + gain / (loss + 1e-8))
    x['mean_10'] = r.shift().rolling(10).mean()
    x['std_20'] = x.vol_20  # Duplicate retained for the matched XGBoost comparison.
    return x.iloc[21:], r.iloc[21:]


def published(frame, saved):
    """Check the authors' evaluation on their actual dated predictions."""
    test = frame.iloc[int(.8 * len(frame)):]
    if not saved.index.equals(test.index):
        raise ValueError('Saved predictions and holdout disagree')
    y, pred = saved.Actual_Log_Return.to_numpy(), saved.Predicted_Log_Return.to_numpy()
    np.testing.assert_allclose(y, test.Log_Return, atol=1e-12)
    np.testing.assert_allclose(saved.Actual_Close, test.close)
    recovered = 10 * test.mean_10 - test[LAGS[:9]].sum(axis=1)
    np.testing.assert_allclose(recovered, y, atol=1e-12)
    price = test.close.to_numpy()
    previous = frame.close.shift().loc[test.index].to_numpy()
    np.testing.assert_allclose(previous * np.exp(pred), saved.Predicted_Close, rtol=1e-6)
    return dict(n=len(y), first=test.index[0], last=test.index[-1],
                max_abs_reconstruction_error=float(np.max(abs(recovered - y))),
                change_in_prediction_hit=hit(y[1:], np.diff(pred)).mean(),
                return_sign_hit=hit(y, pred).mean(),
                sign_hits=int(hit(y, pred).sum()),
                rmse=np.mean((pred - y)**2)**.5, mae=np.mean(abs(pred - y)),
                price_r2=1 - np.sum((price - saved.Predicted_Close)**2) / np.sum((price-price.mean())**2),
                unchanged_price_r2=1 - np.sum((price - previous)**2) / np.sum((price-price.mean())**2),
                unchanged_price_rmse=np.mean((price - previous)**2)**.5)


def hit(y, pred):
    return np.sign(y) == np.sign(pred)


def forecast(x, y, start, params, control=None, step=STEP):
    """Expanding train set, frozen for each block. Feature rows update daily."""
    import xgboost

    if not x.index.equals(y.index) or (control is not None and not control.index.equals(y.index)):
        raise ValueError('Unaligned rows')
    forecasts = []
    for i in range(start, len(y), step):
        j = min(i + step, len(y))
        past = y.iloc[:i].to_numpy()
        up = past > 0
        out = pd.DataFrame(index=y.index[i:j])
        out['zero'] = 0.
        out['prior'] = (up.sum() + 1) / (len(up) + 2)
        out['repeat'] = np.sign(x.lag_1.iloc[i:j])
        out['ar1'] = LinearRegression().fit(x.iloc[:i, :1], past).predict(x.iloc[i:j, :1])
        for label, cols in [('lags', LAGS), ('chart', LAGS + EXTRAS[:-1])]:
            a, b = x[cols].iloc[:i], x[cols].iloc[i:j]
            ridge = make_pipeline(StandardScaler(), Ridge(alpha=100.))
            out['ridge_' + label] = ridge.fit(a, past).predict(b)
            logit = make_pipeline(StandardScaler(), LogisticRegression(C=.1, max_iter=500))
            out['logit_' + label] = logit.fit(a, up).predict_proba(b)[:, 1]
        for name, data in [('xgb', x), ('xgb_lags', x[LAGS]), ('invalid_control', control)]:
            if data is not None:
                model = xgboost.XGBRegressor(**dict(params, n_jobs=2))
                out[name] = model.fit(data.iloc[:i], past).predict(data.iloc[i:j])
        forecasts.append(out)
    return pd.concat(forecasts)


def intervals(values, lengths=(10, 20, 40)):
    """Paired circular blocks of consecutive dates, same draws for every column."""
    rng = np.random.default_rng(SEED)
    n = len(values)
    result = {}
    for k in lengths:
        starts = rng.integers(0, n, size=(5000, (n+k-1)//k))
        indices = ((starts[:, :, None] + np.arange(k)) % n).reshape(len(starts), -1)[:, :n]
        result[str(k)] = {}
        for key, series in values.items():
            means = series.to_numpy()[indices].mean(axis=1)
            result[str(k)][key] = np.quantile(means, [.025, .975]).tolist()
    return result


def evaluate(y, forecasts):
    y = y.loc[forecasts.index]
    if (y == 0).any():
        raise ValueError('Predefined binary test requires nonzero returns')
    scores, hits, squared, brier = {}, {}, {}, {}
    for name, p in forecasts.items():
        probability = name in ('prior', 'logit_lags', 'logit_chart')
        signed = p - .5 if probability else p
        result = {}
        if probability:
            brier[name] = (p - (y > 0).astype(float))**2
            result['brier'] = brier[name].mean()
        elif name != 'repeat':
            squared[name] = (y - p)**2
            result.update(rmse=squared[name].mean()**.5, mae=abs(y - p).mean(),
                          r2_vs_zero=1 - squared[name].mean() / (y**2).mean())
        if name != 'zero':
            h = hits[name] = hit(y, signed).astype(float)
            result.update(accuracy=h.mean(), balanced=.5 * (h[y > 0].mean() + h[y < 0].mean()),
                          predicted_up=(signed > 0).mean(), correct=int(h.sum()))
        scores[name] = result
    daily = pd.DataFrame(hits)
    delta = daily.subtract(daily.repeat, axis=0).drop(columns='repeat').add_suffix('_minus_repeat')
    delta['repeat_minus_prior'] = daily.repeat - daily.prior
    delta['chart_minus_lags_logit'] = daily.logit_chart - daily.logit_lags
    delta['chart_minus_lags_ridge'] = daily.ridge_chart - daily.ridge_lags
    delta['chart_minus_lags_xgb'] = daily.xgb - daily.xgb_lags
    delta['lags_mse_minus_xgb'] = squared['xgb_lags'] - squared['xgb']
    delta['ar1_mse_minus_xgb'] = squared['ar1'] - squared['xgb']
    delta['zero_mse_minus_ar1'] = squared['zero'] - squared['ar1']
    delta['zero_mse_minus_xgb'] = squared['zero'] - squared['xgb']
    delta['prior_brier_minus_chart'] = brier['prior'] - brier['logit_chart']
    delta['lags_brier_minus_chart'] = brier['logit_lags'] - brier['logit_chart']
    if 'invalid_control' in hits:
        delta['invalid_minus_valid'] = daily.invalid_control - daily.xgb
    annual = daily.assign(up=(y > 0).astype(float)).groupby(y.index.str[:4])
    return dict(n=len(y), first=y.index[0], last=y.index[-1], up=(y > 0).mean(),
                results=scores, annual_accuracy=annual.mean().assign(n=annual.size()).to_dict('index'),
                differences=delta.mean().to_dict(), paired_intervals=intervals(delta))


def main():
    import xgboost

    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, help='Directory with three pinned input files')
    parser.add_argument('--output', type=Path, default=HERE/'index_audit.json')
    args = parser.parse_args()
    raw, saved, settings = [read_source(args.source, k) for k in SOURCES]
    frame = pd.read_csv(BytesIO(raw), index_col=0, float_precision='round_trip')
    stored = pd.read_csv(BytesIO(saved), index_col=0, float_precision='round_trip')
    params = json.loads(settings)
    audit = published(frame, stored)
    print('Saved predictions', audit, flush=True)
    # Check the supplied features independently before shifting the full file.
    x, y = features(frame.close)
    template = frame[LAGS + EXTRAS].copy()
    template[EXTRAS] = template[EXTRAS].shift()
    template = template.iloc[1:]
    np.testing.assert_allclose(x, template.loc[x.index], atol=1e-10)
    np.testing.assert_allclose(y, frame.loc[x.index, 'Log_Return'], atol=1e-12)
    y = frame.Log_Return.iloc[1:]
    start = y.index.get_loc(stored.index[0])
    data = (HERE.parent / 'vintage.json').read_bytes()
    tape = json.loads(data)
    closes = pd.Series(tape['index'], index=tape['cal'], dtype=float).loc[:'2026-12-17']
    if closes.index[-1] != '2026-12-17':
        raise ValueError('Incomplete Desk series')
    desk_x, desk_y = features(closes)
    overlap = desk_y.index.searchsorted(audit['first'])
    after = desk_y.index.searchsorted(audit['last'], side='right')
    result = dict(author_revision=REV, vintage_revision=tape['rev'], vintage_sha256=sha256(data).hexdigest(),
                  versions=dict(xgb=xgboost.__version__, sklearn=sklearn.__version__,
                                numpy=np.__version__, pandas=pd.__version__),
                  refit=STEP, seed=SEED, source_audit=audit)
    with threadpool_limits(limits=1, user_api='blas'):
        for name, z, target, split, control in [
            ('extension', desk_x, desk_y, after, None),
            ('matched', template, y, start, frame[LAGS + EXTRAS].iloc[1:]),
            ('desk_overlap', desk_x.iloc[:after], desk_y.iloc[:after], overlap, None),
        ]:
            pred = forecast(z, target, split, params, control)
            result[name] = dict(train_rows=int(split), **evaluate(target, pred))
            print(name, pred.shape, flush=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
