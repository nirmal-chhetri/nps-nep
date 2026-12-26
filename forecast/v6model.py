"""V6 fixed 20-session net study. Rebuild from lab with python -B forecast/v6model.py."""
import argparse
import json
from hashlib import sha256
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.special import ndtr
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits
if __package__:
    from . import long, net, train
else:
    import long, net, train

HERE = Path(__file__).resolve().parent
MODEL = HERE/'v6model.json'
H = 20
ORIGINAL = ['momentum','recent','vol','downside','sector','relative','index','idxvol',
            'uptrend','interaction','turnover','volume','cost']
SIGNALS = ['relative', 'sector', 'volume', 'prior_volume', 'vol', 'downside', 'cost',
           'cmf', 'vwap_gap', 'signed_volume', 'volume_trend', 'drawdown',
           'range_ratio', 'daily_return', 'opening_gap', 'stochastic']
COLS = ['rank_' + name for name in SIGNALS]


def returns(entry, sale, slip=.002):
    buy = net.money(np.asarray(entry)*(1+slip)*100)
    sell = net.money(np.asarray(sale)*(1-slip)*100)
    tax = net.money(np.maximum(0.,sell-buy/100*100)*.10)
    outlay = net.money(buy+net.fees(buy))
    receipts = net.money(sell-net.fees(sell)-tax)
    return net.money(receipts-outlay)/outlay


def features(origin, index, cube, sectors):
    x = origin.copy()
    t,j = x.day.to_numpy(),x.j.to_numpy()
    c = cube[:,:,3]
    x['momentum'] = c[t,j]/c[t-H,j]-1
    x['recent'] = c[t,j]/c[t-5,j]-1
    p = t[:,None]-np.arange(H)
    r = c[p,j[:,None]]/c[p-1,j[:,None]]-1
    x['vol'] = r.std(axis=1)
    x['downside'] = np.sqrt(np.mean(np.minimum(r,0)**2, axis=1))
    x['sector'] = x.groupby(['day',sectors[j]],sort=False).momentum.transform('median')
    x['relative'] = x.momentum-x.sector
    x['index'] = index[t]/index[t-H]-1
    x['idxvol'] = (index[p]/index[p-1]-1).std(axis=1)
    x['uptrend'] = (x['index']>0).astype(float)
    x['interaction'] = x.momentum*x.uptrend
    x['turnover'] = np.log(cube[:,:,5][p,j[:,None]].mean(axis=1))
    x['volume'] = np.log(cube[t,j,4]/cube[:,:,4][p,j[:,None]].mean(axis=1))
    x['cost'] = -returns(x.close,x.close)
    signals = train.chart_signals(x, cube)
    x = pd.concat([x, signals], axis=1)
    if not np.isfinite(x[ORIGINAL].to_numpy()).all():
        raise ValueError('Bad features')
    # Rank the whole eligible cross-section before removing any unobserved exits.
    ranks = x.groupby('day')[SIGNALS].rank(pct=True)
    x[COLS] = ranks - ranks.groupby(x.day).transform('mean')
    return x


def training(x, cut, dates, columns=COLS):
    a = x[(x.day+H+1<cut)&x.net.notna()]
    w = 1./a.groupby('day').day.transform('size').to_numpy()
    y = a.net.to_numpy()
    raw = a[columns].to_numpy()
    ranked = columns == COLS
    scale = StandardScaler(with_std=not ranked).fit(raw,sample_weight=w)
    z = scale.transform(raw)
    logistic = LogisticRegression(C=.1 if ranked else .05,solver='lbfgs',max_iter=500,tol=1e-8)
    logistic.fit(z,y>0,sample_weight=w)
    ridge = Ridge(alpha=35. if ranked else 100.,solver='cholesky').fit(z,y,sample_weight=w)
    return dict(features=columns,center=scale.mean_.tolist(),
                scale=[1.]*len(columns) if ranked else scale.scale_.tolist(),
                logit=logistic.coef_[0].tolist(),intercept=float(logistic.intercept_[0]),
                coef=ridge.coef_.tolist(),constant=float(ridge.intercept_),
                base=float(np.average(y>0,weights=w)),base_net=float(np.average(y,weights=w)),
                n=len(a),dates=int(a.day.nunique()),trained_through=dates[int(a.day.max()+H+1)])


def apply(x, model):
    if model['features'] not in (COLS, ORIGINAL):
        raise ValueError('Feature schema mismatch')
    z = (x[model['features']].to_numpy()-model['center'])/model['scale']
    p = 1/(1+np.exp(-np.clip(z@model['logit']+model['intercept'],-40,40)))
    estimate = z@model['coef']+model['constant']
    if model['features'] == ORIGINAL:
        return p, estimate
    # Shrink toward a zero-drift scenario. Use the full day's peers, even when
    # some of their future trades are unscorable. Each day is independent.
    sigma = np.sqrt(H) * x.vol
    chance = ndtr(-x.cost / (.90 * sigma.clip(lower=.0001)))
    neutral = chance.groupby(x.day).transform('mean').to_numpy()
    drag = x.cost + .10 * sigma / np.sqrt(2*np.pi)
    return (p + neutral)/2, (estimate - drag.to_numpy())/2


def latest(tape, weights):
    """Run only the last 21 closes. The fitted parameters remain fixed."""
    if tape['end']<weights['trained_through']:
        raise ValueError('This model was trained beyond that date')
    dates,idx,names,sectors,cube,*_ = train.read_bars(tape)
    idx,cube = idx[-21:],cube[-21:]
    origin = long.prepare(idx,cube)[0]
    if origin.empty:
        return {}, {}
    x = features(origin,idx,cube,sectors)
    x['prob'],x['estimate'] = apply(x,weights)
    x['rank'] = 100*(len(x)-x.estimate.rank(ascending=False,method='first'))/max(1,len(x)-1)
    predictions = {str(names[r.j]):dict(prob=round(r.prob,8),net=round(r.estimate,8),
                   momentum=round(r.momentum,8),rank=round(r.rank,4)) for r in x.itertuples()}
    drivers = {}
    if weights['features'] == COLS:
        # Change in fitted net return against a neutral peer rank, in return units.
        effects = x[COLS].to_numpy() * weights['coef'] / 2
        for symbol, row in zip(predictions, effects):
            drivers[symbol] = {SIGNALS[k]: round(row[k], 8)
                               for k in np.argsort(-np.abs(row))[:3] if abs(row[k]) >= .00005}
    return predictions, drivers


def predict(tape, weights=None):
    if weights is None:
        weights = json.loads(MODEL.read_text())['weights']
    return latest(tape, weights)[0]


def mark(x, key):
    g = x.groupby('day',sort=False)[key]
    return g.rank(method='first',ascending=False)<=np.ceil(g.transform('size')/10)


def interval(series):
    values = series.dropna().to_numpy()
    n = len(values)
    if n<80:
        return None
    starts = np.random.default_rng(24122026).integers(n,size=(2000,(n+39)//40))
    ix = ((starts[:,:,None]+np.arange(40))%n).reshape(2000,-1)[:,:n]
    return np.quantile(values[ix].mean(axis=1),[.025,.975]).tolist()


def summary(v):
    d = v[v.net.notna()].copy()
    d['positive'] = (d.net>0).astype(float)
    daily = d.groupby('day')[['net','stress','positive','prob','estimate']].mean()
    return dict(issued=len(v),scored=len(d),missing=len(v)-len(d),dates=len(daily),
                **daily.mean().to_dict()),daily.net


def evaluate(x, dates):
    years = np.array([int(d[:4]) for d in dates])
    folds, frames = [],[]
    for year in np.unique(years[years>=2023]):
        start,stop = np.flatnonzero(years==year)[[0,-1]]
        model = training(x,start,dates)
        assert model['trained_through']<dates[start]
        v = x[(x.day>=start)&(x.day<=stop)&(x.day+H+1<len(dates))].copy()
        if v.empty:
            continue
        v['prob'],v['estimate'] = apply(v,model)
        previous_model = training(x, start, dates, ORIGINAL)
        v['original_prob'], v['original_net'] = apply(v, previous_model)
        v['base'] = model['base']
        v['base_net'] = model['base_net']
        dist = long.fit(x,H,start)['raw']
        q = np.array([a['values'] for a in dist])[v.group.to_numpy()]
        close = v.close.to_numpy()[:,None]
        previous = returns(close,close*(1+q))
        v['v5prob'] = (previous>0).mean(axis=1)
        v['v5net'] = previous.mean(axis=1)
        v['top'] = mark(v,'estimate')
        v['original_top'] = mark(v, 'original_net')
        v['momentum_top'] = mark(v,'momentum')
        v['v5_top'] = mark(v,'v5net')
        frames.append(v)
        scored = v[v.net.notna()]
        target = (scored.net > 0).astype(float)
        losses = scored[['prob','original_prob','base']].sub(target,axis=0).pow(2)
        folds.append(dict(start=dates[int(v.day.min())],end=dates[int(v.day.max())],
                          trained_through=model['trained_through'],training=model['n'],
                          brier=losses.groupby(scored.day).mean().mean().to_dict(),
                          top=summary(v[v.top])[0],all=summary(v)[0]))
    v = pd.concat(frames,ignore_index=True)
    d = v[v.net.notna()].copy()
    y = (d.net>0).astype(float)
    d['positive'] = y
    d['brier'] = (y-d.prob)**2
    d['base_brier'] = (y-d.base)**2
    d['v5_brier'] = (y-d.v5prob)**2
    d['accuracy'] = (y==(d.prob>=.5)).astype(float)
    d['baseline'] = (y==(d.base>=.5)).astype(float)
    d['v5_accuracy'] = (y==(d.v5prob>=.5)).astype(float)
    d['original_brier'] = (y-d.original_prob)**2
    d['original_accuracy'] = (y==(d.original_prob>=.5)).astype(float)
    d['mae'] = (d.net-d.estimate).abs()
    d['original_mae'] = (d.net-d.original_net).abs()
    d['base_mae'] = (d.net-d.base_net).abs()
    byday = d.groupby('day')[['positive','prob','brier','base_brier','v5_brier',
                             'accuracy','baseline','v5_accuracy','original_accuracy',
                             'original_brier','mae','original_mae','base_mae']].mean()
    report = dict(start=dates[int(v.day.min())],end=dates[int(v.day.max())],
                  last_exit=dates[int(v.day.max()+H+1)],dates=len(byday),
                  issued=len(v),scored=len(d),missing=len(v)-len(d),folds=folds,
                  pending=int((x.day+H+1>=len(dates)).sum()),**byday.mean().to_dict())
    calls = d.prob >= .5
    report['profit_calls'] = int(calls.sum())
    report['profitable_calls'] = int((calls & (d.net > 0)).sum())
    report['profitable_cases'] = int((d.net > 0).sum())
    returns_by_day = {}
    for name, subset in [('all',v),('top',v[v.top]),('momentum',v[v.momentum_top]),
                         ('v5',v[v.v5_top]),('original',v[v.original_top])]:
        if name == 'original':
            subset = subset.assign(prob=subset.original_prob, estimate=subset.original_net)
        elif name == 'v5':
            subset = subset.assign(prob=subset.v5prob, estimate=subset.v5net)
        report[name],returns_by_day[name] = summary(subset)
    top = returns_by_day['top']
    report['spread'] = float((top-returns_by_day['all']).mean())
    report['top_interval'] = interval(top)
    report['spread_interval'] = interval(top-returns_by_day['all'])
    report['v5_spread_interval'] = interval(top-returns_by_day['v5'])
    report['momentum_spread_interval'] = interval(top-returns_by_day['momentum'])
    report['brier_gain_interval'] = interval(byday.base_brier-byday.brier)
    report['original_brier_gain_interval'] = interval(byday.original_brier-byday.brier)
    report['original_accuracy_gain_interval'] = interval(byday.accuracy-byday.original_accuracy)
    report['original_mae_gain_interval'] = interval(byday.original_mae-byday.mae)
    report['v5_brier_gain_interval'] = interval(byday.v5_brier-byday.brier)
    report['calibration'] = [dict(bin=int(k),scored=len(g),prob=float(g.prob.mean()),
                             positive=float(g.positive.mean()))
                             for k,g in d.groupby((10*d.prob).astype(int))]
    return report


def build(s, archive, tape):
    dates,idx,names,cube = long.history(s,archive)
    sectors = np.array([s['firms'][n].get('sector') or 'Unknown' for n in names])
    panel = long.prepare(idx,cube)
    x = features(long.outcomes(panel,H),idx,cube,sectors)
    ok = x.raw.notna()
    t,j = x.loc[ok,'day'].to_numpy(),x.loc[ok,'j'].to_numpy()
    buy,sell = cube[t+1,j,0],cube[t+H+1,j,0]
    x.loc[ok,'net'] = returns(buy,sell)
    x.loc[ok,'stress'] = returns(buy,sell,.005)
    with threadpool_limits(limits=1):
        report = evaluate(x,dates)
        model = training(x,len(dates),dates)
        predictions = predict(tape,model)
    return dict(asof=tape['end'],trained_through=model['trained_through'],revision=s['rev'],
                archive_sha256=s['hashes'][0],history_start=dates[0],weights=model,
                predictions=predictions,report=report)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive',type=Path,default=HERE.parent.parent/'dec17.zip')
    parser.add_argument('--input',type=Path,default=HERE.parent/'desk'/'market.json')
    args = parser.parse_args()
    raw = args.input.read_bytes()
    output = build(json.loads((HERE/'vintage.json').read_text()),args.archive,json.loads(raw))
    output['input_sha256'] = sha256(raw).hexdigest()
    temp = MODEL.with_suffix('.json.part')
    temp.write_text(json.dumps(output,allow_nan=False,separators=(',',':')), encoding='utf8')
    temp.replace(MODEL)
    print(len(output['predictions']),{k:v for k,v in output['report'].items() if k not in ('folds','calibration')})
