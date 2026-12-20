"""Offline 20-session NEPSE rank comparison. Run from kit root."""
from pathlib import Path
import json,hashlib
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits
import net, train
import lightgbm,catboost
ROOT=Path(__file__).resolve().parent

def study(raw):
    dates,x,bars=net.build_inputs(json.loads(raw))
    y=net.outcomes(x,bars,20)
    x=x.copy()
    x['result']=y.y
    x['target']=x.groupby('day').result.rank(pct=True)
    x['liquid']=np.exp(x.turnover)>=1e6
    models=['Low volatility','Momentum','LightGBM','CatBoost','Equal blend']
    reports={k:[] for k in models+['All eligible']}
    current={}
    for d in range(len(dates)-1-6*22,len(dates),22):
        tr=x[(x.day+21<=d)&x.target.notna()&x.liquid]
        te=x[(x.day==d)&x.liquid].copy()
        assert tr.day.max()+21<=d and len(te)>10
        te['Low volatility']=-te.vol20
        te['Momentum']=te.mom20
        for name,clf in [
          ('LightGBM',lightgbm.LGBMRegressor(n_estimators=60,num_leaves=9,min_child_samples=150,learning_rate=.04,random_state=53,n_jobs=1,verbosity=-1)),
          ('CatBoost',catboost.CatBoostRegressor(iterations=60,depth=4,learning_rate=.04,verbose=False,allow_writing_files=False,random_seed=53,thread_count=1))]:
            clf.fit(tr[net.COLS],tr.target)
            te[name]=clf.predict(te[net.COLS])
        te['Equal blend']=(te.LightGBM+te.CatBoost)/2
        if d==len(dates)-1:
            current={k:round(float(v)*100,2) for k,v in zip(te.symbol,te['Equal blend'].rank(pct=True))}
            break
        for name in reports:
            chosen=te if name=='All eligible' else te.nlargest(int(np.ceil(len(te)/10)),name)
            v=chosen.result.dropna()
            reports[name].append(dict(origin=dates[d],trained=dates[tr.day.max()+21],exit=dates[d+21],selected=len(chosen),resolved=len(v),mean=float(v.mean()) if len(v) else None))
    return dict(asof=dates[-1],sha256=hashlib.sha256(raw).hexdigest(),models=reports,ranks=current,versions=[lightgbm.__version__,catboost.__version__])
if __name__=='__main__':
    with threadpool_limits(limits=1):
        out=study((ROOT/'vintage.json').read_bytes())
    (ROOT/'rank.json').write_text(json.dumps(out,allow_nan=False))
    for k,v in out['models'].items():print(k,np.mean([d['mean'] for d in v]))
