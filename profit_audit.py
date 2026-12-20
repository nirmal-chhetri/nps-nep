from pathlib import Path
import json,sys,hashlib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from threadpoolctl import threadpool_limits
from forecast import long,net
import audit_nepse

def index_audit(file):
    assert hashlib.sha256(file.read_bytes()).hexdigest()==audit_nepse.FILES['lag20'][1]
    df=pd.read_csv(file)
    assert df.f_date.is_monotonic_increasing
    y=df.Log_Return.to_numpy()
    a=int(.8*len(y))
    lag=df.iloc[:,3:23].to_numpy()
    extra=df.iloc[:,23:].to_numpy()
    assert np.allclose(lag[1:,0],y[:-1])
    estimates={'Prior sign':lag[a:,0],'Flat':np.zeros(len(y)-a)}
    for label,X in [('Contaminated',np.c_[lag,extra]),('Shifted',np.c_[lag,np.roll(extra,1,axis=0)]),('Lags',lag)]:
        out=[]
        for t in range(a,len(y),100):
            model=HistGradientBoostingRegressor(max_iter=80,learning_rate=.05,max_leaf_nodes=12,early_stopping=False,random_state=42)
            model.fit(X[1:t],y[1:t])
            out.extend(model.predict(X[t:t+100]))
        estimates[label]=np.array(out)
    obs=y[a:]
    scores={k:dict(hits=int((np.sign(p)==np.sign(obs)).sum()),mae_bp=round(float(np.abs(p-obs).mean()*1e4),3)) for k,p in estimates.items()}
    scores['Always up']={'hits':int((obs>0).sum())}
    # Additional paired check, contiguous blocks of 20 market sessions.
    diff=(np.sign(estimates['Shifted'])==np.sign(obs)).astype(float)-(np.sign(estimates['Prior sign'])==np.sign(obs))
    rng=np.random.default_rng(25)
    ids=(rng.integers(len(obs),size=(5000,64,1))+np.arange(20))%len(obs)
    interval=np.quantile(diff[ids.reshape(5000,-1)[:,:len(obs)]].mean(axis=1)*100,[.025,.975])
    return dict(direction_gap_ci=list(interval),start=df.f_date[a],end=df.f_date.iloc[-1],n=len(obs),scores=scores)

def test(file):
    snap=json.loads(Path('forecast/vintage.json').read_text())
    dates,index,names,cube=long.history(snap,file)
    origin,gaps,o,c,liq=long.prepare(index,cube)
    amount=cube[:,:,5]
    rows=[]
    first=int(np.searchsorted(dates,'2019'))
    for t in range(first,len(dates)-21):
        ids=np.where(gaps[t]==gaps[t-20])[0]
        j=ids[np.median(amount[t-19:t+1,ids],axis=0)>=1e6]
        if len(j)<20:continue
        past=c[t-20:t+1,j]
        scores={'All':np.ones(len(j)),'Momentum':past[-1]/past[0],'Reversal':-past[-1]/past[-6],
                'Low volatility':-np.std(past[1:]/past[:-1]-1,axis=0),
                'Turnover surge':amount[t,j]/np.median(amount[t-19:t+1,j],axis=0),
                'Near high':past[-1]/past.max(axis=0)}
        for label,score in scores.items():
            picks=j if label=='All' else j[np.argsort(-score,kind='stable')[:int(np.ceil(.1*len(j)))]]
            ok=(gaps[t+21,picks]==gaps[t,picks])&liq[t+1,picks]&liq[t+21,picks]
            k=picks[ok]
            buy=o[t+1,k]
            sell=o[t+21,k]
            def calc(q,slip):
                net.LOT=q
                net.SLIP=slip
                return net.returns(buy,sell)
            primary=calc(100,.002)
            rows.append(dict(offset=(t-first)%23,date=dates[t],exit=dates[t+21],strategy=label,chosen=len(picks),resolved=len(k),
                gross=np.mean(sell/buy-1) if len(k) else np.nan,net=np.mean(primary) if len(k) else np.nan,small=np.mean(calc(10,.002)) if len(k) else np.nan,stress=np.mean(calc(100,.005)) if len(k) else np.nan,
                adverse=(primary.sum()-.20*(~ok).sum())/len(picks),symbols=' '.join(names[picks]),missing=' '.join(names[picks[~ok]])))
    df=pd.DataFrame(rows)
    # Additional sensitivity analysis. Vary start offset without picking a winner.
    paired=df.pivot(index=['offset','date'],columns='strategy',values='net').dropna()
    offsets=paired.sub(paired.All,axis=0).groupby(level=0).mean()*100
    offsets.to_csv('profit_offsets.csv')
    df=df.loc[df.offset==0].copy()
    df.to_csv('profit_cycles.csv',index=False)
    # Use dates with all strategies represented for paired comparisons only.
    panel=df.pivot(index='date',columns='strategy',values='net').dropna()
    n=len(panel)
    rng=np.random.default_rng(441)
    blocks=rng.integers(n,size=(20000,(n+2)//3,1))
    draws=((blocks+np.arange(3))%n).reshape(20000,-1)[:,:n]
    result={}
    for k,g in df.groupby('strategy'):
        delta=(panel[k]-panel.All).to_numpy()
        ci=np.quantile(delta[draws].mean(axis=1),[.005,.995])
        result[k]=dict(chosen=int(g.chosen.sum()),resolved=int(g.resolved.sum()),dates=int(g.net.count()),
            **{x:round(float(g[x].mean()*100),4) for x in ['gross','net','small','stress','adverse']},
            gap=round(float(delta.mean()*100),4),interval=list(np.round(ci*100,4)),
            early=g.loc[g.date<'2023','net'].mean()*100,late=g.loc[g.date>='2023','net'].mean()*100,
            worst=g.net.min()*100,win=100*(g.net.dropna()>0).mean(),median=g.net.median()*100)
    return dict(first=df.date.min(),last=df.exit.max(),origins=int(df.date.nunique()),paired=n,shares=len(names),results=result)
if __name__=='__main__':
    with threadpool_limits(limits=1):
        data={'index':index_audit(Path(sys.argv[2])),'shares':test(Path(sys.argv[1]))}
    Path('profit_results.json').write_text(json.dumps(data,indent=2,allow_nan=False))
    print(data)
