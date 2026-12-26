"""Repeat the next-close comparison on earlier year-end windows of the V6 archive."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

if __package__:
    from . import long, train
else:
    import long, train


def window(snapshot, dates, index, names, cube, end):
    start = end - 360
    firms = {}
    for j, symbol in enumerate(names):
        bars = cube[start:end, j]
        observed = np.flatnonzero(np.isfinite(bars).all(axis=1))
        firms[symbol] = dict(sector=snapshot['firms'][symbol].get('sector'),
                             rows=[[int(i), *bars[i]] for i in observed])
    tape = dict(cal=dates[start:end], end=dates[end-1], index=index[start:end], firms=firms)
    calendar, panel = train.panel(tape)
    scores, folds = [], []
    for first in range(259, 359, train.FOLD):
        frame, probs, fold = train.fit_block(panel, calendar, first, first + train.FOLD)
        valid = frame.y >= 0
        scores.append(train.losses(frame[valid], {k: probs[k][valid]
                                   for k in ('frequency', 'previous', 'experimental')}))
        folds.append(fold)
    daily = pd.concat(scores)
    daily.index = [calendar[i+1] for i in daily.index]
    report = dict(start=calendar[260], end=calendar[-1], dates=len(daily),
                  scored=sum(f['scored'] for f in folds), issued=sum(f['issued'] for f in folds),
                  scores=daily.mean().to_dict(), folds=folds)
    return daily, report


def compare(archive):
    snapshot = json.loads((train.HERE/'vintage.json').read_bytes())
    dates, index, names, cube = long.history(snapshot, archive)
    windows, scores = [], []
    with threadpool_limits(limits=1):
        for year in range(2019, 2026):
            end = int(np.searchsorted(dates, str(year + 1)))
            daily, report = window(snapshot, dates, index, names, cube, end)
            windows.append(report)
            scores.append(daily)
            print(year, report['scored'], daily.mean().round(5).to_dict(), flush=True)
    daily = pd.concat(scores)
    if not daily.index.is_unique or not daily.index.is_monotonic_increasing:
        raise ValueError('Overlapping or unordered test dates')
    return dict(revision=snapshot['rev'], archive_sha256=snapshot['hashes'][0],
                inputs=train.CHART, windows=windows, dates=len(daily),
                scored=sum(w['scored'] for w in windows), scores=daily.mean().to_dict())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', required=True, type=Path)
    args = parser.parse_args()
    result = compare(args.archive)
    destination = Path(__file__).with_suffix('.json')
    temporary = destination.with_suffix('.json.part')
    temporary.write_text(json.dumps(result, allow_nan=False, indent=2), encoding='utf8')
    temporary.replace(destination)
