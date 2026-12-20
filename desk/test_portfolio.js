const assert=require('node:assert/strict'),P=require('./portfolio.js'),v={};
for(let k of ['reference','long','fund','rank'])v[k]=require('../forecast/'+k+'.json');
const t=v.reference;
assert.equal(t.end,v.long.asof);
for(const h of [5,20,60,120,240])for(const cash of [100,100000,500000,10000000])for(const risk of [.03,.1]){
 const cfg={cash,reserve:cash*.2,risk,h,holdings:{ADBL:{qty:10,basis:350}},slip:.002};
 const r=P.plan(t,v,cfg);
 assert(r.cash>=cfg.reserve&&r.selected.length<=5);
 assert(r.rows.length===Object.keys(t.firms).length);
 assert(Math.abs(r.cash+r.spent-cash)<.01);
 assert(r.low>=-(cash-cfg.reserve)*risk-1e-7);
 const sectors=new Set([t.firms.ADBL.sector]);
 for(const a of r.selected){
  assert(!sectors.has(a.sector));sectors.add(a.sector);
  assert(a.prob>=.55&&a.net>0&&a.qty%10===0&&a.cost<=cash*.16+.01);
  assert(a.quality>=50);
  assert(P.trade(a.price,a.qty,a.pred.returns,.005).net<a.net)
 }
}
assert.throws(()=>P.plan(t,v,{cash:100,reserve:200,h:5,risk:.1,holdings:{}}));
assert(Math.abs(P.trade(300,10,[0]).gain+84.50)<.001);
for(const a of Object.values(v.rank.models))for(const d of a)assert(d.trained<=d.origin&&d.origin<d.exit);
console.log('Budget, position, sector, chronological and stress checks passed.');
