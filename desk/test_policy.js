'use strict';
const assert=require('node:assert/strict');
const policy=require('./policy.js'),P=require('./paper.js');
const t=require('./market.json'),n=require('../forecast/net.json'),f=require('../forecast/out.json');
const q={day:3,last:9,horizon:5,pair:[.55,.004]};
assert.equal(policy.act(q),'buy');
assert.equal(policy.act({...q,day:4}),null);
assert.equal(policy.act({...q,pair:[.7,-.001]}),null);
assert.equal(policy.act({...q,pair:[.54,.25]}),null);
assert.equal(policy.act({...q,position:{firstDay:2}}),null);
assert.equal(policy.act({...q,day:6,position:{firstDay:2},pair:null}),'sell');
assert.equal(policy.act({...q,day:6,position:{firstDay:2,blocked:true}}),null);
assert.equal(policy.act({...q,pair:null}),null);
const r=policy.compare(t,f,n);
assert.equal(r.accounts,f.report.symbols);
for(const m of Object.values(r.models)){
 assert.equal(m.fills,m.closed*2+m.open);
 assert(m.gain+m.loss<=m.active&&m.active<=r.accounts);
 assert(m.exposure<=1&&m.exposure>=0)
}
for(const d of Object.keys(n.predictions)){
 const names=Object.keys(n.predictions[d]).sort((a,b)=>n.predictions[d][b][5][1]-n.predictions[d][a][5][1]||(a<b?-1:a>b?1:0));
 for(const [i,symbol] of names.entries())assert.equal(policy.ranked(n,d,symbol).rank,i+1);
}
const check=policy.run(t,f,n,Object.keys(r.bySymbol)[0],'net5',null,true);
assert.equal(P.summary(check.state).pnl,check.pnl);
for(const key of ['rank','net5','matched','turn']){
 const symbol=Object.keys(r.bySymbol).sort((a,b)=>r.bySymbol[b][key].fills-r.bySymbol[a][key].fills)[0];
 const sim=policy.run(t,f,n,symbol,key,null,true).state;
 assert.equal(P.summary(sim).pnl,r.bySymbol[symbol][key].pnl);
 let bought=-1;
 for(const f of sim.fills){
  const order=sim.orders[f.id-1],d=t.cal.indexOf(new Date(f.time).toISOString().slice(0,10));
  assert.equal(f.time,P.at(t.cal[d])-14400000);
  assert.equal(order.time,P.at(t.cal[d-1]));
  assert.equal(f.raw,t.firms[symbol].rows.find(row=>row[0]===d)[1]);
  if(f.side==='buy')bought=d;
  else assert(d-bought>=(key==='turn'?2:5))
 }
}
console.log(r.models.rank);
console.log('Passed timing, rank, threshold, holdings and aggregate checks across',r.accounts,'companies.');
