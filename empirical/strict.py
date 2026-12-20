"""Separate post hoc Baral replication with the dashboard's opening-price check.

Place beside experiment.py and baral_loader.py. Run
    python strict.py /path/to/market.zip
Optionally compare the screen and return arithmetic against a matching desk snapshot
with --verify-desk /path/to/desk (requires Node 18+). No individual scores are saved.
The earlier protocol and results.json are not modified.
"""
import argparse
import json
import math
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch
import zipfile

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
if not (HERE/'experiment.py').exists():
    sys.path.insert(0, str(HERE.parent/'empirical2'))
import experiment
from baral_loader import baral, COMMIT, SOURCE


def strict_inputs(path):
    cal, close, amount, issues, audit = baral(path)
    base = 'nepal-market-data-'+COMMIT+'/data/'
    with zipfile.ZipFile(path) as z:
        directory = pd.read_csv(z.open(base+'reference/nepse-symbols.csv'))
        names = sorted(directory.loc[directory.instrument_type.eq('ordinary') &
                                     directory.status.eq('listed'),'symbol'])
        mismatch = np.zeros_like(issues, dtype=bool)
        for j,s in enumerate(names):
            d = pd.read_csv(z.open(base+'nepse/'+s+'.csv'), index_col='published_date',
                            usecols=['published_date','low','high','open'], parse_dates=['published_date'])
            d = d.reindex(cal)
            mismatch[:,j] = ~((d.open>0) & d.open.between(d.low,d.high)).to_numpy()
    rejected = mismatch & (issues != 1) & (issues != 2)
    issues[rejected] = 2
    count = int(rejected.sum())
    audit['valid'] -= count
    audit['invalid'] += count
    audit['opening_price_rejections'] = count
    audit['variant'] = 'Post hoc. Require a positive open within the reported low-high range as in the chart.'
    return (cal,close,amount,issues,audit), names


# The JavaScript check independently uses stored chart bars and the real dashboard engine.
DESK_CHECK = r"""
const e=require(process.argv[1]),d=require(process.argv[2]),dates=JSON.parse(process.argv[3]);
const results=[];
for(const day of dates) {
  const t=d.cal.indexOf(day),available=[],matches=[];
  if(t<0)throw Error('Decision date missing from chart snapshot');
  for(const [s,firm] of Object.entries(d.firms)){
    const rows=firm.rows.filter(r=>r[0]<=t).slice(-50);
    const r=e.calc(s,{...firm,rows},{...d,end:day});
    if(r.active && r.b.n>=50 && r.adv>=1e6)available.push(s);
    if(r.ok)matches.push([s,r.mom]);
  }
  matches.sort((a,b)=>b[1]-a[1]||(a[0]<b[0]?-1:a[0]>b[0]?1:0));
  const basket=matches.slice(0,5).map(x=>x[0]);
  function summary(names,denominator) {
    let entered=0,resolved=0,gross=0;
    for(const s of names) {
      const rows=d.firms[s].rows.filter(r=>r[0]>=t && r[0]<=t+11);
      const run=e.calc(s,{...d.firms[s],rows},{...d,end:d.cal[t+11]}).bars;
      if(run.length<2 || run[0].day!==t || run[1].day!==t+1 || run[1].broken)continue;
      entered++;
      if(run.length===12 && run.at(-1).n===12) {
        resolved++;
        gross+=(run.at(-1).c/run[1].c-1)/denominator;
      }
    }
    return {entered,resolved,gross};
  }
  results.push({available:available.sort(),pass:matches.map(x=>x[0]).sort(),basket,
                screen:summary(basket,5),eligible:summary(available,available.length)});
}
console.log(JSON.stringify({results,hash:d.hashes[0],universe:Object.keys(d.firms).sort()}));
"""


def verify(desk, sample, inputs, names):
    cal, close, amount, issues, _ = inputs
    days = [p['decision'] for p in sample['periods']]
    result = json.loads(subprocess.check_output(['node','-e',DESK_CHECK,
        str((desk/'engine.js').resolve()), str((desk/'market.json').resolve()), json.dumps(days)]))
    if result['hash'] != SOURCE['sha256'] or names != result['universe']:
        raise ValueError('Desk snapshot is not the pinned experiment source')
    rows = result['results']
    if len(rows) != len(days):
        raise ValueError('Incomplete decision output')
    for period, check in zip(sample['periods'], rows):
        day = period['decision']
        t = cal.get_loc(day)
        first = t-49
        sel,eligible,n = experiment.choose(close[first:t+1], amount[first:t+1], issues[first:t+1])
        all_pass = []
        for j in eligible:
            c = close[first:t+1,j]
            avg = math.fsum(c)/50
            if c[-1]>avg and math.fsum(c[-20:])/20>avg and c[-1]>c[-21]:
                all_pass.append(names[j])
        if ([names[j] for j in eligible] != check['available'] or
            [names[j] for j in sel] != check['basket'] or
            all_pass != check['pass'] or len(all_pass)!=n or n!=period['signals']):
            raise ValueError('Historical screen mismatch on '+day)
        for k in ['screen','eligible']:
            for metric in ['entered','resolved','gross']:
                if not math.isclose(check[k][metric],period[k][metric],abs_tol=1e-12):
                    raise ValueError(f'{day} mismatch in {k} {metric}')
    print(f'Validated {len(names)} names × {len(rows)} decisions. Eligibility, all passing names, '
          'top five, entry and resolution counts and gross period returns match the chart engine.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('market',type=Path)
    parser.add_argument('--verify-desk',type=Path)
    parser.add_argument('--output',type=Path,default=HERE/'strict.json')
    args=parser.parse_args()
    inputs,names = strict_inputs(args.market)
    # Reuse exactly the comparison code, injecting only the additional OHLC check.
    with patch.object(experiment,'baral',return_value=inputs):
        sample = experiment.sample(args.market, 'baral')
    if args.verify_desk:
        verify(args.verify_desk,sample,inputs,names)
    args.output.write_text(json.dumps(sample,allow_nan=False,indent=2)+'\n')
    print(json.dumps({k:sample[k] for k in ('audit','dates','cycles','screen','eligible')},indent=2))


if __name__=='__main__':
    main()
