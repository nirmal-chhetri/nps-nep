'use strict';
// Conditional price scenarios from unbroken, non-wrapping historical blocks.
const Future=(()=>{
 const BLOCK=5, PATHS=2048, MIN=20;
 const positive=x=>Number.isFinite(x)&&x>0;
 function valid(b){
  if(!b||!Number.isSafeInteger(b.day)||!positive(b.c))return false;
  if(b.v!==undefined&&!positive(b.v))return false;
  if(b.t!==undefined&&!positive(b.t))return false;
  if(b.h!==undefined||b.l!==undefined||b.o!==undefined){
   if(![b.h,b.l,b.o].every(positive)||b.h<Math.max(b.c,b.o)||b.l>Math.min(b.c,b.o))return false;
  }
  return true;
 }
 function linked(a,b){
  if(!valid(a)||!valid(b)||b.broken||b.day!==a.day+1)return false;
  const pct=100*(b.c/a.c-1);
  if(!Number.isFinite(pct)||Math.abs(pct)>20.000001)return false;
  return b.m===undefined||(Number.isFinite(b.m)&&Math.abs(pct-b.m)<=.020000001);
 }
 function rng(symbol,blocks){
  let seed=2166136261;
  const text=String(symbol||'').trim().toUpperCase()+'|'+JSON.stringify(blocks);
  for(let i=0;i<text.length;i++)seed=Math.imul(seed^text.charCodeAt(i),16777619);
  let x=seed||0x926ac801;
  return ()=>{x^=x<<13;x^=x>>>17;x^=x<<5;return (x>>>0)/4294967296};
 }
 function quantile(a,q){
  const pos=q*(a.length-1),lo=Math.floor(pos);
  return a[lo]+(pos-lo)*(a[lo+1]-a[lo]);
 }
 function run({bars,price,days,symbol}={}){
  if(!Array.isArray(bars)||!positive(price)||!Number.isInteger(days)||days<1||days>250)
   throw new RangeError('Use a positive starting price and 1–250 whole sessions.');
  const blocks=[];
  let streak=0,n=0;
  for(let i=1;i<bars.length;i++){
   streak=linked(bars[i-1],bars[i])?streak+1:0;
   if(streak<BLOCK)continue;
   n+=streak===BLOCK?BLOCK:1;
   const first=i-BLOCK,base=bars[first].c;
   blocks.push(Array.from({length:BLOCK},(_,j)=>bars[first+1+j].c/base));
  }
  if(n<MIN)throw new RangeError('Need at least 20 usable returns in unbroken five-session blocks.');
  const random=rng(symbol,blocks);
  // Dividing cumulative factors by their expectation at each offset removes
  // drift for partial blocks as well as for complete blocks.
  for(let j=0;j<BLOCK;j++){
   const avg=blocks.reduce((sum,b)=>sum+b[j],0)/blocks.length;
   for(const b of blocks)b[j]/=avg;
  }
  const points=[{lo:price,mid:price,hi:price,mean:price}];
  const state=new Float64Array(PATHS).fill(price),v=new Float64Array(PATHS);
  const draw=new Uint32Array(PATHS);
  for(let d=0;d<days;d++){
   const j=d%BLOCK;
   let mean=0;
   for(let i=0;i<PATHS;i++){
    if(!j)draw[i]=Math.floor(random()*blocks.length);
    v[i]=state[i]*blocks[draw[i]][j];
    if(!positive(v[i]))throw new RangeError('Starting price is outside the supported range.');
    mean+=(v[i]-mean)/(i+1);
   }
   if(j===BLOCK-1)state.set(v);
   v.sort();
   points.push({lo:quantile(v,.1),mid:quantile(v,.5),hi:quantile(v,.9),mean});
  }
  return {points,prices:Array.from(v),n,paths:PATHS};
 }
 return {run};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=Future;
