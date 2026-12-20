"""Chronological close-direction and next-open scenario checks. See long.md."""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
from urllib.request import urlopen
import zipfile
import numpy as np
import pandas as pd
if __package__:
    from .net import returns
else:
    from net import returns

HERE=Path(__file__).resolve().parent
HORIZONS=(5,20,60,120,240)
QUANTILES=(np.arange(51)+.5)/51


def history(s,archive=None):
    rev=s['rev']
    if not (len(rev)==40 and all(x in 'abcdef0123456789' for x in rev)):
        raise ValueError('Invalid revision')
    url='https://codeload.github.com/binayabaral/nepal-market-data/zip/'+rev
    data=archive.read_bytes() if archive else urlopen(url,timeout=60).read(24000001)
    if sha256(data).hexdigest()!=s['hashes'][0]:
        raise ValueError('Archive does not match the Desk snapshot')
    start=int(np.searchsorted(s['cal'],'2017-01-01'))
    dates=s['cal'][start:]
    index=np.array(s['index'][start:],float)
    names=np.array(sorted(s['firms']))
    if dates[-1]!=s['end'] or len(dates)<800:
        raise ValueError('Incomplete market calendar')
    cube=np.full((len(dates),len(names),7),np.nan)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if sum(r.file_size for r in z.infolist())>200000000:
            raise ValueError('Unexpected archive size')
        root='nepal-market-data-'+rev+'/data/nepse/'
        for j,sym in enumerate(names):
            name=root+sym+'.csv'
            if name not in z.namelist():
                continue
            d=pd.read_csv(z.open(name),index_col='published_date')
            d=d[~d.index.duplicated(keep=False)].reindex(dates)
            cube[:,j]=d[['open','high','low','close','traded_quantity','traded_amount','per_change']].to_numpy(float)
    return dates,index,names,cube


def prepare(index,cube):
    o,hi,lo,c,v,a,m=cube.transpose(2,0,1)
    ok=np.isfinite(cube).all(axis=2)&(cube[:,:,:6]>0).all(axis=2)
    ok &= (lo<=o)&(o<=hi)&(lo<=c)&(c<=hi)
    with np.errstate(divide='ignore',invalid='ignore'):
        r=c[1:]/c[:-1]-1
    link=np.zeros_like(ok)
    link[1:]=ok[1:]&ok[:-1]&(np.abs(100*r-m[1:])<=.020000001)
    # Prefix counts let us check any closed range of links in constant time.
    gaps=(~link).cumsum(axis=0)
    t,j=np.nonzero(gaps[20:]==gaps[:-20])
    t=t+20
    ri=index[t]/index[t-20]-1
    rs=c[t,j]/c[t-20,j]-1
    sd=np.std(r[t[:,None]-np.arange(1,21),j[:,None]],axis=1)
    med=pd.Series(sd).groupby(t).transform('median').to_numpy()
    group=(ri>0).astype(int)*4+(rs>ri).astype(int)*2+(sd>med).astype(int)
    origin=pd.DataFrame(dict(day=t,j=j,group=group,close=c[t,j]))
    return origin,gaps,o,c,(v>=1000)&(hi>lo)&ok


def outcomes(panel,h):
    origin,gaps,o,c,liquid=panel
    t=origin.day.to_numpy()
    j=origin.j.to_numpy()
    n=len(c)
    k=np.minimum(t+h,n-1)
    z=np.minimum(t+h+1,n-1)
    q=np.minimum(t+1,n-1)
    observed=(t+h<n)&(gaps[k,j]==gaps[t,j])
    held=(t+h+1<n)&(gaps[z,j]==gaps[t,j])&liquid[q,j]&liquid[z,j]
    x=origin.copy()
    x['y']=np.where(observed,1+np.sign(c[k,j]-c[t,j]),np.nan)
    raw=np.full(len(t),np.nan)
    net=np.full(len(t),np.nan)
    buy=o[q[held],j[held]]
    sell=o[z[held],j[held]]
    raw[held]=sell/buy-1
    net[held]=returns(buy,sell)
    x['raw']=raw
    x['net']=net
    return x


def distribution(d,field,pooled):
    days=d.day.nunique()
    if days<30 or (not pooled and len(d)<200):
        return None
    if field=='y':
        counts=np.bincount(d.y.astype(int),minlength=3)+1
        values=counts/counts.sum()
    else:
        values=np.quantile(d.raw,QUANTILES)
    return dict(values=values,n=len(d),days=int(days),pooled=pooled,
                last=int(d.day.max()))


def fit(x,h,cut):
    fitted={}
    for k,offset in [('y',h),('raw',h+1)]:
        d=x[(x.day+offset<cut)&x[k].notna()]
        base=distribution(d,k,True)
        lookup={-1:base}
        for g,sub in d.groupby('group'):
            lookup[g]=distribution(sub,k,False) or base
        fitted[k]=[lookup.get(g,base) for g in range(8)]+[base]
    return fitted


def scenario_p(c,q):
    # Bound peak memory while keeping each simulated price on its own fee bracket.
    values=[]
    for i in range(0,len(c),1000):
        entry=c[i:i+1000,None]
        values.append((returns(entry,entry*(1+q[i:i+1000]))>0).mean(axis=1))
    return np.concatenate(values)


def evaluate(x,h,dates):
    years=np.array([int(k[:4]) for k in dates])
    reports=[]
    tested=[]
    n=len(dates)
    for yr in np.unique(years[years>=2023]):
        ix=np.flatnonzero(years==yr)
        start=int(ix[0])
        tables=fit(x,h,start)
        te=x[(x.day>=start)&(x.day<=ix[-1])].copy()
        audit={'origin':dates[start],'last_origin':dates[int(ix[-1])]}
        for field,offset in [('y',h),('raw',h+1)]:
            table=tables[field]
            base=table[-1]
            audit[field+'_trained_through']=dates[base['last']+offset] if base else None
            audit[field+'_training']=base['n'] if base else 0
            if base is None:
                continue
            take=te[field].notna()
            if not take.any():
                continue
            groups=te.loc[take,'group'].to_numpy()
            vals=np.array([row['values'] for row in table])[groups]
            if field=='y':
                y=te.loc[take,'y'].to_numpy(int)
                truth=np.eye(3)[y]
                te.loc[take,'accuracy']=(vals.argmax(axis=1)==y).astype(float)
                te.loc[take,'baseline']=(base['values'].argmax()==y).astype(float)
                te.loc[take,'brier']=((vals-truth)**2).sum(axis=1)
                te.loc[take,'base_brier']=((base['values']-truth)**2).sum(axis=1)
                te.loc[take,'up']=vals[:,2]
            else:
                enter=te.loc[take,'close'].to_numpy()
                p=scenario_p(enter,vals)
                q=scenario_p(enter,np.broadcast_to(base['values'],vals.shape))
                target=(te.loc[take,'net'].to_numpy()>0).astype(float)
                te.loc[take,'net_positive']=target
                te.loc[take,'net_brier']=(p-target)**2
                te.loc[take,'base_net_brier']=(q-target)**2
                te.loc[take,'net_probability']=p
                te.loc[take,'net_mean']=te.loc[take,'net']
        reports.append(audit)
        tested.append(te)
    v=pd.concat(tested,ignore_index=True)
    for key in ('accuracy','baseline','brier','base_brier','up','net_positive','net_brier',
                'base_net_brier','net_mean','net_probability'):
        if key not in v:
            v[key]=np.nan
    scored=v[v.brier.notna()]
    raw=v[v.net_brier.notna()]
    result=dict(scored=len(scored),net_scored=len(raw),issued=len(v),
        mature=int((v.day+h<n).sum()),net_mature=int((v.day+h+1<n).sum()),
        dates=int(scored.day.nunique()),net_dates=int(raw.day.nunique()),
        start=dates[int(scored.day.min())] if len(scored) else None,
        end=dates[int(scored.day.max())] if len(scored) else None,
        folds=reports,block=max(h,20),calibration=[])
    for frame,keys in [(scored,['accuracy','baseline','brier','base_brier']),
                       (raw,['net_positive','net_mean','net_probability','net_brier','base_net_brier'])]:
        daily=frame.groupby('day')[keys].mean()
        for k in keys:
            result[k]=float(daily[k].mean()) if len(daily) else None
        block=max(h,20)
        m=len(daily)
        score=keys[-2]
        result[score+'_interval']=None
        if m>=2*block:
            diff=(daily[keys[-1]]-daily[score]).to_numpy()
            gen=np.random.default_rng(42000+h)
            starts=gen.integers(m,size=(2000,(m+block-1)//block))
            indices=((starts[:,:,None]+np.arange(block))%m).reshape(2000,-1)[:,:m]
            result[score+'_interval']=np.quantile(diff[indices].mean(axis=1),[.025,.975]).tolist()
    for k,s in scored.groupby((scored.up*10).astype(int)):
        result['calibration'].append(dict(bin=int(k),n=len(s),mean=float(s.up.mean()),actual=float(s.y.eq(2).mean())))
    return result


def generate(s,archive,digest):
    dates,index,names,cube=history(s,archive)
    panel=prepare(index,cube)
    n=len(dates)
    pred={}
    report={}
    for h in HORIZONS:
        x=outcomes(panel,h)
        r=report[str(h)]=evaluate(x,h,dates)
        tables=fit(x,h,n)
        for row in x[x.day==n-1].itertuples():
            direction=tables['y'][row.group]
            raw=tables['raw'][row.group]
            if not direction or not raw:
                continue
            # Preserve an exact sum of 1 in millionths.
            counts=np.rint(1e6*direction['values']).astype(int)
            counts[counts.argmax()]+=1_000_000-counts.sum()
            pred.setdefault(names[row.j],{})[str(h)]=dict(
                direction=(counts/1e6).tolist(),returns=raw['values'].round(8).tolist(),
                n=raw['n'],n_direction=direction['n'],days=raw['days'],direction_days=direction['days'],
                pooled=raw['pooled'],direction_pooled=direction['pooled'])
        print(h,r['scored'],r['accuracy'],r['baseline'],r['net_scored'],r['net_mean'],flush=True)
    return dict(asof=dates[-1],input_sha256=digest,archive_sha256=s['hashes'][0],revision=s['rev'],
                history_start=dates[0],sessions=n,predictions=pred,report=report)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,default=HERE/'vintage.json')
    p.add_argument('--output',type=Path,default=HERE/'long.json')
    p.add_argument('--archive',type=Path,help='Local Baral ZIP matching the snapshot. Otherwise fetch by revision.')
    args=p.parse_args()
    raw=args.input.read_bytes()
    obj=generate(json.loads(raw),args.archive,sha256(raw).hexdigest())
    args.output.write_text(json.dumps(obj,separators=(',',':'),allow_nan=False),encoding='utf-8')


if __name__=='__main__':
    main()
