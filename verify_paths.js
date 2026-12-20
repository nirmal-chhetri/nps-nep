'use strict';
// Historical evaluation of the unaltered V5 Future.run simulator.
// Last 300 completed return dates, each horizon stepped by its own length.
// Every company/date forecast is generated before looking at the later bars.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const assert=require('node:assert/strict');
const E=require('./desk/engine.js'),F=require('./desk/future.js'),P=require('./desk/paper.js');
const read=f=>fs.readFileSync(path.join(__dirname,f));
const hash=f=>crypto.createHash('sha256').update(read(f)).digest('hex');
const file='forecast/vintage.json',T=JSON.parse(read(file));
const last=T.cal.length-1,first=last-300,portfolio=P.create({cash:100000});
assert.equal(T.cal[last],T.end);
assert.equal(hash(file),'648e0a61397b36f7dc0db72d9a8411448b01652ce387f2f7a79d3b89c8d20e8b');
const stocks=Object.keys(T.firms).sort().map(s=>{
 const bars=E.calc(s,T.firms[s],T).bars;
 const index=new Map(bars.map((b,i)=>[b.day,i]));
 return {s,bars,index};
});
function average(rows){
 const result={};
 for(const k of Object.keys(rows[0]))result[k]=rows.reduce((a,v)=>a+v[k],0)/rows.length;
 return result;
}
function summarize(averages){
 const {medianSq,meanSq,unchangedSq,...rest}=averages;
 return {...rest,medianRMSE:Math.sqrt(medianSq),meanRMSE:Math.sqrt(meanSq),unchangedRMSE:Math.sqrt(unchangedSq)};
}
// Prices are sorted. Sale proceeds increase with price under sandbox fee tiers.
// Compare sale receipts with a ten-share purchase at the origin close.
function netResult(start,end,prices){
 const buy=P.estimate(portfolio,'buy',10,start);
 const gain=p=>P.estimate(portfolio,'sell',10,p,buy.gross/10).net-buy.net;
 let i=0,j=prices.length;
 while(i<j){
  const mid=(i+j)>>1;
  if(gain(prices[mid])>0)j=mid;else i=mid+1;
 }
 const actual=gain(end),prob=1-i/prices.length;
 return {realizedPositive:+(actual>0),projectedPositive:prob,
  netReturn:actual/buy.net,netBrier:(prob- +(actual>0))**2};
}
function score(price,actual,run){
 const {lo,mid,hi,mean}=run.points.at(-1);
 const sign=x=>Math.sign(x-price),isUp=+(actual>price);
 const prob=run.prices.reduce((a,v)=>a+(v>price),0)/run.paths;
 const u=actual/price-1,m=(actual-mid)/price,r=(actual-mean)/price;
 return {medianMAE:Math.abs(m),meanMAE:Math.abs(r),unchangedMAE:Math.abs(u),
  medianSq:m*m,meanSq:r*r,unchangedSq:u*u,
  medianHit:+(sign(mid)===sign(actual)),meanHit:+(sign(mean)===sign(actual)),
  unchangedHit:+(actual===price),alwaysDownHit:+(actual<price),
  medianUp:+(mid>price),actualUp:isUp,modelUp:prob,upBrier:(prob-isUp)**2,
  coinBrier:(.5-isUp)**2,inside:+(lo<=actual&&actual<=hi),
  below:+(actual<lo),above:+(actual>hi),bandWidth:(hi-lo)/price,
  ...netResult(price,actual,run.prices)};
}
function test(h){
 const total={absentOrigin:0,shortHistory:0,issued:0,missing:0,broken:0,scored:0};
 const dates=[],all=[],symbols=new Set();
 for(let t=first;t+h<=last;t+=h){
  const n={absentOrigin:0,shortHistory:0,issued:0,missing:0,broken:0,scored:0};
  const rows=[];
  for(const {s,bars,index} of stocks){
   if(!index.has(t)){n.absentOrigin++;continue}
   const i=index.get(t),price=bars[i].c;
   let run;
   try{run=F.run({bars:bars.slice(0,i+1),price,days:h,symbol:s})}
   catch(e){if(e instanceof RangeError&&e.message.includes('20 usable')){n.shortHistory++;continue}throw e}
   assert.equal(run.points.length,h+1);
   assert.equal(run.paths,2048);
   n.issued++;
   let issue='';
   for(let k=1;k<=h;k++){
    const b=bars[i+k],prev=bars[i+k-1];
    if(!b||b.day!==t+k){issue='missing';break}
    if(b.broken||!(b.v>0)||Math.abs(b.c/prev.c-1)>.20){issue='broken';break}
   }
   if(issue){n[issue]++;continue}
   n.scored++;symbols.add(s);
   rows.push(score(price,bars[i+h].c,run));
  }
  assert.equal(n.absentOrigin+n.shortHistory+n.issued,stocks.length);
  assert.equal(n.scored+n.missing+n.broken,n.issued);
  assert.ok(n.scored);
  for(const key in n)total[key]+=n[key];
  const start=T.cal[t],end=T.cal[t+h];
  dates.push({start,end,calendarDays:(Date.parse(end)-Date.parse(start))/86400000,
              ...n,averages:average(rows)});
  all.push(...rows);
 }
 const daily=dates.map(v=>v.averages);
 const avg=summarize(average(daily));
 const output={dates:dates.length,companies:symbols.size,...total,
  coverageOfIssued:total.scored/total.issued,
  medianBeatsUnchangedDates:daily.filter(x=>x.medianMAE<x.unchangedMAE).length,
  minCalendarDays:Math.min(...dates.map(v=>v.calendarDays)),
  maxCalendarDays:Math.max(...dates.map(v=>v.calendarDays)),
  meanByDate:avg,pooled:summarize(average(all)),periods:dates};
 console.log(h,JSON.stringify({...output,periods:undefined,pooled:undefined}));
 return output;
}
const result={snapshot:T.end,origin:T.cal[first],directory:stocks.length,paths:2048,
 hashes:Object.fromEntries([file,'desk/future.js','desk/engine.js','desk/paper.js','verify_paths.js'].map(f=>[f,hash(f)])),
 method:'All eligible archived daily closes. 300 completed index returns. Within each horizon, disjoint changes with shared boundary closes. Equal-date primary averages. Fractional errors divide by starting price. Intervals are terminal. Separate ten-share simultaneous-close illustration at sandbox costs.',
 horizons:{}};
for(const h of [5,20,60])result.horizons[h]=test(h);
fs.writeFileSync(path.join(__dirname,'path_results.json'),JSON.stringify(result,null,2)+'\n');
