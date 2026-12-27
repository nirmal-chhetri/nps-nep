'use strict';

// One prospective purchase at a time. No positions, orders or account credentials.
const Adviser=(()=>{
 const paper=typeof Paper==='undefined'?require('./paper.js'):Paper;
 const portfolio=typeof Portfolio==='undefined'?require('./portfolio.js'):Portfolio;
 const periods=[3,5,10,20,60,120,240];
 const stressed=paper.create({cash:100000,slip:.005});
 const finite=Number.isFinite;
 const valid=p=>p&&[p.cash,p.loss].every(n=>finite(n)&&n>=0&&n<=1e8)&&
  p.loss<=p.cash&&periods.includes(p.max);

 function candidate(h,s,price,group,source){
  const {tape,net,v6,adviser}=source;
  const qty=h===20?100:10;
  const buy=paper.estimate(stressed,'buy',qty,price);
  const proceeds=paper.estimate(stressed,'sell',qty,price*.9,buy.gross/qty);
  const base={h,qty,cost:buy.net,loss:buy.net-proceeds.net};
  if(h>20){
   const row=adviser.tables?.[h]?.[group],r=row?.returns;
   if(!row||row.pooled!==false||!Number.isInteger(row.days)||row.days<30||
      !Number.isInteger(row.n)||row.n<200||!row.last_exit||row.last_exit>adviser.through||
      !Array.isArray(r)||r.length!==51||!r.every((x,i)=>finite(x)&&x> -1&&(!i||x>=r[i-1])))return null;
   const trade=portfolio.trade(price,qty,r,.005);
   return {...base,prob:trade.prob,net:trade.net,loss:Math.max(base.loss,-trade.low)};
  }
  if(h===20){
   const model=v6.predictions?.[s],other=v6.sector?.predictions?.[s];
   const trained=v6.sector?.through?.net;
   if(v6.sector?.asof!==tape.end||!trained||trained>tape.end||!model||!other||!finite(other.net)||
      !finite(model.net)||!finite(model.prob)||model.prob<0||model.prob>1)return null;
   // Both estimates already include ordinary fees. Require room for extra slippage.
   return {...base,net:model.net,prob:model.prob,sectorNet:other.net};
  }
  const pair=net?.asof===tape.end&&net.predictions?.[tape.end]?.[s]?.[h];
  if(!Array.isArray(pair)||!finite(pair[0])||!finite(pair[1])||pair[0]<0||pair[0]>1)return null;
  return {...base,net:pair[1],prob:pair[0]};
 }

 function decide(source,s,limits,expired=false){
  const {tape:t,v6,adviser}=source;
  const checks=[];
  const no=(reason,unknown=false)=>({answer:unknown?'No for now':'No',days:0,reason,checks});
  if(expired)return no('The saved close is too old or a later session has started. Wait for an updated daily snapshot.',true);
  if(!valid(limits))return no('Set your purchase budget, loss allowance and longest holding period to check this stock.',true);
  if(!limits.cash||!limits.loss)return no('Your budget or loss allowance leaves no room for a new purchase.');
  const firm=t.firms[s],group=adviser?.group?.[s];
  if(!firm||!Number.isInteger(group)||group<0||group>7||adviser.asof!==t.end||
     !adviser.through||adviser.through>t.end||!v6?.trained||v6.trained>t.end)
   return no('Comparable price history or matching forecast dates are missing.',true);
  const bars=firm.rows.slice(-21),last=t.cal.length-1;
  if(bars.length!==21||bars.some((r,i)=>r[0]!==last-20+i||!finite(r[4])||r[4]<=0||!finite(r[5])||r[5]<=0))
   return no('This share needs 21 comparable prices through the selected close.',true);
  const info=v6.context?.firms?.[s];
  if(!info||v6.context.asof!==t.end||!Array.isArray(info.events))
   return no('Company disclosures have not been verified for this close.',true);
  if(info.adjustment||info.events.some(e=>['Price adjustment','Trading status','Merger or acquisition','Rights shares'].includes(e.category)))
   return no('A recent trading or corporate action notice needs review before investing.');
  const fund=info.fund,eps=fund?.metrics?.['EPS (NPR)'];
  const age=Date.parse(t.end)-Date.parse(fund?.date);
  if(!finite(fund?.score)||fund.score<0||fund.score>100||!finite(eps)||!finite(age)||age<=0||age>120*86400000)
   return no('A comparable financial filing and sector score are missing or out of date.',true);
  if(eps<=0||fund.score<50)return no('The latest earnings or sector comparison falls short of the financial screen.');
  const price=bars.at(-1)[4],volume=bars.slice(1).map(r=>r[5]).sort((a,b)=>a-b);
  const capacity=(volume[9]+volume[10])/200;
  for(const h of periods){
   if(h>limits.max)break;
   const a=candidate(h,s,price,group,source);
   if(!a){checks.push({h,why:'Unavailable'});continue}
   const why=a.qty>capacity?'Thin volume':a.cost>limits.cash?'Over budget':
    a.loss>limits.loss?'Loss too large':a.net<=(h>20?0:.006)?'Low net return':
    h===20&&a.sectorNet<=.006?'Low sector estimate':
    a.prob<(h===20 ? .5 : .55)?'Low profit rate':'Pass';
   checks.push({...a,why});
   if(why==='Pass')return {answer:'Yes',days:h,checks,choice:a,
    reason:'This is the shortest tested period that clears your limits, the liquidity check and the after-cost screen.'};
  }
  if(checks.every(r=>r.why==='Unavailable'))return no('No matched forecast is available within your time limit.',true);
  return no('No tested period within your time limit cleared all the checks.');
 }
 return {decide,valid,periods};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=Adviser;

if(typeof document!=='undefined'){
 const source={tape:T,net:N,v6:research6,adviser:adviserData};
 const key='nepse.adviser.limits.v1';
 let limits=null,review=false;
 try{const p=JSON.parse(sessionStorage.getItem(key));if(Adviser.valid(p))limits=p}catch{}
 const dialog=$('adviceSettings'),form=$('adviceForm');
 const reviewButton=$('adviceReview');
 const period=n=>n?n+' trading sessions':'0 days';
 function show(){
  const expired=!!(completedSince()||laterSession||T.end>today()||
    npt(quotes.get(ticker)?.time||0).slice(0,10)>T.end);
  if(!expired)review=false;
  const a=Adviser.decide(source,ticker,limits,expired&&!review);
  $('advice').dataset.result=a.days?'yes':a.answer==='No'?'no':'wait';
  $('adviceTitle').textContent=ticker+' · '+(review?'Historical test':'Personal adviser');
  $('adviceDate').textContent=(review?'As of ':expired?'Outdated close · ':'Practice · ')+day(T.end);
  $('adviceAnswer').textContent=a.answer;
  $('adviceTerm').textContent=period(a.days);
  $('adviceEdit').textContent=limits?'My limits':'Set my limits';
  reviewButton.hidden=!expired;
  reviewButton.textContent=review?'Back to today':'Test saved close';
  const details=$('adviceDetails');
  if(details.hidden)return;
  details.innerHTML='<p><b>'+esc(a.reason)+'</b></p>'+
   (review?'<p>Historical simulation only. This decision does not apply today.</p>':'')+
   (limits?'<p>Maximum purchase '+rs(limits.cash)+' · Stress loss limit '+rs(limits.loss)+' · Up to '+period(limits.max)+'</p>':'')+
   (a.checks.length?table(['Sessions','Shares','Buy cost','Stress loss','Net estimate','Profit rate','Check'],a.checks.map(c=>
    [c.h,c.qty??'—',rs(c.cost),rs(c.loss),ret(c.net),pct(c.prob),c.why]))+
    '<p>The estimated profit rate must reach 55%, or 50% for 20 sessions. Up to 20 sessions, estimated net returns must exceed 0.6% to allow for extra costs. The 20-session sector estimate must also pass.</p>'+
    '<p>Entry is the next opening price, estimated here at the close. Count trading sessions from entry. Recheck if the price changes. Stress uses a 10% fall or a worse historical downside scenario. Losses can be larger.</p>'+
    '<p>From 60 sessions onward, the rate is the share of 51 historical peer scenarios that made money after fees and 0.5% slippage each way. The average net return must be positive. These scenarios exclude incomplete trades. No holding period has a proven advantage.</p>':'')+
   '<p>For new money only. No does not mean sell. Each stock is assessed separately. These experimental estimates do not place trades.</p>';
 }
 $('adviceEdit').onclick=()=>{
  $('adviceCash').value=limits?.cash??'';
  $('adviceLoss').value=limits?.loss??'';
  $('adviceMax').value=limits?.max??'';
  $('adviceLoss').setCustomValidity('');
  dialog.showModal();
 };
 form.oninput=()=>$('adviceLoss').setCustomValidity('');
 form.onsubmit=e=>{
  e.preventDefault();
  const p={cash:$('adviceCash').valueAsNumber,loss:$('adviceLoss').valueAsNumber,max:+$('adviceMax').value};
  if(!Adviser.valid(p)){
   $('adviceLoss').setCustomValidity('Keep your loss allowance within the purchase budget.');
   form.reportValidity();return;
  }
  limits=p;
  try{sessionStorage.setItem(key,JSON.stringify(p))}catch{}
  dialog.close();show();
 };
 $('adviceClear').onclick=()=>{
  limits=null;review=false;form.reset();
  try{sessionStorage.removeItem(key)}catch{}
  dialog.close();show();
 };
 $('adviceWhy').onclick=()=>{
  const d=$('adviceDetails');
  d.hidden=!d.hidden;$('adviceWhy').setAttribute('aria-expanded',String(!d.hidden));show();
 };
 reviewButton.onclick=()=>{
  review=!review;show();
  if(review&&!limits)$('adviceEdit').click();
 };
 document.addEventListener('visibilitychange',()=>{if(!document.hidden&&view==='analysis')show()});
 window.showAdviser=show;
}
