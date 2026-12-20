'use strict';
const Engine=(()=>{
const sum=a=>a.reduce((s,x)=>s+x,0),mean=a=>sum(a)/a.length;
function calc(s,firm,tape){
 const bars=[], a=firm.rows;
 let start=0,up=0,down=0,fast=null,slow=null,sig=null,atr=null;
 const ema=(p,x,n)=>p+2*(x-p)/(n+1);
 for(let i=0;i<a.length;i++){
  const [day,o,h,l,c,v,t,m]=a[i], prior=a[i-1], prev=prior?.[4];
  const broken=i>0&&(day!==prior[0]+1||Math.abs(100*(c/prev-1)-m)>.020000001);
  if(broken){start=i;up=down=0;fast=slow=sig=atr=null}
  const n=i-start+1, change=n===1?0:c-prev;
  const values=(k,j)=>a.slice(i-k+1,i+1).map(r=>r[j]);
  const avg=(k,j=4)=>n>=k?mean(values(k,j)):null;
  const s20=avg(20),s50=avg(50),s200=avg(200);
  if(n>1){
   const tr=Math.max(h-l,Math.abs(h-prev),Math.abs(l-prev));
   if(n<=15){up+=Math.max(change,0)/14;down+=Math.max(-change,0)/14;atr=(atr||0)+tr/14}
   else{up=(up*13+Math.max(change,0))/14;down=(down*13+Math.max(-change,0))/14;atr=(atr*13+tr)/14}
  }
  const rsi=n<15?null:up+down===0?50:100*up/(up+down);
  if(n>=12)fast=n===12?avg(12):ema(fast,c,12);
  if(n>=26)slow=n===26?avg(26):ema(slow,c,26);
  const macd=n>=26?fast-slow:null;
  if(n===34)sig=mean([...bars.slice(-8).map(b=>b.macd),macd]);
  if(n>34)sig=ema(sig,macd,9);
  const std=n>=20?Math.sqrt(mean(values(20,4).map(x=>(x-s20)**2))):null;
  bars.push({day,o,h,l,c,v,t,m,n,broken,s20,s50,s200,rsi,macd,sig,atr:n>=15?atr:null,
    upper:n>=20?s20+2*std:null,lower:n>=20?s20-2*std:null})
 }
 const b=bars.at(-1);
 if(!b)return {s,...firm,bars,b,ok:false,reason:'No valid daily bar',active:false};
 const last=tape.cal[b.day], active=last===tape.end;
 const win=bars.slice(-20),old=bars.at(-21),mom=b.n>=21?100*(b.c/old.c-1):null;
 const adv=b.n>=20?mean(win.map(r=>r.t)):null;
 const perf=mom===null?null:mom-100*(tape.index[b.day]/tape.index[old.day]-1);
 const ratio=mom===null?null:b.v/mean(bars.slice(-21,-1).map(r=>r.v));
 const floor=b.n>=21?Math.min(...bars.slice(-21,-1).map(r=>r.l)):null;
 const roof=b.n>=21?Math.max(...bars.slice(-21,-1).map(r=>r.h)):null;
 const why=!active?'Older close':b.n<50?'Short or broken history':adv<1e6?'Thin turnover':b.c<=b.s50?'Below 50-day average':b.s20<=b.s50?'20-day average lags':mom<=0?'Nonpositive momentum':'';
 return {s,name:firm.name,sector:firm.sector,report:firm.report,quote:firm.quote,bars,b,last,active,mom,adv,ratio,perf,floor,roof,ok:!why,reason:why||'Trend screen'};
}
function fees(gross,sell=false){
 if(gross<=0)return 0;
 const rate=gross<=50000?.0036:gross<=500000?.0033:gross<=2e6?.0031:gross<=1e7?.0027:.0024;
 return Math.max(10,gross*rate)+gross*.00015+25
}
function proceeds(q,p,basis,tax,slip=0){
 const gross=q*p*(1-slip),fee=fees(gross,true);
 // Conservative estimate. Do not presume that expenses reduce taxable gain.
 const levy=Math.max(0,gross-basis*q)*tax;
 return {gross,fee,levy,net:gross-fee-levy};
}
function trial(x,q,tax,slip){
 const p=x.b.c,entry=p*(1+slip),buy=entry*q+fees(entry*q),exit=Math.max(0,p-2*x.b.atr),goal=p+4*x.b.atr;
 const loss=buy-proceeds(q,exit,entry,tax,slip).net,win=proceeds(q,goal,entry,tax,slip).net-buy;
 return {s:x.s,sector:x.sector,q,entry,buy,exit,goal,loss,win};
}
function plan(ranked,cfg){
 const {budget,reserve,loss,cap,tax,slip,lot,count}=cfg;
 if(![budget,reserve,loss,cap,tax,slip,lot,count].every(Number.isFinite)||budget<=0||budget>1e10||reserve<0||reserve>budget||loss<0||loss>1||cap<=0||cap>1||slip<0||slip>.10||tax<0||tax>1||!Number.isInteger(lot)||lot<1||!Number.isInteger(count)||count<1||count>5)throw Error('Check budget and risk inputs.');
 const investable=budget-reserve,positions=[],used=new Set();
 let cash=budget,risk=0;
 for(const x of ranked){
  if(positions.length>=count)break;
  if(!x.ok||used.has(x.sector)||!x.b.atr||x.b.c<=2*x.b.atr)continue;
  const maxMoney=Math.min(investable*cap,investable/count,cash-reserve,x.adv*.01);
  let lo=0,hi=Math.floor(maxMoney/(lot*x.b.c));
  const limit=Math.min(investable*loss/count,investable*loss-risk);
  while(lo<hi){
   const mid=Math.ceil((lo+hi)/2),p=trial(x,lot*mid,tax,slip);
   if(p.buy<=maxMoney&&p.loss<=limit)lo=mid;else hi=mid-1;
  }
  if(!lo)continue;
  const p=trial(x,lo*lot,tax,slip);
  if(p.loss<=0||p.win<=0||p.buy>maxMoney||p.loss>limit)continue;
  used.add(x.sector);positions.push(p);cash-=p.buy;risk+=p.loss;
 }
 return {positions,cash,risk,investable};
}
function validTick(s,q,t,now=Date.now()){
 if(!s||!s.b||!Number.isFinite(q)||q<=0||typeof t!=='string'||!/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:\d\d)$/.test(t))return false;
 const ts=Date.parse(t);
 return Number.isFinite(ts)&&ts<=now+5000&&ts>=now-90000&&ts>=Date.parse(s.last+'T00:00:00+05:45')&&ts>(s.tick?.time||0);
}
return {calc,fees,proceeds,trial,plan,validTick}
})();
if(typeof module!=='undefined')module.exports=Engine;
