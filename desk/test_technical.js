'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const { analyze } = require('./technical.js');
const near = (x, y, eps = 1e-9) =>
  assert.ok(Number.isFinite(x) && Math.abs(x - y) < eps, String(x) + ' vs ' + String(y));
const run = (bars, index = bars.map(b => b.c)) => analyze({bars}, {index});
const path = (n, f) => Array.from({length:n}, (_, i) => f(i));
const bar = (c, day, v=1) => ({day, o:c, h:c+1, l:c-1, c, v, broken:false});
const fixture = [100,102,103,100,96,96,95,98,101,103,106,106,102,106,107,112,
  109,114,108,109,106,99,95,93,96,97,106,98,91,100,108];
const bars = fixture.map((c, i) => ({...bar(c,i,i+1), h:c+1+i%4, l:c-1-i%3}));
const {series:s,summary:last} = run(bars);
assert.equal(last, s[30]);
assert.deepEqual(analyze({bars:[]}, {}), {series:[],summary:null});

// Numeric fixture computed independently from the changes and weighted averages.
near(s[27].adx,24.7668342382154);
near(last.adx,22.410728769348204);
near(last.plusDI,38.993529031809274);
near(last.minusDI,26.040117945745667);
near(last.k,70.37037037037037);
near(last.d,39.50617283950617);
near(last.vwap20,102.38217054263566);
near(last.drawdown20,-5.263157894736848);
near(last.vol20,5.367474539507064);
near(last.gap,8);
near(last.obv,53);
near(last.volumeRatio,31/20.5);
near(last.cmf20,-0.09234772978959026);
near(last.signedVolume20,26/430);
near(last.volumeTrend,29/19);
near(last.rangeRatio,208/145);
near(last.beta20,1);
near(last.corr20,1);
near(last.rs20,0);
assert.equal(s[5].obv,s[4].obv);
for (const [key,count] of Object.entries({
  obv:1, gap:2, k:14, d:16, plusDI:15, minusDI:15, adx:28, drawdown20:20,
  vwap20:20, rs20:21, vol20:21, corr20:21, beta20:21, high20:21, low20:21, volumeRatio:21,
  cmf20:20, signedVolume20:21, volumeTrend:20, rangeRatio:21
})) {
  assert.equal(s.findIndex(z => z[key] !== null)+1,count,key+' warmup');
}
const rising = path(50,i=>bar(100+i,i));
const rise = run(rising).summary;
near(rise.adx,100);
near(rise.plusDI,50);
near(rise.minusDI,0);
near(rise.drawdown20,0);
near(rise.high20,149);
near(rise.low20,128);
near(rise.vwap20,139.5);
const equalDM = path(30,i=>({...bar(100,i),h:101+i,l:99-i}));
near(run(equalDM).summary.plusDI,0);
near(run(equalDM).summary.minusDI,0);
const tiedDecimal = path(30,i=>({...bar(200,i),h:212+i*1.6,l:196-i*1.6}));
near(run(tiedDecimal).summary.plusDI,0);
near(run(tiedDecimal).summary.minusDI,0);
near(run(tiedDecimal).summary.adx,0);
const flat = path(42,day=>({ ...bar(50,day,0), h:50, l:50 }));
const z = run(flat).summary;
for (const k of ['k','d','vwap20','volumeRatio','beta20','corr20','cmf20','signedVolume20',
                 'volumeTrend','rangeRatio']) assert.equal(z[k],null,k);
const unchanged = run(flat.map(b=>({...b,v:10}))).summary;
near(unchanged.cmf20,0);
near(unchanged.signedVolume20,0);
near(unchanged.volumeTrend,1);
for (const k of ['adx','plusDI','minusDI','obv','gap','drawdown20','vol20','rs20']) near(z[k],0);
assert.match(z.quality,/Zero volume/);
const fixedShare = run(flat, rising.map(b=>b.c)).summary;
near(fixedShare.beta20,0);
assert.equal(fixedShare.corr20,null);

// Index and share use actual session IDs, not the array's position or calendar day.
const market = [100], firm = [bar(120,7)];
for (let i = 1; i <= 20; i++) {
  const r = (i % 2 ? -.01 : .01);
  market.push(market[i-1]*(1+r));
  firm.push(bar(firm[i-1].c*(1-2*r),i+7));
}
const calendar = [...Array(7).fill(null),...market];
const fit = run(firm,calendar).summary;
near(fit.beta20,-2);
near(fit.corr20,-1);
near(fit.vol20,Math.sqrt(80/19));
near(fit.rs20,100*((.9996/.9999)**10-1));
calendar[17]=null;
const hole = run(firm,calendar).summary;
for (const k of ['beta20','corr20','rs20']) assert.equal(hole[k],null,k);
near(hole.vol20,fit.vol20);
assert.match(hole.quality,/Incomplete/);

// No changes to already published points. Confirmation must never backfill.
const before = JSON.stringify(bars);
for (let i = 0; i < bars.length; i++) {
  const altered = bars.map((b,j) => j <= i ? b : bar(700+j,j,719));
  const idx = altered.map((b,j) => j <= i ? b.c : 123);
  assert.deepEqual(run(altered,idx).series.slice(0,i+1),s.slice(0,i+1));
  assert.deepEqual(run(bars.slice(0,i+1)).summary,s[i]);
}
assert.equal(JSON.stringify(bars), before);
const swing = run([10,12,20,15,11,12,13].map((c,i)=>bar(c,i))).series;
assert.deepEqual(swing[2].pivots,[]);
assert.equal(swing[4].pivots[0].confirmed,4);
assert.equal(swing[4].pivots[0].day,2);
assert.equal(swing[4].pivots[0].kind,'high');
assert.equal(swing[6].pivots[0].kind,'low');
const highs = run([10,12,19,15,11,12,24,18,15].map((c,i)=>bar(c,i))).summary.pivots;
assert.equal(highs[0].priorDay,2);
near(highs[0].priceChangePct,25);
near(last.pivots[0].priceChangePct,100*(bars[28].l/bars[23].l-1));

// Every value, including comparisons with previous pivots, restarts on a break.
const tail = bars.map((b,i)=>({...b,day:i+50,broken:i===0}));
const benchmark = [...rising,...tail].map(b=>b.c);
assert.deepEqual(run([...rising,...tail],benchmark).series.slice(50), run(tail,benchmark).series);
const jump = tail.map(b=>({...b,day:b.day+1,broken:false}));
const restarted = run([...rising,...jump], [...benchmark.slice(0,50),0,...fixture]).series[50];
assert.equal(restarted.n,1);
assert.equal(restarted.gap,null);
assert.equal(restarted.obv,0);
assert.match(restarted.quality,/Nonconsecutive/);
const invalid = run([...rising,{...bar(33,50),l:37},bar(35,51)]).series;
assert.equal(invalid[50].n,0);
assert.equal(invalid[50].obv,null);
assert.equal(invalid[51].n,1);
assert.equal(invalid[51].adx,null);

// Load the source as a plain browser script without CommonJS.
const js = fs.readFileSync(require.resolve('./technical.js'),'utf8');
assert.equal(vm.runInNewContext(js+'\nTechnical.analyze(x,tape).summary.obv', {
  x:{bars},tape:{index:fixture}
}),last.obv);
console.log('Numeric, edge-case, reset, time-ordering and browser checks passed.');

// Optional offline evidence check. The standalone fixtures above need only Node.
// With --archive, compare every retained price, volume, and index observation
// against the original CSVs. A second implementation supplies reference values.
if (process.argv.includes('--archive')) {
  const path = require('node:path');
  const {execFileSync} = require('node:child_process');
  const archive = process.argv[process.argv.indexOf('--archive')+1] ||
    path.resolve(__dirname,'../../desk/market.zip');
  const snapshot = path.resolve(__dirname, 'market.json');
  const py = String.raw`
from decimal import Decimal as D, getcontext
import csv, io, hashlib, json, sys, zipfile
from pathlib import Path
from statistics import mean, stdev

getcontext().prec = 35
archive = Path(sys.argv[1])
tape = json.loads(Path(sys.argv[2]).read_text())
if hashlib.sha256(archive.read_bytes()).hexdigest() != tape["hashes"][0]:
    raise ValueError("Snapshot and source archive fingerprints differ")
src = zipfile.ZipFile(archive)
def records(s):
    filename = "nepal-market-data-" + tape["rev"] + "/data/nepse/" + s + ".csv"
    with io.TextIOWrapper(src.open(filename), encoding="utf-8-sig") as f:
        yield from csv.DictReader(f)

index = {r["published_date"]:D(r["close"]) for r in records("NEPSE_INDEX") if D(r["close"])>0}
assert sorted(index) == tape["cal"]
assert [index[d] for d in tape["cal"]] == list(map(lambda a:D(str(a)),tape["index"]))

def ref(segment):
    # Independent direct expressions, Decimal returns and two-pass covariance.
    o,h,l,c,v,m,b = map(list,zip(*segment))
    out = dict(obv=sum(q*((now>prev)-(now<prev)) for prev,now,q in zip(c,c[1:],v[1:])))
    out["gap"] = 100*(o[-1]/c[-2]-1) if len(c)>1 else None
    if len(c)>=16:
        ks = []
        for j in range(len(c)-3,len(c)):
            bottom,top = min(l[j-13:j+1]), max(h[j-13:j+1])
            ks.append(100*(c[j]-bottom)/(top-bottom) if top>bottom else None)
        out["k"] = ks[-1]
        out["d"] = mean(ks) if None not in ks else None
    if len(c)>=20:
        out["vwap20"] = sum(v[i]*(h[i]+l[i]+c[i]) for i in range(-20,0))/sum(v[-20:])/3
        out["drawdown20"] = 100*(c[-1]/max(c[-20:])-1)
    if len(c)>=21:
        out.update(high20=max(h[-21:-1]),low20=min(l[-21:-1]),
                   volumeRatio=v[-1]/mean(v[-21:-1]),
                   rs20=100*(c[-1]*b[-21]/(c[-21]*b[-1])-1))
        def returns(p):return [100*(p[i]-p[i-1])/p[i-1] for i in range(-20,0)]
        x,y=returns(c),returns(b)
        sx,sy=stdev(x),stdev(y)
        mx,my=mean(x),mean(y)
        cov=sum((i-mx)*(j-my) for i,j in zip(x,y))/19
        out.update(vol20=sx,beta20=cov/(sy*sy) if sy else None,
                   corr20=cov/(sx*sy) if sx and sy else None)
    if len(c)>=15:
        pos,neg,tr=[],[],[]
        for j in range(1,len(c)):
            up,down=h[j]-h[j-1],l[j-1]-l[j]
            pos.append(up if up>0 and up>down else D(0))
            neg.append(down if down>0 and down>up else D(0))
            tr.append(max(h[j]-l[j],abs(h[j]-c[j-1]),abs(l[j]-c[j-1])))
        def smooth(values):
            acc=mean(values[:14])
            yield acc
            for obs in values[14:]:
                acc+=(obs-acc)/14
                yield acc
        dx=[]
        for plus,minus,width in zip(smooth(pos),smooth(neg),smooth(tr)):
            dx.append(100*abs(plus-minus)/(plus+minus) if plus+minus else D(0))
        out.update(plusDI=100*plus/width if width else 0,
                   minusDI=100*minus/width if width else 0)
        if len(dx)>=14:out["adx"]=list(smooth(dx))[-1]
    return {k:float(v) if v is not None else None for k,v in out.items()}

samples=[]
count=0
for s,firm in tape["firms"].items():
    rows=firm["rows"]
    select={tape["cal"][row[0]] for row in rows}
    raw={}
    for r in records(s):
        d=r["published_date"]
        if d in select:
            assert d not in raw,(s,d,"unexpected duplicate")
            raw[d]=[D(r[k]) for k in ("open","high","low","close","traded_quantity","per_change")]+[index[d]]
    assert len(raw)==len(rows)
    segment=[]
    prevday=None
    for j,row in enumerate(rows):
        day=row[0]
        d=tape["cal"][day]
        obs=raw[d]
        assert obs[:6] == [D(str(v)) for v in row[1:6]+row[7:8]],(s,d,"source mismatch")
        if segment and (prevday+1!=day or abs(100*(obs[3]/segment[-1][3]-1)-obs[5])>D("0.020000001")):
            segment=[]
        segment.append(obs)
        prevday=day
        if j==len(rows)-1 or len(segment)==28:
            samples.append([s,j,len(segment),ref(segment)])
        count+=1
print(json.dumps(dict(bars=count,dates=len(index),samples=samples),allow_nan=False))
`;
  const src=JSON.parse(execFileSync('python3',['-I','-B','-c',py,archive,snapshot],
    {encoding:'utf8', maxBuffer:5e6}));
  const tape=require(snapshot), {calc}=require('./engine.js');
  let controls=0, barsRead=0, pivots=0, resets=0;
  const tested=new Map();
  for (const [name,firm] of Object.entries(tape.firms)) {
    const bars=calc(name,firm,tape).bars;
    const result=analyze({bars},tape);
    assert.equal(result.series.length,bars.length);
    for (const [i,z] of result.series.entries()) {
      assert.equal(z.day,bars[i].day);
      assert.equal(z.n,bars[i].n);
      assert.equal(z.broken,bars[i].broken);
      for (const v of Object.values(z)) if (typeof v==='number') assert.ok(Number.isFinite(v));
      if (z.broken) {
        resets++;
        assert.equal(z.obv,0);
        for (const k of ['adx','plusDI','minusDI','k','d','vwap20','rs20','vol20','drawdown20',
                         'beta20','corr20','gap','volumeRatio','high20','low20']) assert.equal(z[k],null,k);
      }
      for (const p of z.pivots) {
        assert.equal(p.confirmed,z.day);
        assert.equal(p.day,z.day-2);
        const field=p.kind==='high'?'h':'l';
        const window=bars.slice(i-4,i+1).map(r=>r[field]);
        assert.equal(p.value,field==='h'?Math.max(...window):Math.min(...window));
        assert.equal(window.filter(v=>v===p.value).length,1);
        pivots++;
      }
      barsRead++;
    }
    tested.set(name,result.series);
  }
  assert.equal(barsRead,src.bars);
  for(const [symbol,idx,n,values] of src.samples) {
    const z=tested.get(symbol)[idx];
    assert.equal(z.n,n);
    for (const [key,expected] of Object.entries(values)) {
      if(expected===null)assert.equal(z[key],null);
      else assert.ok(Number.isFinite(z[key]) && Math.abs(z[key]-expected) < 1e-8,
                     [symbol,idx,key,z[key],expected].join(' '));
      controls++;
    }
  }
  assert.ok(src.samples.length>0 && controls>0);
  console.log({firms:tested.size,indexDates:src.dates,barsRead,resets,pivots,
               pointsCompared:src.samples.length,valuesCompared:controls});
}
