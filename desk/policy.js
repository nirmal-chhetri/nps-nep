'use strict';
// A ten-share test trade from the next open, held for a fixed number of index sessions.
const Policy=(()=>{
 const P=typeof Paper==='undefined'?require('./paper.js'):Paper;
 const horizons=[3,5,10],roles=['net5','rank','matched','turn','hold','net3','net10','stress'];
 function eligible(pair,cut=.55){
  return Array.isArray(pair)&&Number.isFinite(pair[0])&&pair[0]>=cut&&pair[0]<=1&&Number.isFinite(pair[1])&&pair[1]>0
 }
 function act({position,day,last,horizon,pair,cut=.55}){
  if(!horizons.includes(horizon)||day>=last)return null;
  if(position)return !position.blocked&&!position.warning&&day+1>=position.firstDay+horizon?'sell':null;
  return day+1+horizon<=last&&eligible(pair,cut)?'buy':null
 }
 function quote(n,date,s,h){return n.predictions[date]?.[s]?.[h]||null}
 const rankings=new WeakMap();
 function ranked(n,date,s){
  if(!rankings.has(n))rankings.set(n,new Map());
  const cache=rankings.get(n);
  if(!cache.has(date)){
   const list=Object.entries(n.predictions[date]||{}).filter(([,r])=>Number.isFinite(r?.[5]?.[1])).sort(([a,x],[b,y])=>y[5][1]-x[5][1]||(a<b?-1:a>b?1:0));
   cache.set(date,new Map(list.map(([symbol],i)=>[symbol,{rank:i+1,count:list.length,limit:Math.ceil(list.length/10)}])));
  }
  return cache.get(date).get(s)
 }
 function pairFor(n,date,s,role,h){
  if(role!=='rank')return quote(n,date,s,h);
  const z=ranked(n,date,s);
  return z&&z.rank<=z.limit?[1,1]:null
 }
 function run(t,f,n,symbol,role,changes,save=false,cut=.55){
  const origin=Object.keys(f.experimental).sort()[0],start=t.cal.indexOf(origin),last=t.cal.length-1;
  const h=role.startsWith('net')?+role.slice(3):5;
  const bars=new Map(t.firms[symbol].rows.map(x=>[x[0],x]));
  let s=P.create({mode:'replay',strict:true,day:start,cash:100000,slip:role==='stress'?.005:.002});
  if(!s.strict)throw Error('Settlement engine is required');
  let attempts=0,rejected=0,held=0,old=s.cash,peak=old,drawdown=0;
  for(let d=start;d<last;d++){
   const date=t.cal[d],row=bars.get(d),p=f.experimental[date]?.[symbol],holding=s.positions[symbol];
   let side=null;
   if(role==='turn')side=!holding&&p?.[2]>=cut?'buy':holding&&p?.[0]>=cut?'sell':null;
   else if(role==='hold')side=!attempts&&p?'buy':null;
   else side=act({position:holding,day:d,last,horizon:h,pair:role==='matched'?(p?[p[2],1]:null):pairFor(n,date,symbol,role,h),cut});
   if(side&&row){
    attempts++;
    try{
     const time=P.at(date);
     s=P.submit(s,{symbol,side,qty:10,price:row[4],time,source:'Replay close'},time)
    }catch(e){
     if(!/T\+2|interrupted|available virtual cash|unreserved shares/.test(e.message))throw e;
     rejected++
    }
   }
   s=P.advance(s,t);
   const position=s.positions[symbol];
   if(position)held++;
   const equity=Math.round((s.cash+(position?position.qty*s.marks[symbol].price:0))*100)/100;
   if(changes)changes[d-start]+=equity-old;
   peak=Math.max(peak,equity);drawdown=Math.max(drawdown,1-equity/peak);old=equity
  }
  const u=P.summary(s);
  const result={symbol,orders:attempts,missed:rejected+s.orders.length-s.fills.length,fills:s.fills.length,
    closed:s.fills.filter(r=>r.side==='sell').length,wins:s.fills.filter(r=>r.side==='sell'&&r.realized>0).length,
    open:u.positions.length,warnings:u.warnings.length,pnl:u.pnl,fees:u.fees,tax:u.taxes,held,drawdown};
  if(save)result.state=s;
  return result
 }
 function interval(series){
  const n=series.length,v=[],size=Math.min(10,n);
  let seed=218937;
  for(let r=0;r<3000;r++){
   let out=0;
   for(let i=0;i<n;i+=size){
    seed=(Math.imul(seed,1664525)+1013904223)>>>0;
    const first=Math.floor(seed/4294967296*n);
    for(let k=0;k<Math.min(size,n-i);k++)out+=series[(first+k)%n]
   }
   v.push(out)
  }
  v.sort((a,b)=>a-b);return [v[74],v[2924]]
 }
 function compare(t,f,n){
  if(t.end!==f.asof||t.end!==n.asof)throw Error('Dates disagree');
  const dates=Object.keys(f.experimental).sort(),symbols=[...new Set(dates.slice(0,-1).flatMap(d=>Object.keys(f.experimental[d])))].sort();
  const out={asof:t.end,start:dates[0],dates:dates.length-1,accounts:symbols.length,models:{},bySymbol:{},series:{}};
  for(const role of roles){
   const changes=Array(dates.length-1).fill(0);
   const rows=symbols.map(k=>run(t,f,n,k,role,changes));
   const sum=k=>rows.reduce((a,x)=>a+x[k],0),avg=k=>sum(k)/rows.length;
   const series=changes.map(v=>v/rows.length);
   if(Math.abs(series.reduce((a,v)=>a+v,0)-avg('pnl'))>1e-5)throw Error('Ledger totals do not reconcile');
   out.series[role]=series;
   out.models[role]={mean:avg('pnl'),charges:avg('fees')+avg('tax'),drawdown:avg('drawdown'),exposure:avg('held')/series.length,
     active:rows.filter(x=>x.fills).length,gain:rows.filter(x=>x.pnl>0).length,loss:rows.filter(x=>x.pnl<0).length,
     closed:sum('closed'),wins:sum('wins'),open:sum('open'),warnings:sum('warnings'),missed:sum('missed'),fills:sum('fills')};
   for(const r of rows){out.bySymbol[r.symbol]??={};out.bySymbol[r.symbol][role]=r}
  }
  out.intervals={cash:interval(out.series.net5),matched:interval(out.series.net5.map((v,i)=>v-out.series.matched[i]))};
  return out
 }
 return {act,eligible,quote,ranked,pairFor,run,compare,horizons,roles}
})();
if(typeof module!=='undefined'&&module.exports){
 module.exports=Policy;
 if(require.main===module)process.stdout.write(JSON.stringify(Policy.compare(require('./market.json'),require('../forecast/out.json'),require('../forecast/net.json'))))
}
