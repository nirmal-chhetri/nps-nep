'use strict';
const Portfolio=(()=>{
 const P=typeof Paper==='undefined'?require('./paper.js'):Paper, S=typeof Strategy==='undefined'?require('./strategy.js'):Strategy;
 const wallet=P.create({cash:100000});
 const mean=x=>x.reduce((a,b)=>a+b,0)/x.length;
 const quant=(x,f)=>x[Math.floor(f*x.length)];
 function trade(price,qty,returns,slip=.002){
  const w={...wallet,slip},buy=P.estimate(w,'buy',qty,price);
  const values=returns.map(r=>P.estimate(w,'sell',qty,price*(1+r),buy.gross/qty).net-buy.net).sort((a,b)=>a-b);
  const gain=mean(values);
  return {qty,cost:buy.net,gain,net:gain/buy.net,prob:values.filter(x=>x>0).length/values.length,low:quant(values,.1),high:quant(values,.9)}
 }
 function plan(t,v,cfg){
  const {cash,reserve,h,risk,holdings,slip}=cfg;
  if(!Number.isFinite(cash)||cash<100||cash>100000000||reserve<0||reserve>cash||!Number.isFinite(reserve)||!(risk>0&&risk<=.2))throw Error('Check cash and reserve. Reserve cannot exceed available cash.');
  const dated=t.end===v.long.asof,idx=t.index,trend=idx.at(-1)/idx.at(-21)-1;
  const regime=trend<-.03?'Falling':trend>.03?'Rising':'Sideways';
  const slots=5,base=cash-reserve,limit=base/slots,riskCap=base*risk/slots;
  const names=Object.keys(t.firms),rows=[],sectors=new Set();
  for(const s of Object.keys(holdings)){if(!Object.hasOwn(t.firms,s))throw Error('Unknown holding '+s);sectors.add(t.firms[s].sector)}
  for(const s of names){
   const firm=t.firms[s],sector=firm.sector,bars=firm.rows.slice(-21),b=bars.at(-1),price=b?.[4],pred=dated?v.long.predictions[s]?.[h]:null;
   const fund=v.fund.firms[s],quality=fund?.score,rank=v.rank.ranks[s],holding=holdings[s],r={s,sector,price,quality,rank,holding,pred,weight:0,verdict:'Wait',reason:'Insufficient comparable data.'};
   rows.push(r);
   if(!pred||!price||b[0]!==idx.length-1||pred.returns?.length<20||!pred.direction||bars.length<21)continue;
   const volumes=bars.slice(1).map(a=>a[5]).sort((a,b)=>a-b);
   const capacity=Math.min(1e7,10*Math.floor(volumes[9]/1000));
   const cap=Math.min(capacity,S.size({...wallet,slip},price,limit));
   let q=cap;
   if(holding)q=holding.qty;
   if(q<10){r.reason=capacity<10?'Thin recent trading volume.':'Ten shares exceed the position budget.';continue}
   let e=trade(price,q,pred.returns,slip);
   if(!holding&&e.low< -riskCap){
    let lo=0,hi=q/10;
    while(hi-lo>1){let m=Math.floor((hi+lo)/2);if(trade(price,m*10,pred.returns,slip).low>=-riskCap)lo=m;else hi=m}
    if(!lo){r.reason='Ten shares exceed the downside allowance.';continue}
    e=trade(price,lo*10,pred.returns,slip)
   }
   Object.assign(r,e);
   if(holding){
    const w={...wallet,slip},liquidate=p=>P.estimate(w,'sell',q,p,holding.basis).net;
    const now=liquidate(price),g=pred.returns.map(x=>liquidate(price*(1+x))-now).sort((a,b)=>a-b);
    Object.assign(r,{cost:now,gain:mean(g),net:mean(g)/now,prob:g.filter(x=>x>0).length/g.length,low:quant(g,.1),high:quant(g,.9),today:now-q*holding.basis});
    r.verdict=q>capacity?'Review':r.net<0?'Review sale':'Hold for review';
    r.reason=q>capacity?'Position exceeds the recent volume limit.':r.net<0?'Estimated proceeds are lower than selling now.':'Estimated proceeds exceed selling now. Recheck at the next filing.';
   }else if(e.net<=0){r.verdict='Avoid';r.reason='Estimated return after costs is negative or zero.'}
   else if(e.prob<.55)r.reason='Fewer than 55% of scenarios made money.';
   else if(quality==null||quality<50)r.reason='Sector score is missing or below the midpoint.';
   else if(regime==='Falling')r.reason='The index fell more than 3% over 20 sessions.';
   else if(riskCap<=0||e.low< -riskCap)r.reason='Downside exceeds the practice limit.';
   else r.pass=true
  }
  rows.sort((a,b)=>(b.net??-Infinity)-(a.net??-Infinity)||a.s.localeCompare(b.s));
  const selected=[];
  for(const r of rows.filter(r=>r.pass)){
   if(selected.length>=slots||sectors.has(r.sector)){r.reason='Position limit or sector already represented.';continue}
   r.verdict='Paper buy';r.reason='Positive estimate, profit chance at least 55% and sufficient sector score.';selected.push(r);sectors.add(r.sector)
  }
  const sum=k=>selected.reduce((x,r)=>x+r[k],0);
  return {rows,selected,regime,trend,spent:sum('cost'),cash:cash-sum('cost'),gain:sum('gain'),low:sum('low')}
 }
 return {plan,trade}
})();
if(typeof module!=='undefined')module.exports=Portfolio;
