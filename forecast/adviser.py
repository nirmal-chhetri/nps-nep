"""Freeze V5 scenario distributions, then classify each new close using its own peers."""
import argparse
import json
from pathlib import Path

from . import long, train

HERE = Path(__file__).resolve().parent
MODEL = HERE / 'adviser.json'
HORIZONS = (60, 120, 240)


def fit(snapshot, archive):
    dates, index, _, cube = long.history(snapshot, archive)
    panel = long.prepare(index, cube)
    tables = {}
    for h in HORIZONS:
        x = long.outcomes(panel, h)
        groups = long.fit(x, h, len(dates))['raw'][:8]
        tables[str(h)] = [dict(returns=row['values'].round(8).tolist(), days=row['days'],
                               n=row['n'], pooled=row['pooled'],
                               last_exit=dates[row['last'] + h + 1]) for row in groups]
    return dict(through=dates[-1], archive_sha256=snapshot['hashes'][0], tables=tables)


def bundle(tape):
    result = json.loads(MODEL.read_bytes())
    if tape['end'] < result['through']:
        raise ValueError('Adviser history starts after the selected close')
    dates, index, names, _, cube, *_ = train.read_bars(tape)
    frame = long.prepare(index[-21:], cube[-21:])[0]
    result['group'] = {names[row.j]: int(row.group) for row in frame.itertuples()}
    result['asof'] = dates[-1]
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--archive', type=Path)
    args = parser.parse_args()
    data = fit(json.loads((HERE / 'vintage.json').read_bytes()), args.archive)
    MODEL.write_text(json.dumps(data, indent=2, allow_nan=False) + '\n', encoding='utf-8')
