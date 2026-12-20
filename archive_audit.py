"""Read pinned archives. Count source conflicts without exposing complete data feeds."""
import argparse, json
from pathlib import Path
import pandas as pd
import numpy as np
from study import archive, regmi, MANIFEST, ROOT

def load(base,key):
    if key == 'dinkarregmi':
        d = regmi(base)
        return d.assign(symbol=d.name)
    with archive(base,key) as z:
        if key=='bibeksapkota22':
            return pd.read_csv(z.open('NEPSE Data.csv'),parse_dates=['trade_date']).rename(columns={
                'trade_date':'date','open_price':'open','high_price':'high','low_price':'low',
                'close_price':'close','prev_close':'ref'})
        files = []
        for filename in sorted(z.namelist()):
            if not filename.endswith('.csv'): continue
            f = pd.read_csv(z.open(filename))
            f.columns = [x.lower() for x in f.columns]
            f = f.rename(columns={'published_date':'date','traded_quantity':'volume'})
            if 'symbol' not in f: f['symbol'] = Path(filename).stem
            files.append(f[['date','symbol','open','high','low','close','volume']])
        d = pd.concat(files,ignore_index=True)
        d.date = pd.to_datetime(d.date)
        return d

def describe(d,spec):
    meta = {**spec,'raw':len(d)}
    d = d[d.close.notna()].copy()
    d = d.sort_values(['symbol','date'])
    dates = pd.DatetimeIndex(sorted(d.date.unique()))
    sequence = pd.Series(dates.get_indexer(d.date),index=d.index)
    duplicate = d.duplicated(['symbol','date'])
    same = ['open','high','low','close','volume'] if 'open' in d else ['high','low','close','volume']
    rep = ((d[same].eq(d[same].shift())).all(axis=1) & d.symbol.eq(d.symbol.shift()) &
           sequence.diff().eq(1))
    meta.update(rows=len(d),dates=len(dates),keys=int(d.symbol.nunique()),
        first=str(dates.min().date()),last=str(dates.max().date()),nonpositive=int((d.close<=0).sum()),
        duplicates=int(duplicate.sum()),range_issues=int((~d.close.between(d.low,d.high)).sum()),
        rep=int(rep.sum()),late=int((d.created_at.str[:10] > d.date.dt.strftime('%Y-%m-%d')).sum()) if 'created_at' in d else None)
    return meta

def audit(base):
    stats = {}
    keep = {}
    for key, spec in MANIFEST.items():
        d = load(base,key)
        stats[key] = describe(d,spec)
        if key!='dinkarregmi':
            d = d[d.close.notna()].sort_values(['symbol','date']).reset_index(drop=True)
            if d.duplicated(['date','symbol']).any():
                raise ValueError('Resolve duplicate keys before joining')
            keep[key] = d
    a,b,c = [keep[k] for k in ('bibeksapkota22','rohankasichhwa','ibliss')]
    before = a.date < '2025-09-23'
    ltp = []
    for mask in (before,~before):
        v=a.loc[mask]
        ltp.append(dict(n=len(v),different=int(v.close.ne(v.ltp).sum()),dates=int(v.date.nunique())))
    seq=pd.Series(pd.DatetimeIndex(sorted(a.date.unique())).get_indexer(a.date))
    past=a.close.shift()
    pair=a.symbol.eq(a.symbol.shift()) & seq.diff().eq(1) & (a.ref>0) & (past>0) & (a.close>0)
    change=pair & past.ne(a.ref)
    flip=change & (np.sign(a.close-past)!=np.sign(a.close-a.ref))
    joins=[]
    for i,j,x,y in [('Sapkota','Kasichhwa',a,b),('Sapkota','Aryal',a,c),('Kasichhwa','Aryal',b,c)]:
        data=x.merge(y,on=['date','symbol'],validate='1:1')
        conflicts=data[data.close_x!=data.close_y]
        joins.append(dict(pair=i+' × '+j,common=len(data),same=len(data)-len(conflicts),
                          symbols=int(data.symbol.nunique()),conflicts=len(conflicts),conflict_dates=int(conflicts.date.nunique()),
                          first=str(data.date.min().date()),last=str(data.date.max().date())))
    pool=a.date.between(b.date.min(),b.date.max()) & a.symbol.isin(b.symbol.unique())
    extra=a.loc[pool].merge(b,on=['date','symbol'],how='left',indicator=True)
    extra=extra[extra._merge=='left_only']
    events = json.loads((ROOT/'examples.json').read_text())['checks']
    for ex in events:
        prev=a[(a.symbol==ex['id']) & (a.date==ex['prior_date'])].iloc[0]
        nxt=a[(a.symbol==ex['id']) & (a.date==ex['next_date'])].iloc[0]
        assert prev.close==ex['prior_close'] and nxt.ref==ex['next_prev_close'] and nxt.close==ex['next_close']
        assert round(prev.close/(1+ex['bonus_percent']/100),2)==nxt.ref
    return dict(sources=stats,joins=joins,ltp=ltp,pairs=int(pair.sum()),changed=int(change.sum()),
                flips=int(flip.sum()),events=events,extra=len(extra),last_only=int(extra.date.eq(b.date.max()).sum()))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('data',type=Path)
    result=audit(parser.parse_args().data)
    (ROOT/'public'/'audit.json').write_text(json.dumps(result,indent=2,allow_nan=False))
    print(json.dumps(result,indent=1))
