"""Separate open-to-open NEPSE cost experiment, as specified in net.md."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import time

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

if __package__:
    from . import train
else:
    import train

HERE = Path(__file__).resolve().parent
HORIZONS = (3, 5, 10)
SEED = 20261217
LOT, SLIP, TAX = 10, .002, .10
COLS = train.FULL + ['cost_drag']
TREE = dict(max_iter=40, learning_rate=.04, max_leaf_nodes=7, max_depth=3,
            min_samples_leaf=300, l2_regularization=50., max_bins=64,
            early_stopping=False, random_state=SEED)


def money(x):
    """Mirror Math.round(abs(n)*100*(1+Number.EPSILON)) and restore sign."""
    v = np.asarray(x, dtype=float)
    p = np.abs(v)*100*(1+np.finfo(float).eps)
    low = np.floor(p)
    return np.sign(v)*(low+(p-low >= .5))/100


def fees(gross):
    """Per-side fee on rounded gross from desk/engine.js."""
    g = np.asarray(gross, dtype=float)
    rate = np.select([g<=50_000,g<=500_000,g<=2_000_000,g<=10_000_000],
                     [.0036,.0033,.0031,.0027], default=.0024)
    return money(np.where(g>0,np.maximum(10.,g*rate)+g*.00015+25,0.))


def cashflows(entry, exit_open):
    """One independent, fully funded ten-share hypothetical round trip."""
    buy = money(np.asarray(entry,dtype=float)*(1+SLIP)*LOT)
    sell = money(np.asarray(exit_open,dtype=float)*(1-SLIP)*LOT)
    basis = buy/LOT
    tax = money(np.maximum(0.,sell-basis*LOT)*TAX)
    outlay = money(buy+fees(buy))
    receipt = money(sell-fees(sell)-tax)
    return outlay, receipt, tax


def returns(entry, exit_open):
    outlay, receipt, _ = cashflows(entry,exit_open)
    return money(receipt-outlay)/outlay


def build_inputs(snapshot):
    dates, idx, names, sectors, cube, seen, valid, link, ok = train.read_bars(snapshot)
    x = train.features(idx,names,sectors,cube,ok)
    close = cube[x.day.to_numpy(), x.j.to_numpy(), 3]
    x['cost_drag'] = -returns(close,close)
    return dates,x,(cube,seen,valid,link)


def outcomes(x, bars, h):
    """The cohort is already fixed. No path exclusions affect who gets an estimate."""
    cube,seen,valid,link = bars
    t,j = x.day.to_numpy(),x.j.to_numpy()
    exit_day = t+h+1
    status = np.full(len(t),'scored',dtype='<U24')
    status[exit_day>=len(cube)] = 'pending'
    for k in range(1,h+2):
        active = np.flatnonzero(status=='scored')
        d,s = t[active]+k,j[active]
        rules = [~seen[d,s], ~valid[d,s], ~link[d,s]]
        reasons = ['absent','invalid','discontinuity']
        if k in (1,h+1):
            which = 'entry' if k==1 else 'exit'
            rules += [cube[d,s,1]<=cube[d,s,2],cube[d,s,4]<1_000]
            reasons += [which+'_single_price',which+'_thin']
        status[active] = np.select(rules,reasons,default='scored')
    ok = status=='scored'
    y = np.full(len(t),np.nan)
    entry = cube[t[ok]+1,j[ok],0]
    sale = cube[exit_day[ok],j[ok],0]
    y[ok] = returns(entry,sale)
    train.require(np.isfinite(y[ok]).all(),'Non-finite outcomes')
    return pd.DataFrame(dict(day=t,exit_day=exit_day,status=status,y=y))


def fit_block(x, labels, dates, start, stop):
    tr = (labels.exit_day<=start) & labels.y.notna()
    te = (x.day>=start) & (x.day<stop)
    target = labels.loc[tr,'y'].to_numpy()
    up = (target>0).astype(int)
    train.require(te.any() and x.loc[tr,'day'].nunique()>=80 and np.unique(up).size==2,
                  'Insufficient historical cases for the cost experiment')
    train.require(labels.loc[tr,'exit_day'].max()<=x.loc[te,'day'].min(), 'Unmatured label')
    weights = 1./x.loc[tr].groupby('day').day.transform('size').to_numpy()
    z,w = x.loc[tr,COLS].to_numpy(),x.loc[te,COLS].to_numpy()
    scaler = StandardScaler().fit(z,sample_weight=weights)
    lin_train, lin_test = scaler.transform(z),scaler.transform(w)
    prob0 = float(np.average(up,weights=weights))
    mean0 = float(np.average(target,weights=weights))
    logistic = LogisticRegression(C=.05,max_iter=600,tol=1e-8,solver='lbfgs')
    logistic.fit(lin_train,up,sample_weight=weights)
    ridge = Ridge(alpha=100.,solver='cholesky').fit(lin_train,target,sample_weight=weights)
    binary_tree = HistGradientBoostingClassifier(loss='log_loss',**TREE)
    tree_weights = weights/weights.mean()
    binary_tree.fit(z,up,sample_weight=tree_weights)
    reg_tree = HistGradientBoostingRegressor(loss='squared_error',**TREE)
    reg_tree.fit(z,target,sample_weight=tree_weights)
    prob = .35*prob0+.40*logistic.predict_proba(lin_test)[:,1]+.25*binary_tree.predict_proba(w)[:,1]
    estimate = .40*mean0+.35*ridge.predict(lin_test)+.25*reg_tree.predict(w)
    train.require(np.isfinite(estimate).all() and np.all((0<=prob)&(prob<=1)),'Invalid estimate')
    frame = labels.loc[te].copy()
    frame['symbol'] = x.loc[te,'symbol']
    frame['prob'],frame['estimate'] = prob,estimate
    frame['base_prob'],frame['base_estimate'] = prob0,mean0
    fold = dict(origin=dates[start], last_origin=dates[stop-1],
                trained_through=dates[int(labels.loc[tr,'exit_day'].max())],
                last_training_origin=dates[int(x.loc[tr,'day'].max())],
                training=int(tr.sum()), training_dates=int(x.loc[tr,'day'].nunique()),
                issued=len(frame),scored=int(frame.y.notna().sum()),
                base_probability=prob0,base_return=mean0)
    return frame,fold


def block_interval(diff,size):
    n=len(diff)
    rng=np.random.default_rng(SEED+size)
    starts=rng.integers(n,size=(3000,(n+size-1)//size))
    days=((starts[:,:,None]+np.arange(size))%n).reshape(3000,-1)[:,:n]
    return np.quantile(diff[days].mean(axis=1),[.025,.975]).tolist()


def summarize(all_cases, dates, h, folds):
    t=all_cases[all_cases.y.notna()].copy()
    train.require(t.day.nunique()>30,'Insufficient test dates')
    t['positive']=t.y.gt(0).astype(float)
    status=dict(Counter(all_cases.status))
    pending=status.get('pending',0)
    report=dict(start=dates[int(t.day.min())],end=dates[int(t.day.max())],
        dates=int(t.day.nunique()),first_exit=dates[int(t.exit_day.min())],
        last_exit=dates[int(t.exit_day.max())],issued=len(all_cases),scored=len(t),
        pending=pending,excluded=len(all_cases)-len(t)-pending,status=status,folds=folds,
        symbols=int(t.symbol.nunique()),positive=int(t.positive.sum()),horizon=h,
        lot=LOT,slippage=SLIP,tax=TAX,minimum_volume=1000)
    for k,p,r in [('model',t.prob,t.estimate),('base',t.base_prob,t.base_estimate)]:
        t[k+'_brier']=(p-t.positive)**2
        t[k+'_mae']=(r-t.y).abs()
        t[k+'_mse']=(r-t.y)**2
    daily=t.groupby('day').mean(numeric_only=True)
    report.update(positive_rate=float(daily.positive.mean()),mean_return=float(daily.y.mean()))
    for k,p,r in [('model','prob','estimate'),('base','base_prob','base_estimate')]:
        metrics={loss:float(daily[k+'_'+loss].mean()) for loss in ('brier','mae','mse')}
        metrics.update(rmse=metrics['mse']**.5,mean_probability=float(daily[p].mean()),
                       mean_return=float(daily[r].mean()))
        report[k]=metrics
    report['comparison']={}
    for loss in ('brier','mae','mse'):
        diff=(daily['base_'+loss]-daily['model_'+loss]).to_numpy()
        blocks={str(k):block_interval(diff,k) for k in (10,20,30)}
        report['comparison'][loss]={'delta':float(diff.mean()),'interval':blocks['20'],'blocks':blocks}
    report['calibration']=[
        dict(bin=int(k),n=len(g),mean=float(g.prob.mean()),actual=float(g.positive.mean()))
        for k,g in t.groupby((10*t.prob).astype(int).clip(upper=9))]
    return report


def run(snapshot, digest):
    dates,x,bars=build_inputs(snapshot)
    n=len(dates)
    predictions={d:{} for d in dates[-101:]}
    report={}
    with threadpool_limits(limits=1):
        for h in HORIZONS:
            labels=outcomes(x,bars,h)
            frames,folds=[],[]
            for start in range(n-101,n,20):
                frame,meta=fit_block(x,labels,dates,start,min(start+20,n))
                frames.append(frame)
                folds.append(meta)
            all_cases=pd.concat(frames,ignore_index=True)
            for t,s,p,r in zip(all_cases.day,all_cases.symbol,all_cases.prob,all_cases.estimate):
                predictions[dates[t]].setdefault(s,{})[str(h)]=[round(p,8),round(r,8)]
            score=report[str(h)]=summarize(all_cases,dates,h,folds)
            print(h,'sessions,',score['scored'],'scored, Brier model/base',
                  score['model']['brier'],score['base']['brier'],flush=True)
    return dict(asof=dates[-1],input_sha256=digest,predictions=predictions,report=report)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',type=Path,default=HERE.parent/'desk'/'market.json')
    parser.add_argument('--output',type=Path,default=HERE/'net.json')
    args=parser.parse_args()
    train.require(args.input.resolve()!=args.output.resolve(),'Use a separate output file')
    begin=time.perf_counter()
    raw=args.input.read_bytes()
    result=run(json.loads(raw),sha256(raw).hexdigest())
    tmp=args.output.with_suffix(args.output.suffix+'.part')
    tmp.write_text(json.dumps(result,separators=(',',':'),allow_nan=False),encoding='utf-8')
    tmp.replace(args.output)
    print('Wrote',args.output,'in',round(time.perf_counter()-begin,2),'seconds')


if __name__=='__main__':
    main()
