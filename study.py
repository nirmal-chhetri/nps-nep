"""Reproduce the historical NEPSE probability pilot. All outputs are retrospective."""
import argparse, csv, hashlib, io, json, zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parent
MANIFEST = json.loads((ROOT/'sources.json').read_text())
EQUITY_EXCLUDES = {'Corporate Debenture', 'Mutual Fund', 'Preferred Stock'}
CONTROL = [a + '_' + b for a in ['market', 'sector'] for b in ['ret','disp','rise','flat','size']]
FULL = CONTROL + ['ret','abs','flat','avg20','sigma20','unch20','n20','lvol','lcount']
MODELS = ['frequency','shared','company']
def archive(base, key):
    spec = MANIFEST[key]
    p = Path(base) / spec['file']
    if hashlib.sha256(p.read_bytes()).hexdigest() != spec['sha256']:
        raise ValueError('Unexpected data version for ' + key + '. Check sources.json.')
    return zipfile.ZipFile(p)

def regmi(base):
    rows = []
    with archive(base,'dinkarregmi') as z:
        codes = pd.read_csv(z.open('companies_with_details.csv')).rename(
            columns={'Stock Name':'name','Stock Symbol':'symbol','Sector':'sector'})
        for k in sorted(z.namelist()):
            if not k.startswith('By_Date/') or not k.endswith('.csv'):
                continue
            reader = csv.reader(io.TextIOWrapper(z.open(k),encoding='utf-8-sig'))
            header = next(reader)
            if header[5] != 'Closing Price' or header[8] != 'Previous Closing':
                raise ValueError('Unexpected columns')
            day = Path(k).stem
            rows.extend([[day,*r[1:]] for r in reader if r])
    d = pd.DataFrame(rows,columns=['date','name','trades','high','low','close','volume','amount','ref','diff'])
    for k in d.columns[2:]:
        d[k] = pd.to_numeric(d[k], errors='raise')
    d.date = pd.to_datetime(d.date)
    return d.merge(codes[['name','symbol','sector']], how='left', on='name', validate='m:1')

def panel(d,start='2016-01-01',end='2022-06-30'):
    d = d.loc[d.date.between(start,end)].copy()
    cal = pd.DatetimeIndex(sorted(d.date.unique()))
    audit = {'raw':len(d),'dates':len(cal),'unmapped':int(d.symbol.isna().sum())}
    d = d[d.symbol.notna() & ~d.sector.isin(EQUITY_EXCLUDES)].copy()
    audit['mapped'] = len(d)
    audit['excluded_type'] = audit['raw'] - audit['unmapped'] - len(d)
    d = d.drop_duplicates()
    audit['exact_duplicates'] = audit['mapped'] - len(d)
    conflicts = d.duplicated(['date','symbol'],keep=False)
    audit['conflicts'] = int(conflicts.sum())
    d = d.loc[~conflicts].copy()
    d['valid'] = ((d.close > 0) & (d.ref > 0) & (d.volume > 0) & (d.trades > 0)
                  & d.close.between(d.low,d.high) & ((d.close-d.ref-d['diff']).abs() <= .005)
                  & ((d.close/d.ref - 1).abs() <= .10100000001))
    audit['bad_rows'] = int((~d.valid).sum())
    audit['valid_rows'] = int(d.valid.sum())
    audit['symbols'] = int(d.symbol.nunique())
    # Reindex to the complete archive clock to avoid jumping to the next observed trade.
    keys = pd.MultiIndex.from_product([cal, sorted(d.symbol.unique())],names=['date','symbol'])
    g = d.set_index(['date','symbol']).reindex(keys)
    def grid(col):
        return g[col].unstack('symbol')
    close, ref = grid('close'), grid('ref')
    valid = grid('valid').eq(True)
    linked = valid & valid.shift(1,fill_value=False) & ref.eq(close.shift(1))
    r = (close/ref-1).where(linked)
    def flat(a):
        return a.to_numpy().ravel()
    # No information from future dates is allowed in this block.
    g['ret'] = flat(r)
    g['abs'] = g.ret.abs()
    g['flat'] = g.ret.eq(0).where(g.ret.notna(), np.nan).astype(float)
    g['rise'] = g.ret.gt(0).where(g.ret.notna(), np.nan).astype(float)
    window = r.rolling(20,min_periods=12)
    g['avg20'] = flat(window.mean())
    g['sigma20'] = flat(window.std(ddof=0))
    g['unch20'] = flat(r.eq(0).where(r.notna()).astype(float).rolling(20,min_periods=12).mean())
    g['n20'] = flat(window.count())
    g['lvol'] = np.log1p(g.volume)
    g['lcount'] = np.log1p(g.trades)
    for prefix,cols in [('market',['date']),('sector',['date','sector'])]:
        group = g.groupby(cols,sort=False)
        g[prefix+'_ret'] = group.ret.transform('mean')
        g[prefix+'_disp'] = group.ret.transform('std',ddof=0)
        g[prefix+'_rise'] = group.rise.transform('mean')
        g[prefix+'_flat'] = group.flat.transform('mean')
        g[prefix+'_size'] = np.log1p(group.ret.transform('count'))
    g['target_date'] = flat(pd.DataFrame({s:cal for s in close.columns}).shift(-1))
    eligible = g[FULL].notna().all(axis=1) & g.target_date.notna()
    # Outcomes are joined only after the date-t cohort has been determined.
    g['status'] = np.select([
        flat(close.shift(-1).isna()), ~flat(valid.shift(-1,fill_value=False)),
        ~flat(ref.shift(-1).eq(close))],
        ['absent','invalid','reference'],default='scored')
    g['y'] = flat(np.sign(r.shift(-1))+1)
    z = g.loc[eligible].reset_index()
    if not z.y.notna().equals(z.status.eq('scored')):
        raise ValueError('Status and label inconsistent')
    audit['eligible'] = len(z)
    return z,audit

def fit_period(rows,start,end):
    te = rows[rows.target_date.between(start,end)].copy()
    if te.empty: raise ValueError('No target observations')
    tr = rows[(rows.target_date<=te.date.min()) & rows.y.notna()]
    assert tr.target_date.max() <= te.date.min() < te.target_date.min()
    y = tr.y.astype(int).to_numpy()
    weights = 1 / tr.groupby('target_date').symbol.transform('size').to_numpy()
    weights /= weights.mean()
    count = np.bincount(y,weights=weights,minlength=3) + 1
    for k in range(3): te['frequency'+str(k)] = count[k]/count.sum()
    for key,cols in zip(MODELS[1:],[CONTROL,FULL]):
        pipe = make_pipeline(StandardScaler(), LogisticRegression(C=1.,max_iter=500,tol=1e-8))
        pipe.fit(tr[cols],y,logisticregression__sample_weight=weights)
        assert list(pipe.classes_)==[0,1,2]
        prob = pipe.predict_proba(te[cols])
        assert np.allclose(prob.sum(axis=1),1) and prob.min()>0
        te[[key+str(i) for i in range(3)]] = prob
    log = dict(origin=str(te.date.min().date()),matured=str(tr.target_date.max().date()),
               first=str(te.target_date.min().date()),last=str(te.target_date.max().date()),
               training=len(tr),issued=len(te),scored=int(te.y.notna().sum()))
    return te,log

def losses(y,prob):
    tri = ((prob-np.eye(3)[y])**2).sum(axis=1)
    move = (prob[:,2]/(prob[:,2]+prob[:,0])-(y==2))**2
    move[y==1] = np.nan
    return tri,move

def boot(diff, length):
    # One observation is a whole date. Adjacent blocks preserve short serial dependence.
    x = np.asarray(diff)
    n = len(x)
    rng = np.random.default_rng(214506000 + length)
    b = rng.integers(n,size=(4000,(n+length-1)//length))
    idx = ((b[:,:,None]+np.arange(length))%n).reshape(4000,-1)[:,:n]
    lo,hi = np.quantile(np.nanmean(x[idx],axis=1),[.025,.975])
    return [float(lo),float(hi)]

def day_scores(t):
    res = {}
    y = t.y.to_numpy(dtype=int)
    for m in MODELS:
        p = t[[m+str(i) for i in range(3)]].to_numpy()
        res[m+'_tri'],res[m+'_move'] = losses(y,p)
        res[m+'_acc'] = (p.argmax(axis=1)==y).astype(float)
    return pd.DataFrame(res,index=t.target_date).groupby(level=0).mean()

def within_date_auc(t):
    # The rank-sum form of AUC gives half credit to tied scores.
    z = t[t.y.isin([0,2])].copy()
    by = z.target_date
    up = z.y.eq(2)
    pos = up.groupby(by).sum()
    neg = (~up).groupby(by).sum()
    both = (pos > 0) & (neg > 0)
    if not both.any():
        raise ValueError('No target date has both rises and falls')
    auc = {}
    for m in MODELS:
        score = z[m+'2'] / (z[m+'2'] + z[m+'0'])
        rank = score.groupby(by).rank(method='average')
        u = rank.where(up, 0).groupby(by).sum() - pos*(pos+1)/2
        auc[m] = u[both] / (pos[both]*neg[both])
    series = pd.DataFrame(auc)
    intervals = {}
    for k in MODELS[:2]:
        d = series.company - series[k]
        intervals[k] = {'delta':float(d.mean()),'interval':boot(d,10)}
    return dict(dates=len(series),means=series.mean().to_dict(),comparisons=intervals)

def replay(rows, coverage):
    # Keep the outcomes of even unscored cases distinct. Do not ship original quotes.
    ids = {r['symbol']:i for i,r in enumerate(coverage)}
    missing = {'absent':3,'invalid':4,'reference':5}
    result = []
    for target,day in rows.sort_values(['target_date','symbol']).groupby('target_date'):
        assert day.date.nunique()==1 and day.date.iloc[0]<target
        cases = []
        for r in day.itertuples():
            p = [r.company0,r.company1,r.company2]
            # Distribute residual points to the largest fractional remainders.
            raw = [10000*v for v in p]
            bp = [int(v) for v in raw]
            for k in sorted(range(3),key=lambda j:bp[j]-raw[j])[:10000-sum(bp)]:
                bp[k] += 1
            assert sum(bp)==10000
            observed = int(r.y) if r.status=='scored' else missing[r.status]
            bucket = (int(round(r.close*1000))+49999)//50000
            cases.append([ids[r.symbol], bp[0], bp[2], int(np.argmax(p)), observed,
                          bucket, int(round(r.sigma20*10000))])
        result.append([str(day.date.iloc[0].date()),str(target.date()),cases])
    return result

def summarize(rows, uncertainty=False):
    t = rows[rows.y.notna()]
    daily = day_scores(t)
    out = dict(issued=len(rows),n=len(t),dates=len(daily),symbols=int(t.symbol.nunique()),
        start=str(t.target_date.min().date()), end=str(t.target_date.max().date()),
        classes=np.bincount(t.y.astype(int),minlength=3).tolist(),
        status=rows.status.value_counts().to_dict(), scores=daily.mean().to_dict())
    if uncertainty:
        out['ranking'] = within_date_auc(t)
        out['intervals'] = {}
        for m in MODELS[:2]:
            for metric in ['tri','move']:
                diff = daily[m+'_'+metric] - daily['company_'+metric]
                out['intervals'][m+'_'+metric] = dict(delta=float(diff.mean()),
                    blocks={str(h):boot(diff,h) for h in [5,10,20]})
        out['calibration'] = {}
        for i in [0,1,2]:
            p = t['company'+str(i)]
            r = pd.DataFrame({'p':p,'actual':t.y.eq(i).astype(float),'b':(10*p).astype(int).clip(upper=9)})
            out['calibration'][str(i)]=r.groupby('b').agg(n=('p','size'),mean=('p','mean'),actual=('actual','mean')).reset_index().to_dict('records')
    return out

def later_check(data, training):
    with archive(data,'dinkarregmi') as z:
        codes = pd.read_csv(z.open('companies_with_details.csv')).rename(
            columns={'Stock Name':'name','Stock Symbol':'symbol','Sector':'sector'})
    with archive(data,'bibeksapkota22') as z:
        d = pd.read_csv(z.open('NEPSE Data.csv')).rename(columns={'trade_date':'date',
            'high_price':'high','low_price':'low','close_price':'close','prev_close':'ref',
            'transactions':'trades','turnover':'amount'})
    d = d.loc[d.close.notna(),['date','symbol','high','low','close','ref','trades','volume','amount','diff']].copy()
    d.date = pd.to_datetime(d.date)
    d = d.merge(codes[['name','symbol','sector']],how='left',on='symbol',validate='m:1')
    # Unmatched later symbols have no sector or historical name.
    d.loc[d.sector.isna(),'symbol'] = np.nan
    extra,report = panel(d,'2025-08-11','2026-04-17')
    extra = extra[extra.target_date >= '2025-09-23']
    assert extra.date.min() > training.target_date.max()
    merged = pd.concat([training,extra],ignore_index=True)
    with threadpool_limits(limits=1):
        te,meta = fit_period(merged,'2025-09-23','2026-04-17')
    assert meta['matured'] <= '2022-06-30'
    return dict(**summarize(te,True),audit=report,fit=meta)

def run(data):
    panel_rows, audit = panel(regmi(data))
    periods = pd.period_range('2019Q1','2022Q2',freq='Q')
    folds,log = [],[]
    with threadpool_limits(limits=1):
        for q in periods:
            te,meta = fit_period(panel_rows,q.start_time,q.end_time)
            folds.append(te)
            log.append(dict(quarter=str(q),**meta))
    allrows = pd.concat(folds,ignore_index=True)
    final = allrows[allrows.target_date.dt.year>=2021]
    dev = allrows[allrows.target_date.dt.year<2021]
    result = dict(audit=audit,folds=log,development=summarize(dev,True),test=summarize(final,True))
    result['quarterly'] = {str(q):summarize(t) for q,t in allrows.groupby(allrows.target_date.dt.to_period('Q'))}
    result['sectors'] = {str(k):summarize(t) for k,t in final.groupby('sector') if t.y.notna().any()}
    # The historical replay maps a stable numeric key into this archived directory.
    result['coverage'] = [dict(symbol=s,name=t.name.iloc[-1],sector=t.sector.iloc[-1],issued=len(t),
        scored=int(t.y.notna().sum()),start=str(t.target_date.min().date()),end=str(t.target_date.max().date()))
        for s,t in final.groupby('symbol')]
    result['external'] = later_check(data,panel_rows)
    result['replay'] = replay(final,result['coverage'])
    return result

if __name__=='__main__':
    arg = argparse.ArgumentParser()
    arg.add_argument('data',type=Path)
    args = arg.parse_args()
    ans = run(args.data)
    (ROOT/'public'/'replay.json').write_text(json.dumps(ans.pop('replay'),separators=(',',':'),allow_nan=False))
    (ROOT/'public'/'study.json').write_text(json.dumps(ans,indent=2,allow_nan=False))
    print(json.dumps({k:v for k,v in ans['test'].items() if k!='calibration'},indent=2))
