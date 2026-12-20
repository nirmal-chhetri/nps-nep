"""Historical NEPSE screen comparison. Read protocol.md for pre-calculation choices.

Usage: python experiment.py /path/to/archives
Only aggregate historical summaries are exported. No orders or live data.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
LAB = HERE.parent if (HERE.parent / 'study.py').is_file() else HERE.parent / 'lab'
sys.path.insert(0, str(LAB))
from study import EQUITY_EXCLUDES, MANIFEST, archive, regmi
from baral_loader import SOURCE, baral

COSTS = {'0': 0., '0.5': .005, '1': .01, '1.5': .015}
PRIMARY = '1'
SEED = 20260511
BLOCK = 3
DRAWS = 5000
REASONS = {1: 'absent', 2: 'invalid', 3: 'reference'}
SAMPLES = {
    'regmi': ('2016-01-01', '2022-06-30', '2019-01-01'),
    'sapkota': ('2025-08-11', '2026-04-17', None),
}


def load(data, sample):
    if sample == 'regmi':
        return regmi(data)
    with archive(data, 'dinkarregmi') as z:
        directory = pd.read_csv(z.open('companies_with_details.csv')).rename(
            columns={'Stock Symbol': 'symbol', 'Sector': 'sector'})
    with archive(data, 'bibeksapkota22') as z:
        frame = pd.read_csv(z.open('NEPSE Data.csv')).rename(columns={
            'trade_date': 'date', 'high_price': 'high', 'low_price': 'low',
            'close_price': 'close', 'prev_close': 'ref', 'transactions': 'trades',
            'turnover': 'amount'})
    frame = frame[['date','symbol','high','low','close','ref','trades','volume','amount','diff']].copy()
    frame['date'] = pd.to_datetime(frame.date)
    return frame.merge(directory[['symbol','sector']], on='symbol', how='left', validate='m:1')


def prepare(frame, start, end):
    d = frame.loc[frame.date.between(start, end)].copy()
    # See amendment.md. Sapkota inserts empty NAN records for non-quote dates.
    empty = d.symbol.eq('NAN') & d[['close','ref','volume','trades']].isna().all(axis=1)
    d = d[~empty]
    cal = pd.DatetimeIndex(sorted(d.date.unique()))
    mapped = d.symbol.notna() & d.sector.notna()
    included = mapped & ~d.sector.isin(EQUITY_EXCLUDES)
    audit = {'placeholder_rows_removed': int(empty.sum()), 'raw': len(d), 'dates': len(cal), 'unmatched': int((~mapped).sum()),
             'non_equities': int((mapped & ~included).sum())}
    d = d[included]
    dedup = d.drop_duplicates()
    conflicts = dedup.duplicated(['date','symbol'], keep=False)
    audit.update(duplicates=len(d)-len(dedup), conflicting_rows=int(conflicts.sum()))
    d = dedup[~conflicts].copy()
    d['valid'] = ((d[['close','ref','volume','trades','amount']] > 0).all(axis=1)
                  & d.close.between(d.low, d.high)
                  & ((d.close - d.ref - d['diff']).abs() <= .005 + 1e-10)
                  & ((d.close / d.ref - 1).abs() <= .101 + 1e-10))
    symbols = sorted(d.symbol.unique())
    audit.update(valid=int(d.valid.sum()), invalid=int((~d.valid).sum()), symbols=len(symbols))
    def grid(key):
        return d.pivot(index='date', columns='symbol', values=key).reindex(
            index=cal, columns=symbols).to_numpy(dtype=float)
    close, ref, amount, valid = [grid(k) for k in ('close','ref','amount','valid')]
    prev = np.vstack((np.full(len(symbols), np.nan), close[:-1]))
    issues = np.select([np.isnan(valid), valid != 1, ref != prev], [1,2,3], default=0)
    return cal, close, amount, issues, audit


def choose(close, amount, issues):
    """Only receive the trailing 50 dates. The initial close needs no earlier link."""
    if len(close) != 50:
        raise ValueError('Need exactly 50 dates of history')
    ok = ((issues[0] == 0) | (issues[0] == 3)) & (issues[1:] == 0).all(axis=0)
    liquid = amount[-20:].mean(axis=0) >= 1_000_000
    eligible = np.flatnonzero(ok & liquid)
    prices = close[:,eligible]
    last = prices[-1]
    avg50 = prices.mean(axis=0)
    avg20 = prices[-20:].mean(axis=0)
    change = last / prices[-21] - 1
    match = np.flatnonzero((last > avg50) & (avg20 > avg50) & (change > 0))
    best = match[np.argsort(-change[match], kind='stable')[:5]]
    return eligible[best], eligible, len(match)


def holding(close, issues, ids, slots, skip_limit=False):
    """Rows 0, 1 and 11 are the historical decision, entry and exit dates."""
    failures = Counter()
    entered = resolved = near_exit = 0
    gross = 0.
    for j in ids:
        if issues[1,j]:
            failures['entry_'+REASONS[issues[1,j]]] += 1
            continue
        if skip_limit and close[1,j]/close[0,j] >= 1.099 - 1e-12:
            failures['entry_limit'] += 1
            continue
        entered += 1
        bad = np.flatnonzero(issues[2:12,j])
        if len(bad):
            failures['held_'+REASONS[issues[2+bad[0],j]]] += 1
            continue
        resolved += 1
        near_exit += int(close[11,j]/close[10,j] <= .901 + 1e-12)
        gross += (close[11,j] / close[1,j] - 1)
    divisor = max(1, slots)
    return dict(planned=len(ids), slots=slots, entered=entered, resolved=resolved,
                unresolved=entered-resolved, exposure=entered/divisor,
                unresolved_weight=(entered-resolved)/divisor,
                gross=float(gross/divisor), near_limit_exits=near_exit,
                failures=dict(failures))


def net(rows, rate, unresolved=0.):
    return np.array([r['gross'] + unresolved*r['unresolved_weight'] - rate*r['exposure']
                     for r in rows])


def stats(x):
    path = np.r_[1., np.cumprod(1+x)]
    draw = path / np.maximum.accumulate(path) - 1
    return dict(mean=float(x.mean()), cumulative=float(path[-1]-1),
                max_drawdown=float(draw.min()), worst=float(x.min()),
                positive_fraction=float((x>0).mean()), negative_fraction=float((x<0).mean()))


def summarize(rows):
    failures = Counter()
    for r in rows:
        failures.update(r['failures'])
    out = {k: sum(r[k] for r in rows)
           for k in ('planned','slots','entered','resolved','unresolved','near_limit_exits')}
    out.update(missing=dict(failures), invested_cycles=sum(r['entered']>0 for r in rows),
               exposure=float(np.mean([r['exposure'] for r in rows])),
               unresolved_weight=float(np.mean([r['unresolved_weight'] for r in rows])),
               by_cost={k: stats(net(rows, cost)) for k, cost in COSTS.items()})
    return out


def paired(x):
    n = len(x)
    interval = None
    if n >= 12:
        rng = np.random.default_rng(SEED)
        starts = rng.integers(n, size=(DRAWS, (n+BLOCK-1)//BLOCK))
        index = ((starts[:,:,None] + np.arange(BLOCK)) % n).reshape(DRAWS,-1)[:,:n]
        interval = np.quantile(x[index].mean(axis=1), [.025,.975]).tolist()
    return dict(delta=float(x.mean()), interval=interval,
                win_fraction=float((x>0).mean()))


def comparisons(arms):
    results = {}
    for key, rate in COSTS.items():
        screen = net(arms['screen'], rate)
        results[key] = {m: paired(screen-net(arms[m], rate)) for m in ('eligible','cash')}
    return results


def sensitivity(arms, stress):
    out = {}
    for label, weights in {'both_minus10':(-.1,-.1), 'both_minus30':(-.3,-.3),
                           'screen_only_minus30':(-.3,0.), 'skip_near_limit':(0.,0.)}.items():
        rows = stress if label == 'skip_near_limit' else arms
        a,b = [net(rows[k], COSTS[PRIMARY], w) for k,w in zip(('screen','eligible'),weights)]
        out[label] = dict(screen=stats(a), eligible=stats(b), difference=paired(a-b),
                          skipped={k:sum(r['failures'].get('entry_limit',0) for r in rows[k])
                                   for k in ('screen','eligible')})
    return out


def sample(data, key):
    if key == 'baral':
        anchor = '2026-04-21'
        cal, close, amount, issues, audit = baral(data)
    else:
        start, end, anchor = SAMPLES[key]
        cal, close, amount, issues, audit = prepare(load(data,key), start, end)
    first = max(49, cal.searchsorted(anchor)) if anchor else 49
    arms = {'screen': [], 'eligible': [], 'cash': []}
    stress = {'screen': [], 'eligible': []}
    periods = []
    def day(i):
        return cal[i].date().isoformat()
    for t in range(first, len(cal)-11, 10):
        history = slice(t-49, t+1)
        selected, eligible, signals = choose(close[history], amount[history], issues[history])
        span = slice(t, t+12)
        for name, ids, slots in [('screen',selected,5), ('eligible',eligible,len(eligible)),
                                 ('cash',[],0)]:
            inputs = (close[span], issues[span], ids, slots)
            arms[name].append(holding(*inputs))
            if name != 'cash':
                stress[name].append(holding(*inputs, skip_limit=True))
        periods.append(dict(decision=day(t), entry=day(t+1), exit=day(t+11),
                            calendar_days=(cal[t+11]-cal[t+1]).days, signals=signals,
                            screen=arms['screen'][-1], eligible=arms['eligible'][-1]))
    years = {}
    for year in sorted({r['decision'][:4] for r in periods}):
        mask = np.array([r['decision'][:4]==year for r in periods])
        years[year] = dict(cycles=int(mask.sum()), **{
            k:stats(net(v,COSTS[PRIMARY])[mask]) for k,v in arms.items()})
    dates = dict(archive_start=day(0), archive_end=day(-1),
                 first_decision=periods[0]['decision'], first_entry=periods[0]['entry'],
                 last_decision=periods[-1]['decision'], last_exit=periods[-1]['exit'])
    return dict(dates=dates, cycles=len(periods), **{k:summarize(v) for k,v in arms.items()},
                comparison=comparisons(arms), sensitivity=sensitivity(arms,stress),
                by_decision_year=years, periods=periods, audit=audit)


def experiment(data, market=None):
    rule = dict(id='NEPSE-50-20-10', scope='exploratory historical comparison',
        protocol_sha256=hashlib.sha256((HERE/'protocol.md').read_bytes()).hexdigest(),
        amendment_sha256=hashlib.sha256((HERE/'amendment.md').read_bytes()).hexdigest(),
        baral_sha256=hashlib.sha256((HERE/'baral.md').read_bytes()).hexdigest(),
        history=50, turnover_window=20, minimum_mean_turnover_npr=1000000,
        filters=['close > SMA50','SMA20 > SMA50','close[t] / close[t-20] > 1'],
        rank='descending 20-session return, then ascending ticker',
        slots=5, slot_weight=.2, decision='after close', entry='t+1 close',
        exit='t+11 close', stride=10, rate_by_cost=COSTS, primary_cost_key=PRIMARY,
        missing='Unfilled stays in cash. Unresolved after entry carries zero gross plus costs.',
        units='Decimal returns. Negative drawdowns. Cost keys are percentages.',
        comparison='screen minus control mean cycle return',
        uncertainty=dict(method='circular paired percentile bootstrap', draws=DRAWS,
                         block_cycles=BLOCK, seed=SEED, min_cycles=12, level=.95))
    sources = {k:MANIFEST[k] for k in ('dinkarregmi','bibeksapkota22')}
    sources['baral'] = SOURCE
    samples = {k:sample(data,k) for k in SAMPLES}
    samples['baral'] = sample(market or (Path(data)/SOURCE['file']), 'baral')
    return dict(protocol=rule, sources=sources, samples=samples)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data', type=Path, help='Directory containing the original archive ZIPs')
    parser.add_argument('--market',type=Path,help='Path to market.zip if outside the data directory')
    parser.add_argument('--output', type=Path, default=HERE/'results.json')
    args = parser.parse_args()
    result = experiment(args.data,args.market)
    args.output.write_text(json.dumps(result, allow_nan=False, indent=2)+'\n')
    for key, x in result['samples'].items():
        print(key, x['dates'], x['cycles'])
        for k in ('screen','eligible'):
            print(k,{a:b for a,b in x[k].items() if a!='by_cost'},x[k]['by_cost'][PRIMARY])
        print('contrast', x['comparison'][PRIMARY])
