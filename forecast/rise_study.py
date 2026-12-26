"""Exploratory chart recalibration, fitted only to earlier out-of-fold probabilities."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import expit
from threadpoolctl import threadpool_limits

from . import long, sector, sector_study, train

HERE = sector.HERE


def window(tape, saved=None):
    dates,idx,names,sectors,cube,*_ = train.read_bars(tape)
    x,_ = sector_study.panel(idx,names,sectors,cube)
    x = x[x.day.between(259,358)].reset_index(drop=True)
    if saved is None:
        _,rows = train.panel(tape)
        blocks = []
        for i in range(259,359,train.FOLD):
            test, probs, meta = train.fit_block(rows,dates,i,i+train.FOLD)
            if meta['trained_through']>dates[i]:
                raise ValueError('Training past forecast')
            blocks.append(test[['day','symbol']].assign(**dict(zip(train.LABELS,probs['experimental'].T))))
        compare = pd.concat(blocks,ignore_index=True)
        if not compare[['day','symbol']].equals(x[['day','symbol']]):
            raise ValueError('Historical forecast alignment')
        p = compare[list(train.LABELS)].to_numpy().round(6)
    else:
        for i,g in x.groupby('day'):
            if sorted(saved[dates[i]]) != g.symbol.tolist():
                raise ValueError('Saved forecast alignment')
        p = [saved[dates[t]][s] for t,s in zip(x.day,x.symbol)]
    a = sector.with_chart(x,p)
    a['day'] = np.array(dates)[x.day]
    a['target'] = np.array(dates)[x.day+1]
    return a[sector.CALIBRATE+['day','target','symbol','chart','label','rise']]


def fit(past, cutoff):
    a = past[(past.target < cutoff)&past.rise.notna()]
    w = sector.fit_linear(a,sector.CALIBRATE,a.rise,'rise')
    w.update(through=a.target.max(), scored=len(a),dates=a.day.nunique())
    return w


def evaluate(x):
    budget = x.groupby('day').label.transform('sum')
    return dict(top=sector_study.rise_test(x,['pred','chart'],['pred','chart']),
                equal=sector_study.rise_test(x,['pred','chart','label'],[],budget))


def build(archive):
    snap = json.loads((HERE/'vintage.json').read_bytes())
    dates,idx,names,cube = long.history(snap,archive)
    history, tests, annual = [],[],{}
    for year in range(2019,2027):
        if year < 2026:
            end = int(np.searchsorted(dates,str(year+1)))
            firms = {}
            for j,s in enumerate(names):
                bars = cube[end-360:end,j]
                valid = np.flatnonzero(np.isfinite(bars).all(axis=1))
                firms[s] = dict(sector=snap['firms'][s].get('sector'), rows=[[int(k),*bars[k]] for k in valid])
            raw = dict(end=dates[end-1],cal=dates[end-360:end],index=idx[end-360:end],firms=firms)
            part = window(raw)
        else:
            tape = (HERE.parent/'desk'/'market.json').read_bytes()
            forecasts = (HERE/'out.json').read_bytes()
            saved = json.loads(forecasts)
            if saved['report']['input_sha256'] != sha256(tape).hexdigest():
                raise ValueError('Snapshot mismatch')
            part = window(json.loads(tape),saved['experimental'])
        if year>=2022:
            w = fit(pd.concat(history,ignore_index=True),part.day.min())
            scored = part.assign(pred=expit(sector.linear(part,w)))
            annual[str(year)] = dict(through=w['through'],start=part.day.min(),
                                     end=part.target.max(),**evaluate(scored))
            if year<2026:
                tests.append(scored)
        history.append(part)
        print('Compared',year,flush=True)
    return dict(weights=w,annual=annual,earlier=evaluate(pd.concat(tests,ignore_index=True)),
                chart_sha256=sha256(forecasts).hexdigest(),archive_sha256=snap['hashes'][0])


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--archive',type=Path)
    args = parser.parse_args()
    with threadpool_limits(limits=1):
        result = build(args.archive)
    (HERE/'rise.json').write_text(json.dumps(result,indent=2,allow_nan=False,default=lambda n:n.item())+'\n',
                                  encoding='utf8')
