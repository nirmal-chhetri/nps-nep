"""Third archive adapter for the fixed historical experiment."""
import hashlib
from pathlib import Path
import zipfile
import numpy as np
import pandas as pd

COMMIT = '1a11e5ee2f43eff4508de1fdc439b75a07dd32aa'
SOURCE = {
    'person': 'Binaya Baral', 'version': COMMIT, 'uploader_license': 'MIT',
    'URL': 'https://github.com/binayabaral/nepal-market-data/tree/'+COMMIT,
    'download': 'https://codeload.github.com/binayabaral/nepal-market-data/zip/'+COMMIT,
    'file': 'market.zip',
    'sha256': '80d7e5a5aba6271bdde131f81b070763f77cf22b47f3e28dbc0c91792e4ec20f'
}


def aligned(close, previous, percentage):
    with np.errstate(divide='ignore', invalid='ignore'):
        discrepancy = np.abs(100*(close/previous - 1) - percentage)
    return np.isfinite(discrepancy) & (discrepancy <= .02 + 1e-10)


def baral(path):
    path = Path(path)
    if hashlib.sha256(path.read_bytes()).hexdigest() != SOURCE['sha256']:
        raise ValueError('Baral archive differs from the recorded ZIP. See baral.md.')
    base = 'nepal-market-data-'+COMMIT+'/data/'
    with zipfile.ZipFile(path) as z:
        directory = pd.read_csv(z.open(base+'reference/nepse-symbols.csv'))
        included = directory.instrument_type.eq('ordinary') & directory.status.eq('listed')
        names = sorted(directory.loc[included,'symbol'])
        if len(set(names)) != len(names):
            raise ValueError('Duplicate symbol in Baral directory')
        index = pd.read_csv(z.open(base+'nepse/NEPSE_INDEX.csv'))
        dates = pd.to_datetime(index['published_date'])
        cal = pd.DatetimeIndex(sorted(dates[dates.ge('2026-01-01')].unique()))
        frames = []
        off_clock = 0
        for name in names:
            data = pd.read_csv(z.open(base+'nepse/'+name+'.csv'))
            data['date'] = pd.to_datetime(data['published_date'])
            data = data[data.date.between(cal[0], cal[-1])].copy()
            data['symbol'] = name
            off_clock += int((~data.date.isin(cal)).sum())
            frames.append(data[data.date.isin(cal)])
    raw = pd.concat(frames, ignore_index=True)
    d = raw.drop_duplicates()
    conflicts = d.duplicated(['date','symbol'],keep=False)
    d = d[~conflicts]
    def grid(k):
        return d.pivot(index='date',columns='symbol',values=k).reindex(
            index=cal,columns=names).to_numpy(dtype=float)
    close, low, high, volume, amount, pct = (grid(k) for k in
        ['close','low','high','traded_quantity','traded_amount','per_change'])
    present = d.assign(seen=1).pivot(index='date',columns='symbol',values='seen').reindex(
        index=cal,columns=names).notna().to_numpy()
    valid = ((low>0) & (close>=low) & (close<=high) & (volume>0) & (amount>0) & np.isfinite(pct))
    previous = np.vstack((np.full(len(names), np.nan), close[:-1]))
    links = aligned(close, previous, pct)
    issues = np.select([~present, ~valid, ~links], [1,2,3], default=0)
    audit = dict(raw=len(raw), dates=len(cal), off_clock_rows=off_clock,
        directory_excluded=int((~included).sum()), symbols=len(names),
        duplicates=len(raw)-len(raw.drop_duplicates()), conflicting_rows=int(conflicts.sum()),
        valid=int(valid.sum()), invalid=int((present & ~valid).sum()),
        continuity='Reported change versus raw close change, tolerance 0.02 percentage point')
    return cal, close, amount, issues, audit
