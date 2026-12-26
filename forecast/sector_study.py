"""Walk-forward test for the experimental sector panel. Run as a module from the root."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from . import long, sector, train, v6model as v6

HERE, H = sector.HERE, sector.H


def panel(index, names, sectors, cube):
    data = long.prepare(index,cube)
    origins, gaps, opens, closes, liquid = data
    z = sector.market(index)
    x = sector.inputs(origins[origins.day>=60].reset_index(drop=True), index, cube, sectors, z)
    t,j = x.day.to_numpy(), x.j.to_numpy()
    entry, exit_day = t+1, t+1+H
    first, last = np.minimum(entry,len(index)-1), np.minimum(exit_day,len(index)-1)
    valid = (entry < len(index)) & (gaps[first,j] == gaps[t,j])
    x['rise'] = np.where(valid, closes[first,j] > closes[t,j], np.nan)
    scored = ((exit_day < len(index)) & (gaps[last,j] == gaps[t,j])
              & liquid[first,j] & liquid[last,j])
    buy, sell = opens[first[scored],j[scored]], opens[last[scored],j[scored]]
    x.loc[scored,'net'] = v6.returns(buy,sell)
    x.loc[scored,'stress'] = v6.returns(buy,sell,.005)
    x['symbol'] = names[j]
    x['reversal'] = -x.daily_return
    x['sector_mom'] = x.sector
    return x,z


def reference_rows(x,index,cube,sectors):
    # Preserve V6's shorter warm-up so that its old scores are exactly comparable.
    columns = ['day','net'] + v6.COLS
    sample = long.prepare(index[:60+H+1], cube[:60+H+1])
    warm = long.outcomes(sample,H)
    warm = v6.features(warm[warm.day<60],index,cube,sectors)
    t,j = warm.day.to_numpy(), warm.j.to_numpy()
    warm['net'] = np.where(warm.raw.notna(), v6.returns(cube[t+1,j,0],cube[t+H+1,j,0]),np.nan)
    return pd.concat([warm[columns], x[columns]], ignore_index=True)


def top(f, col, fraction=.1, budget=None):
    g = f.groupby('day')[col]
    n = np.ceil(g.transform('size')*fraction) if budget is None else budget
    return g.rank(ascending=False,method='first') <= n


def paired(series):
    s = series.dropna()
    return dict(dates=len(s),mean=float(s.mean()) if len(s) else None,interval=v6.interval(s))


def rise_test(x, methods, probability, match=None):
    observed = x.rise.notna()
    valid = x[observed]
    total_up = valid.groupby('day').rise.sum()
    result = dict(issued=len(x),scored=len(valid),dates=len(total_up),
                  observed=valid.groupby('day').rise.mean().mean(), models={})
    precision, brier = {}, {}
    for method in methods:
        if method == 'base':
            brier[method] = ((valid[method]-valid.rise)**2).groupby(valid.day).mean()
            result['models'][method] = dict(brier=brier[method].mean())
            continue
        choose = top(x,method,.2,budget=match)
        chosen = x[choose & observed]
        days = chosen.groupby('day').rise
        precision[method] = days.mean()
        recall = days.sum().reindex(total_up.index,fill_value=0)/total_up.replace(0,np.nan)
        row = dict(selected=int(choose.sum()),scored=len(chosen),hits=int(chosen.rise.sum()),
                   days=len(precision[method]),precision=precision[method].mean(),
                   recall=recall.mean(),pooled_precision=chosen.rise.mean(),
                   pooled_recall=chosen.rise.sum()/valid.rise.sum())
        if method in probability:
            loss = (valid[method]-valid.rise)**2
            brier[method] = loss.groupby(valid.day).mean()
            row.update(brier=brier[method].mean(),forecast=valid.groupby('day')[method].mean().mean())
        result['models'][method] = row
    result['precision_gain'] = {k:paired(precision['pred']-v) for k,v in precision.items() if k!='pred'}
    result['brier_gain'] = {k:paired(v-brier['pred']) for k,v in brier.items() if k!='pred'}
    return result


def risk_test(v):
    actual = v.actual
    error = (actual-v.forecast).abs()
    base = (actual-v.rms20).abs()
    return dict(dates=len(v),actual=actual.mean(),forecast=v.forecast.mean(),
                mae=error.mean(),base_mae=base.mean(),mae_gain=paired(base-error),
                rmse=np.sqrt((error**2).mean()), base_rmse=np.sqrt((base**2).mean()))


def cohorts(rows):
    """Equal allocations at each non-overlapping origin. Unobserved trades earn zero here."""
    holdings = rows.assign(weight=1./rows.groupby('day').j.transform('size')).pivot(
        index='day',columns='j',values='weight').fillna(0.)
    returns = rows.net.fillna(0.).groupby(rows.day).mean()
    tests = []
    for offset in range(H):
        mask = (returns.index-returns.index.min()) % H == offset
        r = returns[mask]
        if len(r)<2:
            continue
        w = holdings.loc[r.index]
        path = np.r_[1.,(1+r).cumprod()]
        tests.append(dict(offset=offset,periods=len(r),mean=r.mean(),
                          drawdown=(path/np.maximum.accumulate(path)-1).min(),
                          turnover=w.diff().abs().sum(axis=1).iloc[1:].mean()/2))
    return tests


def net_test(v, full=False):
    daily = {}
    comparisons = {}
    for name in ['estimate','v6','simple','momentum','reversal','sector_mom','all']:
        group = v if name=='all' else v[top(v,name)]
        good = group.dropna(subset=['net'])
        scores = good.groupby('day')
        daily[name] = scores.net.mean()
        comparisons[name] = dict(selected=len(group),scored=len(good),dates=len(daily[name]),
            net=daily[name].mean(),stress=scores.stress.mean().mean(),
            win=(good.net>0).groupby(good.day).mean().mean(),
            missing_cash=group.net.fillna(0.).groupby(group.day).mean().mean(),
            missing_loss=group.net.fillna(-.10).groupby(group.day).mean().mean())
        if full and name in ('estimate','v6','reversal'):
            comparisons[name]['offsets'] = cohorts(group)
    scored = v[v.net.notna()]
    errors = scored[['estimate','v6','simple']].sub(scored.net,axis=0).abs().groupby(scored.day).mean()
    return dict(issued=len(v),scored=len(scored),dates=v.day.nunique(),groups=comparisons,
                mae=errors.mean().to_dict(),mae_gain=paired(errors.v6-errors.estimate),
                net_interval=v6.interval(daily['estimate']),
                gain={k:paired(daily['estimate']-s) for k,s in daily.items() if k!='estimate'})


def recent(tape, forecasts, weights):
    # The current 100-day archive includes a later close than the training archive.
    dates,index,names,sectors,cube,*_ = train.read_bars(tape)
    f = forecasts['experimental']
    if sorted(f) != dates[-101:] or max(weights['through'].values()) >= dates[-101]:
        raise ValueError('Incompatible dated rise comparison')
    x,_ = panel(index,names,sectors,cube)
    x = x[(x.day>=len(dates)-101)&(x.day<len(dates)-1)].copy()
    for t,g in x.groupby('day'):
        if sorted(f[dates[t]]) != g.symbol.tolist():
            raise ValueError('Mismatched historical eligibility')
    p = np.array([f[dates[t]][s] for t,s in zip(x.day,x.symbol)])
    x['chart'] = p[:,2]
    x['label'] = (p.argmax(axis=1)==2).astype(float)
    x['pred'] = sector.score(x,weights).rise
    budget = x.groupby('day').label.transform('sum')
    methods = ['pred','chart','reversal']
    out = rise_test(x,methods,methods[:2])
    out['same_calls'] = rise_test(x,['pred','label'],[],budget)
    out['start'],out['end'] = dates[-100],dates[-1]
    return out


def study(snapshot, archive, tape, forecasts):
    dates,index,names,cube = long.history(snapshot,archive)
    sectors = np.array([snapshot['firms'][n].get('sector') or 'Unknown' for n in names])
    x,z = panel(index,names,sectors,cube)
    reference = reference_rows(x,index,cube,sectors)
    years = np.array([int(d[:4]) for d in dates])
    frames, risks, folds = [],[],{}
    for year in sorted(set(years[years>=2023])):
        year_days = np.flatnonzero(years==year)
        cut,stop = year_days[0],year_days[-1]+1
        weights = sector.fit(x,z,dates,cut)
        old = v6.training(reference,cut,dates)
        if max(*weights['through'].values(),old['trained_through']) >= dates[cut]:
            raise ValueError('Outcome crossed cutoff')
        sample = x[(x.day>=cut)&(x.day<stop)]
        pred = sector.score(sample,weights)
        frame = sample[['day','j','state','industry','rise','net','stress','reversal',
                        'momentum','sector_mom']].copy()
        frame['pred'],frame['estimate'],frame['simple'] = pred.rise,pred.net,pred.simple
        frame['base'] = weights['base']
        frame['v6'] = v6.apply(sample,old)[1]
        frame['year'] = int(year)
        frames.append(frame)
        risk = z.iloc[cut:stop].copy()
        risk['actual'] = z.rms20.shift(-H).loc[risk.index]
        risk['forecast'] = sector.risk_forecast(risk,weights)
        risk['year'] = int(year)
        risks.append(risk)
        folds[str(year)] = dict(start=dates[cut],end=dates[stop-1],through=weights['through'],
                                training=weights['training'])
        print('Completed',year,flush=True)
    history = pd.concat(frames)
    risk = pd.concat(risks).dropna()
    recent_result = recent(tape,forecasts,weights)

    def report(f, r, full=False):
        return dict(risk=risk_test(r),
                    rise=rise_test(f[f.day+1<len(dates)],['pred','reversal','base'],['pred','base']),
                    net=net_test(f[f.day+H+1<len(dates)],full))

    summary = report(history,risk,True)
    summary.update(start=dates[int(history.day.min())],end=dates[-1],recent=recent_result,folds=folds)
    for key in ('year','state'):
        summary[key] = {str(k):report(g,risk[risk[key]==k]) for k,g in history.groupby(key)}
    summary['sectors'] = {}
    valid = history.dropna(subset=['rise'])
    for k,g in valid.groupby('industry'):
        summary['sectors'][k] = dict(scored=len(g),forecast=g.pred.mean(),observed=g.rise.mean(),
                                      brier=((g.pred-g.rise)**2).mean())
    return dict(report=summary,weights=sector.fit(x,z,dates,len(dates)),
                revision=snapshot['rev'],archive_sha256=snapshot['hashes'][0])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--archive',type=Path)
    parser.add_argument('--output',type=Path,default=HERE/'sector.json')
    args = parser.parse_args()
    market = (HERE.parent/'desk'/'market.json').read_bytes()
    raw = (HERE/'out.json').read_bytes()
    forecasts = json.loads(raw)
    if sha256(market).hexdigest() != forecasts['report']['input_sha256']:
        raise ValueError('Chart probability snapshot mismatch')
    with threadpool_limits(limits=1):
        output = study(json.loads((HERE/'vintage.json').read_bytes()),args.archive,
                       json.loads(market),forecasts)
    output.update(chart_sha256=sha256(raw).hexdigest(),market_sha256=sha256(market).hexdigest())
    args.output.write_text(json.dumps(output,allow_nan=False,indent=2,default=lambda n:n.item())+'\n',
                           encoding='utf8')


if __name__=='__main__':
    main()
