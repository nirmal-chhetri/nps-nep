'use strict';
const assert=require('node:assert/strict');
const P=require('./paper.js'),Strategy=require('./strategy.js');
assert.equal(Strategy.decide(null,false,.55),null);
assert.equal(Strategy.decide([.40,.05,.55],false,.55),'buy');
assert.equal(Strategy.decide([.40,.05,.55],true,.55),null);
assert.equal(Strategy.decide([.55,.05,.40],true,.55),'sell');
assert.equal(Strategy.decide([.55,.05,.40],false,.55),null);
assert.equal(Strategy.decide([.51,.01,.48],true,.55),null);
const state=P.create({cash:100000});
for(const price of [3.75,84,307.1,901,2300,19955.67]){
 for(const cap of [100,2000,15000,50195,50205,501740,520000,2006500,10026400]){
  const n=Strategy.size(state,price,cap);
  if(n)assert(P.estimate(state,'buy',n,price).net<=cap);
  for(let extra=n+10;extra<=cap/price+1;extra+=10)assert(P.estimate(state,'buy',extra,price).net>cap);
 }
}
const tape=require('./market.json'),forecast=require('../forecast/out.json');
const total=Strategy.compare(tape,forecast);
assert(total.strategy.tested>200);
assert.equal(total.strategy.tested,total.hold.tested);
assert.equal(total.strategy.up+total.strategy.down+total.strategy.flat,total.strategy.tested);
const start=tape.cal.indexOf(Object.keys(forecast.experimental).sort()[0]);
// Compare the accelerated batch calculation against a complete, day-by-day replay.
for(const {strategy:r} of total.rows){
 let s=P.create({cash:100000,mode:'replay',day:start});
 const sym=r.symbol,bars=new Map(tape.firms[sym].rows.map(a=>[a[0],a[4]]));
 for(let i=start;i<tape.cal.length-1;i++){
  const d=tape.cal[i],p=forecast.experimental[d]?.[sym],holding=s.positions[sym],time=P.at(d);
  if((holding&&p?.[0]>=.55)||(!holding&&p?.[2]>=.55)){
   try{s=P.submit(s,{symbol:sym,time,qty:10,price:bars.get(i),side:holding?'sell':'buy'},time)}
   catch(e){assert.match(e.message,/interrupted|available virtual cash/)}
  }
  s=P.advance(s,tape);
 }
 const result=P.summary(s);
 assert.deepEqual([r.pnl,r.fills,r.fees,r.tax,r.warning],[result.pnl,s.fills.length,result.fees,result.taxes,result.warnings.length],sym);
}
console.log('Budget checks and full practice ledger reconciliation passed',total.strategy);
