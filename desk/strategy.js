'use strict';
const Strategy=(()=>{
 const sim=typeof Paper==='undefined'?require('./paper.js'):Paper;
 function decide(prob,holding,cut){
  if(!prob)return null;
  return prob[2]>=cut&&!holding?'buy':prob[0]>=cut&&holding?'sell':null
 }
 function measure(tape,forecast,symbol,hold=false){
  const origin=Object.keys(forecast.experimental).sort()[0],start=tape.cal.indexOf(origin);
  let state=sim.create({mode:'replay',day:start,cash:100000});
  const bars=tape.firms[symbol].rows;
  let i=bars.findIndex(r=>r[0]>=start),tries=0,denied=0,eligible=0;
  for(let d=start;d<tape.cal.length-1;d++){
   const date=tape.cal[d],p=forecast.experimental[date]?.[symbol],position=state.positions[symbol];
   if(p)eligible++;
   const side=hold?(p&&!tries?'buy':null):decide(p,position,.55);
   if(i>=0)while(bars[i]?.[0]<d)i++;
   if(side&&bars[i]?.[0]===d){
    tries++;
    const time=sim.at(date);
    try{state=sim.submit(state,{symbol,price:bars[i][4],time,side,qty:side==='buy'?10:position.qty},time)}
    catch(e){if(!/Not enough available virtual cash|interrupted/.test(e.message))throw e;denied++}
   }
   if(state.positions[symbol]||state.orders.at(-1)?.status==='pending')state=sim.advance(state,tape);
   else state={...state,day:d+1,clock:sim.at(tape.cal[d+1])};
  }
  const res=sim.summary(state);
  return {symbol,eligible,fills:state.fills.length,denied:denied+state.orders.length-state.fills.length,
    open:res.positions.length,warning:res.warnings.length,pnl:res.pnl,fees:res.fees,tax:res.taxes};
 }
 function compare(tape,forecast){
  const rows=Object.keys(tape.firms).sort().map(symbol=>({strategy:measure(tape,forecast,symbol),hold:measure(tape,forecast,symbol,true)})).filter(r=>r.strategy.eligible);
  const sum=(a,k)=>a.reduce((n,r)=>n+r[k],0);
  const describe=key=>{
   const a=rows.map(r=>r[key]);
   return {tested:a.length,active:a.filter(r=>r.fills).length,open:sum(a,'open'),warnings:sum(a,'warning'),
     fills:sum(a,'fills'),up:a.filter(r=>r.pnl>0).length,down:a.filter(r=>r.pnl<0).length,
     flat:a.filter(r=>r.pnl===0).length,mean:sum(a,'pnl')/a.length,charges:(sum(a,'fees')+sum(a,'tax'))/a.length}
  };
  return {strategy:describe('strategy'),hold:describe('hold'),rows};
 }
 function size(state,price,cap){
  if(!Number.isFinite(cap)||cap<=0||!Number.isFinite(price)||price<=0)return 0;
  // Commission steps can make the total cost drop at the next tier.
  // Descend from the no-fee bound, testing each group after costs.
  let n=Math.min(1000000,Math.floor((cap+.005)/(price*(1+state.slip)*10)));
  while(n>0&&sim.estimate(state,'buy',n*10,price).net>cap)n--;
  return n*10
 }
 return {decide,measure,compare,size};
})();
if(typeof module!=='undefined'&&module.exports){
 module.exports=Strategy;
 if(require.main===module)console.log(JSON.stringify(Strategy.compare(require('./market.json'),require('../forecast/out.json')),null,2));
}
