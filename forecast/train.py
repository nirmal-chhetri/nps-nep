"""Strictly historical NEPSE evaluation and the next snapshot, using protocol.md."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import time

import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

HERE = Path(__file__).resolve().parent
SEED = 20261216
MODELS = ('frequency', 'shared', 'logistic', 'boosted', 'ensemble', 'previous', 'experimental')
CONTROL = [p+'_'+v for p in ('market','sector') for v in ('mean','sd','up','flat','count')]
CONTROL += ['index1','index5','index20','index_vol20']
FULL = CONTROL + ['ret','mom3','mom5','mom10','mom20','reversal','avg5','avg20',
                  'vol5','vol20','downside','strength14','atr14','position20','flat20',
                  'gap','body','location','relative_volume','relative_turnover','turnover',
                  'relative_index','relative_sector','cross_section']
CHART = FULL + ['prior_volume','cmf','vwap_gap','signed_volume','volume_trend','drawdown',
                'range_ratio','stochastic','gap_z','intra_z','return_z','prev_return',
                'prev_loc','rel_loc','close_pressure','loc_5','avg_gap','max_ret','min_ret',
                'trend','max_v','close_vwap','price','excess','residual','share_range','closing_move']
LABELS = ('down','flat','up')
FOLD = 20


def require(test, why):
    if not test:
        raise ValueError(why)


def read_bars(snapshot):
    cal = snapshot['cal']
    require(len(cal)>=300 and sorted(set(cal))==cal and cal[-1]==snapshot['end'],
            'Need >=300 ordered index dates ending on snapshot.end')
    n=min(360,len(cal))
    dates=cal[-n:]
    prices=np.asarray(snapshot['index'][-n:],dtype=float)
    require(len(prices)==n and np.isfinite(prices).all() and prices.min()>0,'Invalid index')
    firms=snapshot['firms']
    names=sorted(firms)
    sectors=[firms[s].get('sector') or 'Unknown' for s in names]
    cube=np.full((n,len(names),7),np.nan)
    seen=np.zeros(cube.shape[:2],dtype=bool)
    for j,s in enumerate(names):
        for row in firms[s]['rows']:
            d=row[0]-(len(cal)-n)
            if d<0: continue
            require(d<n and not seen[d,j] and len(row)==8,'Duplicate or unknown daily record')
            seen[d,j]=True
            cube[d,j]=row[1:]
    op,hi,lo,close,qty,amount,pct=cube.transpose(2,0,1)
    valid=(np.isfinite(cube).all(axis=2) & (cube[:,:,:6]>0).all(axis=2)
           & (lo<=op) & (op<=hi) & (lo<=close) & (close<=hi))
    link=np.zeros_like(valid)
    with np.errstate(divide='ignore',invalid='ignore'):
        link[1:]=valid[1:] & valid[:-1] & (np.abs(100*(close[1:]/close[:-1]-1)-pct[1:])<=.020000001)
    # At each origin, the trailing window ends on that date. Never require a future bar.
    eligible=np.zeros_like(valid)
    eligible[20:]=np.lib.stride_tricks.sliding_window_view(link[1:],20,axis=0).all(axis=-1)
    return dates,prices,np.array(names),np.array(sectors),cube,seen,valid,link,eligible


def safe_ratio(numer, denom, fallback=0.):
    return np.divide(numer,denom,out=np.full_like(numer,fallback,dtype=float),where=denom!=0)


def features(prices,names,sectors,cube,eligible):
    day,j=np.nonzero(eligible)
    require(len(day)>0,'No eligible observations')
    p=day[:,None]+np.arange(-20,1)
    op,hi,lo,c,volume,turn,_=cube[p,j[:,None],:].transpose(2,0,1)
    index=prices[p]
    now=c[:,-1]
    delta=np.diff(c,axis=1)
    ret=delta/c[:,:-1]
    r=ret[:,-1]
    atr=(np.maximum(hi[:,1:],c[:,:-1])-np.minimum(lo[:,1:],c[:,:-1]))[:,-14:].mean(axis=1)
    low=lo[:,-20:].min(axis=1)
    high=hi[:,-20:].max(axis=1)
    gains=np.maximum(delta[:,-14:],0).sum(axis=1)
    total=np.abs(delta[:,-14:]).sum(axis=1)
    x=pd.DataFrame(dict(day=day,j=j,symbol=names[j],sector=sectors[j],ret=r,
        up=(r>0).astype(float),flat=(r==0).astype(float),reversal=r-ret[:,-2],
        avg5=now/c[:,-5:].mean(axis=1)-1,avg20=now/c[:,-20:].mean(axis=1)-1,
        vol5=ret[:,-5:].std(axis=1),vol20=ret.std(axis=1),
        downside=np.sqrt(np.mean(np.minimum(ret,0)**2,axis=1)),
        strength14=safe_ratio(gains,total,.5),atr14=atr/now,position20=safe_ratio(now-low,high-low,.5),
        flat20=(ret==0).mean(axis=1),gap=op[:,-1]/c[:,-2]-1,body=now/op[:,-1]-1,
        location=safe_ratio(now-lo[:,-1],hi[:,-1]-lo[:,-1],.5),
        relative_volume=np.log(volume[:,-1]/volume[:,:-1].mean(axis=1)),
        relative_turnover=np.log(turn[:,-1]/turn[:,:-1].mean(axis=1)),turnover=np.log(turn[:,-1]),
        index_vol20=(np.diff(index,axis=1)/index[:,:-1]).std(axis=1)))
    for k in (3,5,10,20):
        x['mom'+str(k)]=now/c[:,-1-k]-1
    for k in (1,5,20):
        x['index'+str(k)]=index[:,-1]/index[:,-1-k]-1
    for p,cols in [('market',['day']),('sector',['day','sector'])]:
        g=x.groupby(cols,sort=False)
        x[p+'_mean']=g.ret.transform('mean')
        x[p+'_sd']=g.ret.transform('std',ddof=0)
        x[p+'_up']=g.up.transform('mean')
        x[p+'_flat']=g.flat.transform('mean')
        x[p+'_count']=np.log1p(g.ret.transform('size'))
    x['relative_index']=x.mom20-x.index20
    x['relative_sector']=r-x.sector_mean
    x['cross_section']=x.groupby('day').ret.rank(pct=True)
    require(np.isfinite(x[FULL].to_numpy()).all(),'Invalid derived data')
    return x


def _chart_window(x, cube, direction):
    """Twenty linked changes per row. Chunk the rolling windows for the full archive."""
    day, company = x.day.to_numpy(), x.j.to_numpy()
    sessions = day[:, None] - np.arange(19, -1, -1)
    company = company[:, None]
    high = cube[sessions, company, 1]
    low = cube[sessions, company, 2]
    close = cube[sessions, company, 3]
    previous = cube[sessions-1, company, 3]
    volume = cube[sessions, company, 4]
    total = volume.sum(axis=1)
    last = close[:, -1]
    location = safe_ratio(2*close-high-low, high-low)
    typical = (high+low+close)/3
    true_range = np.maximum(high, previous) - np.minimum(low, previous)
    bottom = low[:, -14:].min(axis=1)
    top = high[:, -14:].max(axis=1)
    signals = pd.DataFrame({
        'prior_volume': np.log(cube[sessions-1, company, 4].mean(axis=1)),
        'cmf': (location*volume).sum(axis=1)/total,
        'vwap_gap': last / ((typical*volume).sum(axis=1)/total) - 1,
        'signed_volume': (np.sign(close-previous)*volume).sum(axis=1)/total,
        'volume_trend': np.log(volume[:, -5:].mean(axis=1)/volume[:, :-5].mean(axis=1)),
        'drawdown': last/close.max(axis=1) - 1,
        'range_ratio': safe_ratio(true_range[:, -5:].mean(axis=1),
                                  true_range.mean(axis=1), 1.),
        'daily_return': last/previous[:, -1] - 1,
        'opening_gap': cube[day, company[:, 0], 0]/previous[:, -1] - 1,
        'stochastic': safe_ratio(last-bottom, top-bottom, .5),
    }, index=x.index)
    if not direction:
        return signals

    # Normalize today's open, body and return using the preceding 19 changes.
    def surprise(values):
        past = values[:, :-1]
        return safe_ratio(values[:, -1]-past.mean(axis=1), past.std(axis=1)).clip(-4, 4)

    opening = cube[sessions, company, 0]
    amount = cube[day, company[:, 0], 5]
    returns = (close-previous)/previous
    gaps = opening/previous - 1
    signals = signals.drop(columns=['daily_return', 'opening_gap'])
    signals['gap_z'] = surprise(gaps)
    signals['intra_z'] = surprise(close/opening - 1)
    signals['return_z'] = surprise(returns)
    signals['prev_return'] = returns[:, -2]
    signals['prev_loc'] = location[:, -2]
    signals['rel_loc'] = location[:, -1] - location[:, :-1].mean(axis=1)
    signals['close_pressure'] = location[:, -1] * x.relative_volume.clip(-3, 3)
    signals['loc_5'] = location[:, -5:].mean(axis=1)
    signals['avg_gap'] = gaps.mean(axis=1)
    signals['max_ret'] = returns.max(axis=1)
    signals['min_ret'] = returns.min(axis=1)
    signals['trend'] = safe_ratio(last-close.mean(axis=1), close.std(axis=1))
    signals['max_v'] = np.log(volume[:, -1]/volume[:, :-1].max(axis=1))
    signals['close_vwap'] = np.log(last*volume[:, -1]/amount).clip(-.1, .1)
    signals['price'] = np.log(last)
    signals['excess'] = x.ret - x.market_mean
    signals['residual'] = safe_ratio(signals.excess, x.vol20).clip(-4, 4)
    signals['share_range'] = (high[:, -1]-low[:, -1])/last
    signals['closing_move'] = np.sign(x.ret) * np.minimum(x.ret.abs()/.1, 1)**4
    return signals


def chart_signals(x, cube, *, direction=False):
    signals = pd.concat([_chart_window(x.iloc[i:i+25000], cube, direction)
                         for i in range(0, len(x), 25000)])
    require(np.isfinite(signals.to_numpy()).all(), 'Invalid chart signals')
    return signals


def label(x,close,seen,valid,link):
    # Outcomes are attached only after all predictor rows have been selected.
    x=x.copy()
    day=x.day.to_numpy()
    j=x.j.to_numpy()
    nxt=day+1
    pending=nxt>=len(close)
    k=np.minimum(nxt,len(close)-1)
    x['status']=np.select([pending,~seen[k,j],~valid[k,j],~link[k,j]],
                          ['pending','absent','invalid','discontinuity'],default='scored')
    x['y']=np.where(x.status.eq('scored'),1+np.sign(close[k,j]-close[day,j]),-1).astype(int)
    return x


def panel(snapshot):
    dates,idx,names,sectors,cube,seen,valid,link,eligible=read_bars(snapshot)
    x=features(idx,names,sectors,cube,eligible)
    x=pd.concat([x,chart_signals(x,cube,direction=True)],axis=1)
    return dates,label(x,cube[:,:,3],seen,valid,link)


def fit_block(x,dates,start,end, *, chart=True):
    # Origin t uses outcome labels through t, i.e. rows whose own origin is < t.
    tr=x[(x.day<start) & (x.y>=0)]
    te=x[(x.day>=start)&(x.day<end)].copy().reset_index(drop=True)
    require(tr.day.nunique()>=80 and set(tr.y)=={0,1,2},'Insufficient resolved training history')
    require(len(te)>0 and tr.day.max()+1<=te.day.min(),'Invalid forecast boundary')
    y=tr.y.to_numpy()
    wt=1/tr.groupby('day').day.transform('size').to_numpy()
    freq=np.bincount(y,weights=wt,minlength=3)+1
    out={'frequency':np.tile(freq/freq.sum(),(len(te),1))}
    def linear(cols):
        scaler=StandardScaler().fit(tr[cols],sample_weight=wt)
        model=LogisticRegression(C=1.,max_iter=600,tol=1e-8,solver='lbfgs')
        model.fit(scaler.transform(tr[cols]),y,sample_weight=wt)
        return model.predict_proba(scaler.transform(te[cols]))

    def trees(cols):
        boosted=HistGradientBoostingClassifier(loss='log_loss',max_iter=65,learning_rate=.05,
            max_leaf_nodes=9,max_depth=4,min_samples_leaf=250,l2_regularization=20,
            max_bins=96,early_stopping=False,random_state=SEED)
        boosted.fit(tr[cols],y,sample_weight=wt/wt.mean())
        return boosted.predict_proba(te[cols])

    out['shared'] = linear(CONTROL)
    out['logistic'] = linear(FULL)
    out['boosted'] = trees(FULL)
    out['previous'] = blend(out, 1.)
    if chart:
        out['experimental'] = (linear(CHART) + trees(CHART))/2
    for key,p in out.items():
        require(p.min()>0 and np.allclose(p.sum(axis=1),1),'Invalid probabilities for '+key)
    meta=dict(origin=dates[start],last_origin=dates[end-1],trained_through=dates[int(tr.day.max())+1],
              training=len(tr),training_dates=tr.day.nunique(),issued=len(te),scored=int((te.y>=0).sum()))
    return te,out,meta


def blend(probs,alpha):
    return (1-alpha)*probs['frequency']+alpha*(probs['logistic']+probs['boosted'])/2


def calibrate(frame,probs):
    use=frame.y>=0
    actual=np.eye(3)[frame.loc[use,'y'].to_numpy()]
    require(use.any(),'Empty calibration set')
    scores={}
    for alpha in (0.,.25,.5,.75,1.):
        loss=((blend(probs,alpha)[use]-actual)**2).sum(axis=1)
        scores[alpha]=float(pd.Series(loss).groupby(frame.loc[use,'day'].to_numpy()).mean().mean())
    return min(scores,key=scores.get),scores


def rounded(p):
    # Largest remainders keep the displayed three probabilities summing to one.
    scaled=p*1000000
    a=scaled.astype(np.int64)
    order=np.argsort(a-scaled,axis=1,kind='stable')
    missing=1000000-a.sum(axis=1)
    for i in range(3):
        use=np.flatnonzero(missing>i)
        a[use,order[use,i]]+=1
    require((a.sum(axis=1)==1000000).all() and a.min()>=0,'Rounding failure')
    return a/1000000


def bootstrap(d,block):
    v=np.asarray(d)
    n=len(v)
    rng=np.random.default_rng(SEED+block)
    starts=rng.integers(n,size=(3000,(n+block-1)//block))
    ix=((starts[:,:,None]+np.arange(block))%n).reshape(3000,-1)[:,:n]
    return np.quantile(np.nanmean(v[ix],axis=1),[.025,.975]).tolist()


def losses(frame,probs):
    y=frame.y.to_numpy()
    result={}
    for m,p in probs.items():
        up=p[:,2]/(p[:,2]+p[:,0])
        result[m+'_brier']=np.sum((p-np.eye(3)[y])**2,axis=1)
        result[m+'_move']=np.where(y==1,np.nan,(up-(y==2))**2)
        result[m+'_accuracy']=(p.argmax(axis=1)==y).astype(float)
        result[m+'_logloss']=-np.log(np.maximum(p[np.arange(len(y)),y],1e-15))
    return pd.DataFrame(result).groupby(frame.day.to_numpy()).mean()


def score_summary(daily):
    return {m:{k:float(daily[m+'_'+k].mean()) for k in ('brier','move','accuracy','logloss')}
            for m in MODELS}


def calibration(frame,pred):
    out={}
    for i,key in enumerate(LABELS):
        p=pred[:,i]
        y=(frame.y.to_numpy()==i).astype(float)
        bins=np.clip((p*10).astype(int),0,9)
        rows=[]
        for k in sorted(np.unique(bins)):
            mask=bins==k
            rows.append(dict(bin=int(k),n=int(mask.sum()),mean=float(p[mask].mean()),
                             actual=float(y[mask].mean())))
        out[key]=dict(mean=float(p.mean()),actual=float(y.mean()),bins=rows,
                      gap=sum(r['n']*abs(r['mean']-r['actual']) for r in rows)/len(y))
    return out


def evaluate(hist,probs,dates):
    mask=(hist.y>=0).to_numpy()
    t=hist[mask].reset_index(drop=True)
    prices={key:v[mask] for key,v in probs.items()}
    daily=losses(t,prices)
    report=dict(start=dates[int(t.day.min())+1],end=dates[int(t.day.max())+1],dates=len(daily),
        issued=len(hist),scored=len(t),moves=int(t.y.ne(1).sum()),symbols=int(t.symbol.nunique()),
        classes=np.bincount(t.y,minlength=3).tolist(),status=dict(Counter(hist.status)),
        models=score_summary(daily),calibration=calibration(t,prices['ensemble']))
    for candidate,destination in [('ensemble','comparisons'),('experimental','experimentalComparisons')]:
        report[destination]={}
        supported=True
        for m in ('frequency','shared'):
            report[destination][m]={}
            for k in ('brier','move'):
                d=daily[m+'_'+k]-daily[candidate+'_'+k]
                tests={str(n):bootstrap(d,n) for n in (5,10,20)}
                supported=supported and all(interval[0]>0 for interval in tests.values())
                report[destination][m][k]={'delta':float(d.mean()),'interval':tests['10'],'blocks':tests}
        if candidate=='ensemble':
            report['supported']=supported
    report['experimentalCalibration']=calibration(t,prices['experimental'])
    report['experimentalDescription']='Exploratory chart signals with equal logistic and boosted weights'
    report['chart_features'] = CHART
    gains = {'accuracy': daily.experimental_accuracy - daily.previous_accuracy,
             'brier': daily.previous_brier - daily.experimental_brier}
    report['chart_gain'] = {k:dict(delta=float(d.mean()), interval=bootstrap(d,10))
                            for k,d in gains.items()}
    report['regimes']={}
    ix=t.groupby('day').index20.first()
    for name,filter_ in [('falling',ix<-.03),('middle',ix.abs()<=.03),('rising',ix>.03)]:
        subset=daily.loc[filter_]
        report['regimes'][name]=dict(dates=len(subset),scored=int(t.day.isin(subset.index).sum()),
                                    models=score_summary(subset) if len(subset) else {})
    return report


def train(snapshot):
    dates,x=panel(snapshot)
    n=len(dates)
    forecast_start=n-101
    records=[]
    predictions={day:{} for day in dates[forecast_start:]}
    experimental={day:{} for day in predictions}
    out={m:[] for m in MODELS}
    log=[]
    with threadpool_limits(limits=1):
        validation,vprobs,meta=fit_block(x,dates,n-141,forecast_start,chart=False)
        alpha,grid=calibrate(validation,vprobs)
        print('Calibration',meta['origin'],'through',dates[forecast_start],'blend',alpha,flush=True)
        for start in range(forecast_start,n,FOLD):
            stop=min(start+FOLD,n)
            frame,probs,fold=fit_block(x,dates,start,stop)
            probs['ensemble']=blend(probs,alpha)
            for d,s,p in zip(frame.day,frame.symbol,rounded(probs['experimental']).tolist()):
                experimental[dates[d]][s]=p
            for d,s,p in zip(frame.day,frame.symbol,rounded(probs['ensemble']).tolist()):
                predictions[dates[d]][s]=p
            if start<n-1:
                log.append(fold)
                records.append(frame)
                for key in MODELS: out[key].append(probs[key])
            else:
                require(frame.status.eq('pending').all(),'Latest forecast has historical labels')
                current=fold
            print('Origin',fold['origin'],'cases',len(frame),flush=True)
    hist=pd.concat(records,ignore_index=True)
    report=evaluate(hist,{k:np.concatenate(v) for k,v in out.items()},dates)
    report.update(latest=len(predictions[dates[-1]]),folds=log,latest_fit=current,
        weight=alpha,blend_fit={**meta,'last_target':dates[forecast_start],
                               'grid':{str(k):v for k,v in grid.items()}},
        order=list(LABELS),target='Next NEPSE index date, conditional on a comparable fresh close',
        features=FULL,shared_features=CONTROL,source_revision=snapshot.get('rev'),
        protocol_sha256=sha256((HERE/'protocol.md').read_bytes().replace(b'\r\n',b'\n')).hexdigest(),
        extension_sha256=sha256((HERE/'extension.md').read_bytes().replace(b'\r\n',b'\n')).hexdigest(),
        versions=dict(sklearn=sklearn.__version__,numpy=np.__version__,pandas=pd.__version__))
    return dict(asof=dates[-1],predictions=predictions,experimental=experimental,report=report)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',type=Path,default=HERE.parent/'desk'/'market.json')
    parser.add_argument('--output',type=Path,default=HERE/'out.json')
    args=parser.parse_args()
    require(args.input.resolve()!=args.output.resolve(),'Use separate input and output files')
    start=time.perf_counter()
    raw=args.input.read_bytes()
    result=train(json.loads(raw))
    result['report']['input_sha256']=sha256(raw).hexdigest()
    encoded=json.dumps(result,separators=(',',':'),allow_nan=False)
    tmp=args.output.with_suffix(args.output.suffix+'.part')
    tmp.write_text(encoded,encoding='utf-8')
    tmp.replace(args.output)
    print('Wrote',args.output,'in',round(time.perf_counter()-start,2),'seconds')


if __name__=='__main__':
    main()
