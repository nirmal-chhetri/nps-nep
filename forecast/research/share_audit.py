"""Separate the overnight and open-to-close components of the Desk's saved forecasts."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import pandas as pd

from forecast import train
from forecast.research.index_audit import intervals

HERE = Path(__file__).resolve().parent
CLASSES = ['down', 'flat', 'up']
PARTS = ['overnight', 'session', 'total']
BENCHMARKS = ['reversal_1', 'momentum_20', 'close_location']


def assign_groups(score):
    """Rank all forecasts at the decision, with symbol-order tie breaking."""
    n = len(score)
    k = (n+9)//10
    if n < 2*k:
        raise ValueError('Too few forecasts')
    rank = np.argsort(score, kind='stable')
    group = np.full(n, 'middle', dtype=object)
    group[rank[:k]], group[rank[-k:]] = 'bottom', 'top'
    return group


def rows(tape, saved):
    dates, _, names, _, cube, _, _, link, eligible = train.read_bars(tape)
    by_date = saved['experimental']
    if saved['report']['order'] != CLASSES or sorted(by_date) != dates[-101:]:
        raise ValueError('Unexpected forecast dates or class order')
    frames = []
    for i in range(len(dates)-101, len(dates)-1):
        j = np.flatnonzero(eligible[i])
        batch = by_date[dates[i]]
        if sorted(batch) != names[j].tolist():
            raise ValueError('Forecast population mismatch')
        p = np.array([batch[s] for s in names[j]])
        np.testing.assert_allclose(p.sum(axis=1), 1, atol=2e-6)
        f = pd.DataFrame(dict(date=dates[i+1], symbol=names[j], group=assign_groups(p[:, 2] - p[:, 0]),
                              call=p.argmax(axis=1), confidence=p.max(axis=1), p_up=p[:, 2]))
        high, low, now = cube[i, j, 1:4].T
        move = now / cube[i-1, j, 3] - 1
        f['reversal_1'] = assign_groups(-move)
        f['momentum_20'] = assign_groups(now / cube[i-20, j, 3] - 1)
        f['close_location'] = assign_groups(np.divide(now-low, high-low, out=np.full(len(now), .5),
                                                      where=high>low))
        f['repeat_call'] = 1 + np.sign(move)
        ok = link[i+1, j]
        prior, op, close = cube[i, j[ok], 3], cube[i+1, j[ok], 0], cube[i+1, j[ok], 3]
        f.loc[ok, 'actual'] = 1 + np.sign(close - prior)
        f.loc[ok, 'overnight'] = np.log(op / prior)
        f.loc[ok, 'session'] = np.log(close / op)
        f.loc[ok, 'total'] = np.log(close / prior)
        np.testing.assert_allclose(f.overnight + f.session, f.total, atol=1e-12)
        frames.append(f)
    return pd.concat(frames, ignore_index=True)


def summarize(all_rows):
    scored = all_rows.dropna(subset=['actual']).copy()
    scored['correct'] = (scored.call == scored.actual).astype(float)
    scored['up'] = (scored.actual == 2).astype(float)
    scored['down'] = (scored.actual == 0).astype(float)
    scored['called_up'] = (scored.call == 2).astype(float)
    scored['repeat'] = (scored.actual == scored.repeat_call).astype(float)
    scored['reverse'] = (scored.actual == 2 - scored.repeat_call).astype(float)
    cm = pd.crosstab(scored.actual, scored.call).reindex(index=range(3), columns=range(3), fill_value=0)
    matrix = cm.to_numpy()
    result = dict(first=scored.date.min(), last=scored.date.max(), dates=scored.date.nunique(),
                  classes=CLASSES, actual_by_predicted=matrix.tolist(),
                  recall=(matrix.diagonal()/matrix.sum(axis=1)).tolist(),
                  precision=[int(matrix[i, i])/int(n) if n else None
                             for i, n in enumerate(matrix.sum(axis=0))])
    groups = {}
    for name in ('all', 'top', 'bottom'):
        f = scored if name == 'all' else scored[scored.group == name]
        g = f.groupby('date')[PARTS + ['up', 'down', 'p_up', 'correct', 'called_up', 'repeat', 'reverse']].mean()
        groups[name] = g
        issued = len(all_rows) if name == 'all' else int((all_rows.group == name).sum())
        result[name] = dict(issued=issued, scored=len(f), **g.mean().to_dict())
    if not all(g.index.equals(groups['all'].index) for g in groups.values()):
        raise ValueError('Rank comparison has unmatched dates')
    diffs = pd.DataFrame({'accuracy_minus_down': groups['all'].correct - groups['all'].down})
    for label in ['repeat', 'reverse']:
        diffs['accuracy_minus_' + label] = groups['all'].correct - groups['all'][label]
    result['benchmark_top'] = {}
    for name in BENCHMARKS:
        top = scored[scored[name] == 'top']
        daily = top.groupby('date')[PARTS + ['up']].mean()
        if not daily.index.equals(groups['top'].index):
            raise ValueError('Unpaired benchmark')
        result['benchmark_top'][name] = dict(scored=len(top), issued=int((all_rows[name]=='top').sum()),
                                             **daily.mean().to_dict())
        for metric in PARTS + ['up']:
            diffs['top_minus_' + name + '_' + metric] = groups['top'][metric] - daily[metric]
    for label in ('all', 'bottom'):
        for metric in PARTS + ['up']:
            diffs['top_minus_' + label + '_' + metric] = groups['top'][metric] - groups[label][metric]
    result['differences'] = diffs.mean().to_dict()
    result['paired_intervals'] = intervals(diffs, lengths=(5, 10, 20))
    result['confidence_pooled'] = {}
    for low, high in [(0, .5), (.5, .6), (.6, .7), (.7, 1.01)]:
        b = scored[(scored.confidence >= low) & (scored.confidence < high)]
        if len(b):
            result['confidence_pooled'][str(low)] = dict(n=len(b), dates=b.date.nunique(),
                mean_confidence=b.confidence.mean(), accuracy=b.correct.mean(),
                down_calls=int((b.call == 0).sum()), up_calls=int((b.call == 2).sum()))
    return result


def main():
    market = (HERE.parents[1]/'desk'/'market.json').read_bytes()
    raw = (HERE.parent/'out.json').read_bytes()
    forecasts = json.loads(raw)
    report = forecasts['report']
    if sha256(market).hexdigest() != report['input_sha256']:
        raise ValueError('Market and predictions do not match')
    results = summarize(rows(json.loads(market), forecasts))
    for k in ['issued', 'scored']:
        if results['all'][k] != report[k]:
            raise ValueError('Count mismatch')
    np.testing.assert_allclose(results['all']['correct'], report['models']['experimental']['accuracy'], atol=1e-6)
    results.update(market_sha256=report['input_sha256'], forecasts_sha256=sha256(raw).hexdigest())
    (HERE/'share_audit.json').write_text(json.dumps(results, indent=2, allow_nan=False) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
