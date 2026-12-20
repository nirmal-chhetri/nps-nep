'use strict';
const engine=require('./engine.js'),assert=require('node:assert/strict'),tape=require('./market.json');
const companies=Object.entries(tape.firms).map(([s,f])=>engine.calc(s,f,tape));
const q=companies.find(x=>x.s==='ADBL')||companies.find(x=>x.b);
const near=(a,b)=>assert.ok(Math.abs(a-b)<.00001,a+' versus '+b);
const ranked=companies.filter(x=>x.ok).sort((a,b)=>b.mom-a.mom);
if(tape.rev==='1a11e5ee2f43eff4508de1fdc439b75a07dd32aa'){
 assert.equal(companies.length,285);assert.equal(ranked.length,37);
 near(q.b.rsi,61.779135);near(q.b.atr,8.297715);near(q.b.s20,352.545);near(q.b.s50,336.088);
 const n=companies.find(x=>x.s==='NABIL');assert.equal(n.b.s50,null);near(n.b.rsi,53.347851);
}
for(const x of companies){
 if(x.ok)assert.ok(x.active&&x.b.n>=50&&x.mom>0&&x.adv>=1e6);
 for(const b of x.bars){if(b.n<50)assert.equal(b.s50,null);if(b.broken)assert.equal(b.n,1);if(b.rsi!==null)assert.ok(b.rsi>=0&&b.rsi<100.00001)}
}
for(const [g,rate] of [[50000,.0036],[50001,.0033],[500001,.0031],[2000001,.0027],[10000001,.0024]])near(engine.fees(g),g*(rate+.00015)+25);
near(engine.fees(1000),35.15);near(engine.proceeds(100,300,250,.1).net,30000-137.5-500);near(engine.proceeds(100,300,350,.1).levy,0);
for(const budget of [1,100,3000,15000,100000,123456,1e6,1e8]){
 for(const loss of [0,.01,.05]){
  const c={budget,reserve:budget*.2,loss,cap:.2,tax:.1,slip:.002,count:5,lot:10};
  const p=engine.plan(ranked,c);
  assert.ok(p.cash>=c.reserve-1e-6&&p.risk<=p.investable*loss+1e-6);
  assert.equal(p.positions.length,new Set(p.positions.map(x=>x.sector)).size);
  near(p.cash+p.positions.reduce((a,b)=>a+b.buy,0),budget);
  for(const r of p.positions)assert.ok(r.q%10===0&&r.buy<=p.investable*.2&&r.loss>0);
 }
}
const now=Date.parse(q.last+'T14:00:00+05:45');
for(const t of [-18000,-91,7])assert.ok(!engine.validTick(q,100,new Date(now+t*1000).toISOString(),now));
assert.ok(engine.validTick(q,100,new Date(now).toISOString(),now));
assert.ok(!engine.validTick(q,100,q.last+'T14:00:00',now));
assert.ok(!engine.validTick({...q,tick:{time:now}},100,new Date(now).toISOString(),now));
console.log('Chart, screen, fees, budget and tick tests passed.');
