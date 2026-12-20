'use strict';
// Pure virtual-account transitions. All clocks, prices and archive rows come from the caller.
const Paper=(()=>{
 const feeModel=typeof Engine!=='undefined'?Engine:require('./engine.js');
 const requireThat=(ok,message)=>{if(!ok)throw Error(message)};
 const positive=n=>Number.isFinite(n)&&n>0;
 const strict=s=>s.mode==='replay'&&s.strict===true;
 function money(n){
  const paise=Math.round(Math.abs(n)*100*(1+Number.EPSILON));
  requireThat(Number.isSafeInteger(paise),'Amount outside the supported NPR range.');
  return paise===0?0:Math.sign(n)*paise/100;
 }
 function stamp(n){
  requireThat(Number.isSafeInteger(n)&&n>=1e11&&n<=8640000000000000,'Use a valid epoch timestamp in milliseconds.');
  return n;
 }
 function at(date){
  requireThat(typeof date==='string'&&/^\d{4}-\d\d-\d\d$/.test(date),'Missing archive date.');
  const t=stamp(Date.parse(date+'T15:00:00+05:45'));
  requireThat(new Date(t).toISOString().slice(0,10)===date,'Invalid archive date.');
  return t;
 }
 function valid(s,now){
  requireThat(s?.version===1&&['forward','replay'].includes(s.mode)&&Array.isArray(s.orders)&&Array.isArray(s.fills)&&s.marks&&s.positions&&Number.isFinite(s.cash)&&s.cash>=0,'Invalid practice account.');
  requireThat(Number.isFinite(s.tax)&&s.tax>=0&&s.tax<=1&&Number.isFinite(s.slip)&&s.slip>=0&&s.slip<=.10,'Invalid simulation settings.');
  if(strict(s))validateSettlement(s);
  requireThat(stamp(now)>=s.clock,'The account clock cannot move backwards.');
 }
 // A saved account without the flag uses its original rules. Never infer lot dates.
 function validateSettlement(s){
  const message='Missing settlement history. Reset the strict replay account.';
  requireThat(Number.isSafeInteger(s.day)&&s.day>=0&&Array.isArray(s.settlements)&&
   s.settlements.every(x=>Number.isSafeInteger(x?.day)&&positive(x.amount)),message);
  for(const p of Object.values(s.positions)){
   requireThat(Array.isArray(p.lots)&&p.lots.length>0&&p.lots[0]?.day===p.firstDay&&
    p.lots.every((lot,i)=>Number.isSafeInteger(lot?.day)&&lot.day>=0&&lot.day<=s.day&&
      (!i||p.lots[i-1].day<=lot.day)&&Number.isSafeInteger(lot.qty)&&lot.qty>0&&lot.qty%10===0)&&
    p.lots.reduce((n,lot)=>n+lot.qty,0)===p.qty,message);
  }
 }
 function marketEvent(e,now,source){
  const symbol=typeof e?.symbol==='string'?e.symbol.trim().toUpperCase():'';
  requireThat(/^[A-Z0-9-]{1,18}$/.test(symbol),'Choose a valid share symbol.');
  requireThat(positive(e.price)&&money(e.price)>0,'A positive reference price is required.');
  requireThat(stamp(e.time)<=now,'Future prices are not accepted.');
  const label=typeof e.source==='string'?e.source.trim().replace(/[<>\x00-\x1F]/g,'').slice(0,100):'';
  return {symbol,price:e.price,time:e.time,source:label||source};
 }
 function create({mode='forward',cash,tax=.10,slip=.002,day=null,strict:conservative=false}={}){
  requireThat(mode==='forward'||mode==='replay','Choose replay or forward mode.');
  requireThat(positive(cash)&&money(cash)>0,'Enter a positive virtual cash balance.');
  requireThat(Number.isFinite(slip)&&slip>=0&&slip<=.10&&Number.isFinite(tax)&&tax>=0&&tax<=1,'Check simulated tax and slippage.');
  requireThat(mode!=='replay'||(Number.isSafeInteger(day)&&day>=0),'Choose a valid replay session.');
  const state={version:1,mode,start:money(cash),cash:money(cash),tax,slip,day:mode==='replay'?day:null,clock:0,realized:0,marks:{},positions:{},orders:[],fills:[]};
  if(mode==='replay'&&conservative===true)Object.assign(state,{strict:true,settlements:[]});
  return state;
 }
 function estimate(s,side,qty,raw,basis=0){
  requireThat(side==='buy'||side==='sell','Choose buy or sell.');
  requireThat(Number.isSafeInteger(qty)&&qty>=10&&qty%10===0,'Quantity must be a positive multiple of 10.');
  requireThat(positive(raw)&&Number.isFinite(basis)&&basis>=0,'Check the reference price and cost basis.');
  const sell=side==='sell',price=raw*(1+(sell?-s.slip:s.slip));
  const gross=money(price*qty),fee=money(feeModel.fees(gross,sell));
  const tax=sell?money(Math.max(0,gross-basis*qty)*s.tax):0;
  return {price,gross,fee,tax,net:money(sell?gross-fee-tax:gross+fee)};
 }
 // Share untouched records between immutable versions. Replace modified entries.
 const copy=(s,clock)=>({...s,clock,positions:{...s.positions},marks:{...s.marks},orders:s.orders.slice(),fills:s.fills.slice()});
 const pending=o=>o.status==='pending';
 const reserved=s=>money(s.orders.reduce((n,o)=>pending(o)?n+o.reserved:n,0));
 // Cash includes receivables for equity. Only released proceeds can cover purchases.
 const unsettled=s=>strict(s)?money(s.settlements.reduce((n,r)=>r.day>s.day?n+r.amount:n,0)):0;
 const sellable=(s,p,day)=>!p?0:!strict(s)?p.qty:p.blocked||p.warning?0:
  p.lots.reduce((n,lot)=>day>=lot.day+2?n+lot.qty:n,0);
 const available=(s,k)=>sellable(s,s.positions[k],s.day+1)-s.orders.reduce((n,o)=>pending(o)&&o.side==='sell'&&o.symbol===k?n+o.qty:n,0);
 function reduceLots(lots,qty){
  const kept=[];
  for(const lot of lots){
   const sold=Math.min(qty,lot.qty);
   if(sold<lot.qty)kept.push({day:lot.day,qty:lot.qty-sold});
   qty-=sold;
  }
  return kept;
 }
 function submit(s,request,now){
  valid(s,now);
  const replay=s.mode==='replay';
  const ref=marketEvent(request,now,replay?'Archive close':'Delayed quote');
  const {side,qty}=request,{symbol,price}=ref,p=s.positions[symbol],mark=s.marks[symbol];
  if(replay)requireThat(ref.time===now&&(!s.clock||s.clock===now),'Use the current replay close.');
  requireThat(!request.broken&&!p?.blocked&&!p?.warning,'Price history is interrupted. Check the reference before continuing.');
  requireThat(!mark||ref.time>mark.time||(ref.time===mark.time&&price===mark.price),'Use the latest recorded price.');
  const est=estimate(s,side,qty,price,p?.basis||0);
  if(side==='buy')requireThat(est.net<=money(s.cash-reserved(s)-unsettled(s)),
   unsettled(s)>0?'Not enough available virtual cash. Sale proceeds settle at T+2.':'Not enough available virtual cash, including fees.');
  else requireThat(qty<=available(s,symbol),strict(s)?'Not enough unreserved shares eligible for the next open under T+2.':'Not enough unreserved shares to sell.');
  const out=copy(s,now);
  out.marks[symbol]=ref;
  out.orders.push({id:s.orders.length+1,symbol,side,qty,price,time:now,referenceTime:ref.time,source:ref.source,
    reserved:side==='buy'?est.net:0,status:'pending',reason:''});
  return out;
 }
 function finish(s,i,status,reason,time){
  s.orders[i]={...s.orders[i],status,reason,closedAt:time,reserved:0};
 }
 function cancel(s,id,now){
  valid(s,now);
  const i=s.orders.findIndex(o=>o.id===id&&pending(o));
  requireThat(i!==-1,'Only pending orders can be cancelled.');
  const out=copy(s,s.mode==='replay'?s.clock:now);
  finish(out,i,'cancelled','Cancelled by user.',out.clock);
  return out;
 }
 // Orders execute in submission order. A price gap cannot spend another order's hold.
 function settle(s,i,event){
  const {id,symbol,qty,side}=s.orders[i],p=s.positions[symbol];
  const {time,source,price:raw}=event;
  const buy=side==='buy',e=estimate(s,side,qty,raw,p?.basis||0);
  const cashFlow=buy?-e.net:e.net;
  const remaining=money(s.cash+cashFlow);
  const otherHolds=money(reserved(s)-s.orders[i].reserved);
  if(money(remaining-unsettled(s))<otherHolds||(!buy&&(sellable(s,p,s.day)<qty||e.net<=0))){
   finish(s,i,'rejected',buy?'Later price exceeded available cash.':'Insufficient shares or proceeds after fees.',time);
   return;
  }
  let realized=0;
  if(buy){
   const total=(p?.qty||0)+qty;
   requireThat(Number.isSafeInteger(total),'Share quantity is too large.');
   s.positions[symbol]={qty:total,basis:((p?.basis||0)*(p?.qty||0)+e.gross)/total,cost:money((p?.cost||0)+e.net)};
   if(strict(s)){
    const lots=[...(p?.lots||[]),{day:s.day,qty}];
    Object.assign(s.positions[symbol],{lots,firstDay:lots[0].day});
   }
  }else{
   const released=qty===p.qty?p.cost:money(p.cost*qty/p.qty);
   realized=money(e.net-released);
   s.realized=money(s.realized+realized);
   if(p.qty===qty)delete s.positions[symbol];
   else s.positions[symbol]={...p,qty:p.qty-qty,cost:money(p.cost-released)};
   if(strict(s)){
    if(p.qty>qty){
     const lots=reduceLots(p.lots,qty);
     Object.assign(s.positions[symbol],{lots,firstDay:lots[0].day});
    }
    s.settlements.push({id,amount:e.net,day:s.day+2});
   }
  }
  s.cash=remaining;
  finish(s,i,'filled','',time);
  s.fills.push({id,symbol,qty,side,raw,time,source,...e,cashFlow,cash:s.cash,realized});
 }
 function process(s,event,bar){
  const k=event.symbol,p=s.positions[k];
  if(p?.blocked)return;
  if(p?.warning)s.positions[k]={...p,warning:''};
  // Only one event per symbol per replay day. Fills on both sides share one allowance.
  const single=bar&&bar[2]===bar[3];
  let capacity=bar?Math.floor(bar[5]/100):Infinity;
  for(let i=0;i<s.orders.length;i++){
   const order=s.orders[i];
   if(!pending(order)||order.symbol!==k||event.time<=order.time)continue;
   if(single||order.qty>capacity){
    finish(s,i,'cancelled',single?'Single-price session. No fill.':'Above the remaining 1% daily volume limit. No fill.',s.clock);
    continue;
   }
   settle(s,i,event);
   if(s.orders[i].status==='filled')capacity-=order.qty;
  }
  s.marks[k]=event;
 }
 function interrupt(s,k,reason,blocked,time){
  const p=s.positions[k];
  if(p&&!p.blocked)s.positions[k]={...p,blocked,warning:reason};
  s.orders.forEach((o,i)=>{
   if(pending(o)&&o.symbol===k)finish(s,i,'cancelled',reason,time);
  });
 }
 function tick(s,t,now){
  valid(s,now);
  requireThat(s.mode==='forward','Replay accounts use archive sessions.');
  const e=marketEvent(t,now,'Delayed quote'),prev=s.marks[e.symbol];
  if((prev&&e.time<=prev.time)||s.positions[e.symbol]?.blocked)return s;
  const out=copy(s,now);
  if(t.broken)interrupt(out,e.symbol,'Possible reference change. Last comparable mark held. Reset to restart.',true,now);
  else process(out,e);
  return out;
 }
 function validBar(row){
  if(!row)return false;
  const [,o,h,l,c,v]=row;
  return [o,h,l,c,v].every(positive)&&l<=Math.min(o,c)&&h>=Math.max(o,c);
 }
 function advance(s,tape){
  requireThat(s?.mode==='replay','Forward accounts use timestamped quotes.');
  const d=s.day,cal=tape?.cal;
  requireThat(Number.isInteger(d)&&cal?.[d]&&cal[d+1],'No later archive session is available.');
  const before=at(cal[d]),close=at(cal[d+1]),open=close-4*3600000;
  valid(s,before);
  requireThat((!s.clock||s.clock===before)&&open>before,'Archive calendar changed. Reset replay.');
  const out=copy(s,close);out.day=d+1;
  if(strict(out))out.settlements=s.settlements.filter(r=>r.day>out.day);
  const symbols=new Set([...Object.keys(s.positions),...s.orders.filter(pending).map(o=>o.symbol)]);
  for(const symbol of symbols){
   if(out.positions[symbol]?.blocked)continue;
   const rows=tape.firms?.[symbol]?.rows||[];
   const a=rows.filter(r=>r[0]===d),b=rows.filter(r=>r[0]===d+1);
   const prev=a[0],next=b[0];
   if(a.length!==1||b.length!==1||!validBar(prev)||!validBar(next)){
    interrupt(out,symbol,'Missing or invalid archive bar. No fill. Last price held.',false,close);
    continue;
   }
   // This is a retrospective archive quality check, not an input to order selection.
   if(!Number.isFinite(next[7])||Math.abs(100*(next[4]/prev[4]-1)-next[7])>.020000001||
      (s.marks[symbol]?.time===before&&s.marks[symbol].price!==prev[4])){
    interrupt(out,symbol,'Possible reference change. Last comparable mark held. Reset to restart.',true,close);
    continue;
   }
   process(out,{symbol,price:next[1],time:open,source:'Archive open'},strict(out)?next:null);
   out.marks[symbol]={symbol,price:next[4],time:close,source:'Archive close'};
  }
  return out;
 }
 function summary(s){
  if(strict(s))validateSettlement(s);
  const held=reserved(s),unsettledCash=unsettled(s),warnings=[];
  const positions=Object.entries(s.positions).map(([symbol,p])=>{
   const mark=s.marks[symbol],value=money(p.qty*mark.price);
   if(p.warning)warnings.push(symbol+' · '+p.warning);
   return {symbol,...p,...mark,available:available(s,symbol),value,unrealized:money(value-p.cost),warning:p.warning||''};
  });
  const value=money(positions.reduce((n,p)=>n+p.value,0)),equity=money(s.cash+value);
  const total=key=>money(s.fills.reduce((n,f)=>n+f[key],0));
  return {cash:s.cash,available:money(s.cash-held-unsettledCash),reserved:held,unsettledCash,value,equity,realized:s.realized,
   unrealized:money(positions.reduce((n,p)=>n+p.unrealized,0)),pnl:money(equity-s.start),
   fees:total('fee'),taxes:total('tax'),positions,pending:s.orders.filter(pending),warnings};
 }
 return {create,at,submit,cancel,tick,advance,summary,estimate};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=Paper;
