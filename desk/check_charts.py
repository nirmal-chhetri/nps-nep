"""Independent historical QA. Uses Python's standard library and Node 18+.

python check_charts.py --desk ../lab/desk --cache ../desk --study ../empirical2/results.json
The only output is a JSON report on standard output. No network requests.
"""
import argparse
from collections import Counter
import csv
from decimal import Decimal as D, getcontext
import hashlib
import io
import json
import math
from pathlib import Path
import subprocess
import zipfile

getcontext().prec = 32
HERE = Path(__file__).resolve().parent
SAMPLE = ('ADBL', 'NABIL')
FIELDS = ('open', 'high', 'low', 'close', 'traded_quantity', 'traded_amount', 'per_change')
JS = r"""
const engine = require(process.argv[1]);
const data = require(process.argv[2]);
const out={};
for(const [s,f] of Object.entries(data.firms)){
 const {bars,...info}=engine.calc(s,f,data);
 out[s]=info;
}
const original=data.firms.ADBL;
const subset=rows=>engine.calc('ADBL',{...original,rows},data);
const clear=subset([]), prior=subset(original.rows.slice(0,-1));
const hole=subset([...original.rows.slice(0,-4),...original.rows.slice(-3)]);
const changed=structuredClone(original.rows);
changed.at(-1)[7]+=3;
const reset=subset(changed);
const missing={
 emptyBlocked:clear.ok===false&&clear.active===false,
 olderBlocked:prior.ok===false&&prior.active===false,
 gapBlocked:hole.ok===false&&hole.b.n===3&&hole.b.rsi===null&&hole.b.s20===null,
 discrepancyBlocked:reset.ok===false&&reset.b.n===1&&reset.b.atr===null&&reset.b.macd===null
};
const event='2026-12-16T14:00:00+05:45', now=Date.parse(event);
const fixture={...out.ADBL,last:'2026-12-16',tick:undefined};
const probe=(q,t,x=fixture)=>engine.validTick(x,q,t,now);
const ticks=typeof engine.validTick!=='function'?null:{
  current:probe(1,event),
  oldFiveHours:probe(1,'2026-12-16T09:00:00+05:45'),
  oldCalendarYear:probe(1,'2011-07-04T12:00:00+05:45',{...fixture,last:'2011-07-03',active:false}),
  earlierDate:probe(1,'2026-12-15T14:00:00+05:45'),
  noOffset:probe(1,'2026-12-16T14:00:00'),
  futureSevenSeconds:probe(1,'2026-12-16T14:00:07+05:45'),
  duplicate:probe(1,event,{...fixture,tick:{time:now}}),
  invalidPrice:probe(-1,event)
};
console.log(JSON.stringify({out,missing,ticks}));
"""


def check(value, reason):
    if not value:
        raise ValueError(reason)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def mean(values):
    return sum(values)/len(values)


def ema(values, period):
    out = [mean(values[:period])]
    for x in values[period:]:
        out.append((out[-1]*(period-1) + x*2)/(period+1))
    return out


def wilder(values):
    average = mean(values[:14])
    for x in values[14:]:
        average = (13*average + x)/14
    return average


def details(w, index):
    # Compute from the contiguous suffix of original CSV records using decimals.
    close = [x[4] for x in w]
    n = len(close)
    change = [a-b for a,b in zip(close[1:],close)]
    gains = wilder([max(x,0) for x in change])
    losses = wilder([max(-x,0) for x in change])
    atr = wilder([max(y[2],x[4])-min(y[3],x[4]) for x,y in zip(w,w[1:])])
    slow,fast = ema(close,26),ema(close,12)
    line = [a-b for a,b in zip(fast[14:],slow)]
    avg = mean(close[-20:])
    sd = mean([(x-avg)**2 for x in close[-20:]]).sqrt()
    mom = 100*(close[-1]/close[-21]-1)
    return dict(n=n,s20=avg,s50=mean(close[-50:]) if n>=50 else None,
        s200=mean(close[-200:]) if n>=200 else None,
        rsi=100*gains/(gains+losses) if gains+losses else D(50), atr=atr,
        macd=line[-1],sig=ema(line,9)[-1],upper=avg+2*sd,lower=avg-2*sd,
        mom=mom,adv=mean([x[6] for x in w[-20:]]),
        ratio=w[-1][5]/mean([x[5] for x in w[-21:-1]]),
        perf=mom-100*(index[w[-1][0]]/index[w[-21][0]]-1),
        floor=min(x[3] for x in w[-21:-1]),roof=max(x[2] for x in w[-21:-1]))


def end_run(bars, day):
    sequence=[r for r in bars if r[0]<=day]
    j=len(sequence)-1
    while j>0:
        x,y=sequence[j-1:j+1]
        if y[0]-x[0]!=1 or abs(100*(y[4]/x[4]-1)-y[7])>D('.02'):
            break
        j-=1
    return sequence[max(0,j):]


def screen(w, day):
    if len(w)<50 or w[-1][0]!=day or sum(r[6] for r in w[-20:])<20_000_000:
        return False,False
    c=[r[4] for r in w[-50:]]
    avg=mean(c)
    return True, bool(c[-1]>avg and mean(c[-20:])>avg and c[-1]>c[-21])


def audit(desk,cache,study):
    path = desk/'market.json'
    data = json.loads(path.read_bytes(), parse_float=D)
    files = [cache/k for k in ('market.zip','stocksnow','fundnow')]
    check(list(map(digest,files))==data['hashes'],'Input hashes changed')
    result = dict(asof=data['end'], revision=data['rev'],snapshot_sha256=digest(path),
                  engine_sha256=digest(desk/'engine.js'),source_hashes=data['hashes'])
    js=json.loads(subprocess.check_output(
        ['node','-e',JS,str((desk/'engine.js').resolve()),str(path.resolve())]))
    check(all(js['missing'].values()),'Historical gap or stale rows were not blocked')
    result.update(synthetic_history=js['missing'],tick_inputs_accepted=js['ticks'])
    q={v['symbol']:v for v in json.loads(files[1].read_bytes(),parse_float=D)}
    match=Counter()
    counts=Counter()
    stale={}
    samples={}
    series={}
    with zipfile.ZipFile(files[0]) as z:
        prefix='nepal-market-data-'+data['rev']+'/data/'
        def records(f):
            return csv.DictReader(io.TextIOWrapper(z.open(prefix+f+'.csv'),encoding='utf-8-sig'))
        index={r['published_date']:D(r['close']) for r in records('nepse/NEPSE_INDEX') if D(r['close'])>0}
        cal=sorted(index)
        values=[index[d] for d in cal]
        check(cal==data['cal'] and values==data['index'] and cal[-1]==data['end'],'Index mismatch')
        symbols=sorted(r['symbol'] for r in records('reference/nepse-symbols')
                       if r['instrument_type']=='ordinary' and r['status']=='listed')
        check(symbols==sorted(data['firms']),'Security directory mismatch')
        for s in symbols:
            f=data['firms'][s]
            reported=js['out'][s]
            raw={r['published_date']:r for r in records('nepse/'+s)}
            bars=[]
            for row in f['rows']:
                dt=cal[row[0]]
                a=raw[dt]
                original=[D(a[k]) for k in FIELDS]
                check(original[:5]==row[1:6] and original[-1]==row[-1]
                      and abs(original[5]-row[6])<=D('.005'),s+' '+dt+' bar mismatch')
                bars.append([row[0],*original])
            series[s]=bars
            day=len(cal)-1
            w=end_run(bars,day)
            active=bool(w and w[-1][0]==day)
            check(active==reported['active'],s+' wrong archive date')
            if w:check(len(w)==reported['b']['n'],s+' wrong continuous length')
            check(screen(w,day)[1]==reported['ok'],s+' screen disagreement')
            counts[reported['reason']]+=1
            if not active:
                stale[s]=cal[w[-1][0]] if w else None
                continue
            if s in q:
                qt=q[s]
                match['date']+=int(qt['last_updated'][:10]==cal[-1])
                for i,k in [(4,'ltp'),(2,'high'),(3,'low'),(5,'volume'),(6,'turnover'),(7,'percent_change')]:
                    match[k]+=int(abs(qt[k]-w[-1][i])<=D('.005'))
            if s in SAMPLE:
                v=details(w,values)
                for k,expected in v.items():
                    actual=reported['b'][k] if k in reported['b'] else reported[k]
                    check((actual is None and expected is None) or
                          (expected is not None and actual is not None and
                          math.isclose(actual,float(expected),rel_tol=1e-11,abs_tol=1e-10)),s+' '+k)
                boundary=cal[w[0][0]-1]
                samples[s]=dict(start=cal[w[0][0]], preceding=boundary,
                    preceding_record=raw.get(boundary), first_record=raw[cal[w[0][0]]],
                    latest=raw[cal[-1]],indicators={k:float(vv) if vv!=None else None for k,vv in v.items()})
    result.update(symbols=len(series), dates=len(cal), historical_bars=sum(map(len,series.values())),
                  other_source_matches=match, screen=counts, stale=stale, examples=samples)
    if study:
        checks=[]
        for p in json.loads(study.read_bytes())['samples']['baral']['periods']:
            t=cal.index(p['decision'])
            eligible,passed=map(sum,zip(*(screen(end_run(rows,t),t) for rows in series.values())))
            if (eligible,passed)!=(p['eligible']['planned'],p['signals']):
                checks.append(dict(day=p['decision'],chart_eligible=eligible,chart_passed=passed,
                                 study_eligible=p['eligible']['planned'],study_passed=p['signals']))
        result['chart_study_mismatches']=checks
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--desk',type=Path,default=HERE.parent/'lab'/'desk')
    parser.add_argument('--cache',type=Path,default=HERE.parent/'desk')
    parser.add_argument('--study',type=Path)
    args=parser.parse_args()
    print(json.dumps(audit(args.desk,args.cache,args.study),indent=2))
