"""Experimental sector, rise and index risk models. See research/sector_protocol.md."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import expit
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from . import long, train, v6model as v6

HERE = Path(__file__).resolve().parent
H = v6.H
RISK = ['rms5', 'rms20', 'rms60']
CALIBRATE = ['market_odds','relative_odds','flat_odds','volatile','uptrend','breadth',
             'sector_day','sector_up','rank_sector','rank_within','location','pressure',
             'pressure_vol','daily_return','body','abs_move','limit_move','opening_gap',
             'gap_avg','rank_turnover','rank_vol','rank_momentum','relative_day']
COMMON = [c for c in v6.COLS if c not in ('rank_sector', 'rank_relative')] + [
    'rank_momentum', 'rank_recent', 'rank_location', 'rank_pressure', 'rank_turnover']
CONTEXT = ['rank_sector', 'rank_relative', 'rank_sector5', 'rank_sector_up',
           'rank_within', 'relative_trend', 'sector_trend', 'risk_vol', 'risk_mom']
NET = COMMON + CONTEXT
RISE = NET + ['daily_return', 'opening_gap', 'location', 'pressure', 'volume',
              'body', 'abs_move', 'limit_move', 'gap_avg', 'low_range', 'high_range',
              'lower_half', 'upper_half', 'sector_day', 'breadth', 'index_day',
              'index', 'idxvol', 'rms5', 'rms60', 'uptrend', 'volatile', 'recent',
              'price_log', 'turnover', 'relative_day', 'vol', 'pressure_vol']


def market(index):
    """Trailing statistics only. Realized future volatility is attached separately."""
    c = pd.Series(index, dtype=float)
    if not np.isfinite(c).all() or (c <= 0).any():
        raise ValueError('Invalid index levels')
    squared = np.log(c / c.shift()).pow(2)
    z = pd.DataFrame({f'rms{k}': squared.rolling(k).mean().pow(.5) for k in (5, 20, 60)})
    z['volatile'] = (z.rms20 > z.rms60).astype(float)
    z['uptrend'] = (c > c.shift(H)).astype(float)
    z['index_day'] = c.pct_change()
    z['state'] = np.where(z.uptrend, 'Rising', 'Non-rising') + np.where(
        z.volatile, ' / elevated', ' / normal')
    return z


def inputs(origin, index, cube, sectors, z):
    """Form sector and market ranks using every eligible share at each close."""
    x = v6.features(origin, index, cube, sectors)
    t, j = x.day.to_numpy(), x.j.to_numpy()
    if len(t) == 0 or t.min() < 60:
        raise ValueError('Need 60 sessions of market history')
    o, hi, lo, c, qty, amount, _ = cube[t, j].T
    x['location'] = train.safe_ratio(2*c-hi-lo, hi-lo)
    x['body'] = c/o-1
    x['pressure'] = np.log(c*qty/amount).clip(-.1, .1)
    x['price_log'] = np.log(c)
    x['pressure_vol'] = x.pressure * x.volume.clip(-3, 3)
    x['abs_move'] = x.daily_return.abs()
    x['limit_move'] = np.sign(x.daily_return) * (x.abs_move/.1).clip(upper=1)**4
    x['low_range'] = (c-lo)/c
    x['high_range'] = (hi-c)/c
    x['lower_half'] = x.location.clip(upper=0)
    x['upper_half'] = x.location.clip(lower=0)
    x['gap_avg'] = 0.
    for k in range(H):
        x['gap_avg'] += (cube[t-k,j,0]/cube[t-k-1,j,3]-1)/H
    x['industry'] = sectors[j]
    x['up'] = (x.daily_return > 0).astype(float)
    g = x.groupby(['day','industry'], sort=False)
    x['sector_day'] = g.daily_return.transform('median')
    x['relative_day'] = x.daily_return - x.sector_day
    x['sector5'] = g.recent.transform('median')
    x['sector_up'] = g.up.transform('mean')
    x['breadth'] = x.groupby('day').up.transform('mean')
    x['rank_within'] = (g.momentum.rank() - .5) / g.j.transform('size') - .5
    cols = ['sector5','sector_up','momentum','recent','location','pressure','turnover']
    ranks = x.groupby('day')[cols].rank(pct=True)
    x[['rank_'+v for v in cols]] = ranks - ranks.groupby(x.day).transform('mean')
    for col in ['volatile','rms5','rms60','index_day','state']:
        x[col] = z[col].to_numpy()[t]
    x['relative_trend'] = x.rank_relative * (2*x.uptrend-1)
    x['sector_trend'] = x.rank_sector * (2*x.uptrend-1)
    x['risk_vol'] = x.rank_vol * (2*x.volatile-1)
    x['risk_mom'] = x.rank_momentum * (2*x.volatile-1)
    # Same zero gross drift and symmetric normal tax approximation as V6.
    x['anchor'] = -x.cost - .10*x.vol*np.sqrt(H/(2*np.pi))
    if not np.isfinite(x[RISE].to_numpy()).all():
        raise ValueError('Invalid stock features')
    return x


def fit_linear(x, cols, target, task):
    w = 1 / x.groupby('day').day.transform('size').to_numpy()
    scale = StandardScaler(with_std=task != 'net').fit(x[cols], sample_weight=w)
    if task == 'rise':
        model = LogisticRegression(C=.15, max_iter=500, tol=1e-8)
    else:
        model = Ridge(alpha=35 if task == 'net' else 20, solver='cholesky')
    model.fit(scale.transform(x[cols]), target, sample_weight=w)
    return dict(columns=cols, center=scale.mean_.tolist(),
                scale=scale.scale_.tolist() if scale.with_std else [1.]*len(cols),
                coef=model.coef_.ravel().tolist(), bias=float(np.ravel(model.intercept_)[0]))


def linear(x, model):
    a = (x[model['columns']].to_numpy()-model['center'])/model['scale']
    return a @ model['coef'] + model['bias']


def fit(x, z, dates, cut):
    """Targets must resolve before cut. The final fit may include the last close."""
    net = x.loc[(x.day+H+1 < cut) & x.net.notna(), NET+['day','net','anchor']]
    residual = net.net - net.anchor
    excess = residual - residual.groupby(net.day).transform('mean')
    rise = x.loc[(x.day+1 < cut) & x.rise.notna(), RISE+['day','rise']]
    future = z.rms20.shift(-H)
    risk = z.loc[(z.index >= 60) & (z.index+H < cut), RISK].copy()
    risk['day'] = risk.index
    if len(net) == 0 or len(rise) == 0 or len(risk) == 0:
        raise ValueError('Insufficient resolved history')
    return dict(net=fit_linear(net, NET, excess, 'net'),
                simple=fit_linear(net, COMMON, excess, 'net'),
                rise=fit_linear(rise, RISE, rise.rise, 'rise'),
                risk=fit_linear(risk, RISK, future.loc[risk.index], 'risk'),
                base=rise.groupby('day').rise.mean().mean(),
                through=dict(net=dates[int(net.day.max()+H+1)], rise=dates[int(rise.day.max()+1)],
                             risk=dates[int(risk.day.max()+H)]),
                training=dict(net=len(net), rise=len(rise), risk=len(risk)))


def score(x, weights):
    result = pd.DataFrame(index=x.index)
    for key in ('net', 'simple'):
        value = pd.Series(linear(x, weights[key]), index=x.index)
        result[key] = x.anchor + value - value.groupby(x.day).transform('mean')
    result['rise'] = expit(linear(x, weights['rise']))
    return result


def risk_forecast(z, weights):
    return np.maximum(0., linear(z, weights['risk']))


def with_chart(x, probabilities):
    """Each input row uses the chart probabilities issued for that origin and stock."""
    p = np.asarray(probabilities)
    if (p.shape != (len(x),3) or not np.allclose(p.sum(axis=1),1,atol=2e-6)
            or not ((p>=0)&(p<=1)).all()):
        raise ValueError('Invalid chart probabilities')
    out = x.copy()
    out['chart'] = p[:,2]
    out['label'] = (p.argmax(axis=1)==2).astype(float)
    odds = np.log(out.chart.clip(lower=1e-6)/(1-out.chart).clip(lower=1e-6))
    out['market_odds'] = odds.groupby(x.day).transform('mean')
    out['relative_odds'] = odds-out.market_odds
    out['flat_odds'] = np.log(np.clip(p[:,1],1e-6,1))
    return out


def latest(tape, weights, chart=None, calibration=None):
    dates, idx, names, sectors, cube, *_ = train.read_bars(tape)
    if max(weights['through'].values()) > dates[-1]:
        raise ValueError('Snapshot predates model training')
    z = market(idx)
    origin = long.prepare(idx, cube)[0]
    last = origin[origin.day == len(idx)-1].reset_index(drop=True)
    final = z.iloc[-1]
    risk = dict(state=final.state, trailing=final.rms20,
                forecast=float(risk_forecast(z.tail(1), weights)[0]))
    predictions = {}
    if len(last):
        x = inputs(last,idx,cube,sectors,z)
        out = score(x, weights)
        rank = out.net.rank(ascending=False,method='first')
        if chart is not None:
            symbols = names[x.j.to_numpy()].tolist()
            if sorted(chart) != symbols or calibration['through'] > dates[-1]:
                raise ValueError('Incompatible rise model or chart cohort')
            enriched = with_chart(x,[chart[s] for s in symbols])
            out['adjusted'] = expit(linear(enriched,calibration))
        for i, row in enumerate(x.itertuples()):
            predictions[names[row.j]] = dict(rank=int(rank[i]), sector=row.sector,
                relative=row.relative, **out.loc[i].drop('simple').to_dict())
    return dict(asof=dates[-1], risk=risk, predictions=predictions)


def bundle(tape,chart):
    study = json.loads((HERE/'sector.json').read_bytes())
    recal = json.loads((HERE/'rise.json').read_bytes())
    if recal['archive_sha256'] != study['archive_sha256'] or recal['chart_sha256'] != study['chart_sha256']:
        raise ValueError('Sector studies use different snapshots')
    with threadpool_limits(limits=1):
        result = latest(tape,study['weights'],chart,recal['weights'])
    r = study['report']
    result['report'] = dict(start=r['start'],end=r['end'],risk=r['risk'],recent=r['recent'],
                            net=r['net'],earlier=recal['earlier'],adjusted=recal['annual']['2026'])
    result['through'] = study['weights']['through']
    return result
