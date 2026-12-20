'use strict';
function assessSix(tape,v,cash,reserve,risk){
 if(!Number.isSafeInteger(cash)||cash<1||cash>1e8||!Number.isSafeInteger(reserve)||reserve<0||reserve>cash||![.03,.05,.10].includes(risk))throw Error('Check your cash, reserve and loss allowance. Reserve cannot exceed cash.');
 const available=cash-reserve,allowance=available*risk;
 const paper=typeof Paper==='undefined'?require('./paper.js'):Paper;
 const w=paper.create({cash}),rows=[];
 for(const [s,f] of Object.entries(tape.firms)){
  const p=v.predictions[s],c=v.context?.firms?.[s],quality=c?.fund?.score;
  const base={s,name:f.name,sector:f.sector,p,c,quality};
  if(!p){rows.push({...base,status:'No estimate',reason:'This model needs 21 comparable daily closes.'});continue}
  const bars=f.rows.slice(-20),price=bars.at(-1)[4],vol=bars.map(b=>b[5]).sort((a,b)=>a-b);
  const buy=paper.estimate(w,'buy',100,price);
  const gain=x=>paper.estimate(w,'sell',100,x,buy.gross/100).net-buy.net;
  let lo=price,hi=price*2;
  while(gain(hi)<0)hi*=2;
  for(let i=0;i<35;i++){const mid=(lo+hi)/2;if(gain(mid)<0)lo=mid;else hi=mid}
  const loss=-gain(price*.9),cost=buy.net;
  const blocker=cost>available?'The purchase would use your reserve or exceed your cash.':
   loss>allowance?'A 10% price drop would exceed your loss allowance.':
   (vol[9]+vol[10])/2<10000?'100 shares exceed 1% of recent median volume.':
   !c?'No matching disclosure snapshot. Wait for an update.':
   c?.adjustment||c?.events?.some(e=>e.category==='Trading status')?'Review the trading or price adjustment notice before testing.':'';
  const reason=blocker||(p.net<=0?'The model expects a loss after costs.':p.prob<.5?'The model estimates a net gain in fewer than half of cases.':'This size fits the practice limits. The ranking still lacks a proven advantage.');
  rows.push({...base,price,cost,loss,breakEven:Math.ceil(hi*100)/100,gain:cost*p.net,reason,
   status:blocker?'Skip':p.net>0&&p.prob>=.5?'Watch':'Wait'});
 }
 rows.sort((a,b)=>(b.p?.net??-Infinity)-(a.p?.net??-Infinity)||a.s.localeCompare(b.s));
 return {rows,available,allowance,cash,reserve}
}
if(typeof module!=='undefined'&&module.exports)module.exports=assessSix;
if(typeof document!=='undefined') {
 const SixUI=(()=>{
  const v=research6,r=v.report,f=v.forward;
  let plan,limit=10,old=false;
  function check(){
   if(old)return;
   $('sixDate').textContent='Daily close · '+day(T.end)+(completedSince()||laterSession?' · Historical only':'');
  }
  function evidence(){
   const metrics=[['V6 top 10%',r.top],['V5 groups, top 10%',r.v5],['Recent winners',r.momentum],['All eligible',r.all]];
   $('sixEvidence').innerHTML='<h3>Historical test · '+day(r.start)+' – '+day(r.last_exit)+'</h3>'+
   '<p>We refit each year using earlier completed trades. The model combines market and sector trends, momentum, volatility, liquidity and costs. It estimates profit after costs and average return separately. A rising share can still lose money after charges.</p>'+
   table(['Group','Scored / chosen','Model net','Observed net','Stress net','Made money'],metrics.map(([label,m])=>[label,fmt(m.scored,0)+' / '+fmt(m.issued,0),ret(m.estimate),ret(m.net),ret(m.stress),pct(m.positive)]))+
   '<p>V6 versus all shares averaged '+ret(r.top.net-r.all.net)+' in excess return. The 95% interval was '+ret(r.spread_interval[0])+' to '+ret(r.spread_interval[1])+'. Profit probability error (Brier, lower is better) was '+fmt(r.brier,4)+' versus '+fmt(r.base_brier,4)+' for the historical frequency. These results do not justify live trading.</p>'+
   '<p>We average within each of '+r.dates+' overlapping decision dates, then across dates. Missing, interrupted and unsuitable trades are excluded. All groups assume 100 shares per company, bought at the next open and sold at the open 20 sessions later. V5 uses its earlier grouping method repriced for 100 shares. We assume fees, 10% tax on positive gross gains and 0.2% slippage each way, raised to 0.5% in stress. Actual prices and taxes may differ. No dividends. The company list and earlier research may bias results.</p>'+
   '<h3>New forecasts · first recorded version</h3>'+
   line('Waiting for outcomes',f.pending+' dates')+line('Mature dates / comparable dates',f.origins+' / '+f.paired)+line('Scored / unresolved trades',fmt(f.scored,0)+' / '+fmt(f.missing,0))+line('Late / other version or unavailable date',f.late+' / '+f.other)+
   (f.results?line('V6 / winners / all',f.results.slice(0,3).map(x=>ret(x)).join(' · '))+line('Probability error',fmt(f.results[3],4)):empty('No complete forward comparison yet. Each cohort needs the next open and 20 more market sessions.'))+
   '<p>The local server records the first run per close during daily refresh. Entries issued at or after 10:30 Nepal time on the next recorded session are excluded. A sleeping server can miss dates. No independent timestamp service is connected.</p>'+
   '<h3>Data behind this screen</h3>'+line('Model trained through',day(v.trained))+line('Disclosure and financial snapshot',day(v.context?.asof))+
   '<p>Prices update separately. Company notices and sector scores provide context only. They do not enter the fitted model. Budget and notice checks are separate from the historical ranking test. An empty news list does not establish that nothing happened.</p>'
  }
  function filtered(){
   const q=$('sixSearch').value.trim().toLowerCase();
   return plan.rows.filter(x=>(x.s+' '+x.name).toLowerCase().includes(q))
  }
  function render(){
   const rows=filtered();
   $('sixCount').textContent='Showing '+Math.min(rows.length,limit)+' of '+rows.length+' companies by estimated net return. Tap a symbol for the reason and break-even price.';
   $('sixRows').innerHTML=table(['Company','Paper check','Cost','Model net','Model gain / loss','Profit chance','20-day move'],rows.slice(0,limit).map(a=>['<button class="tickerLink" data-six="'+esc(a.s)+'">'+esc(a.s)+' ›</button>',a.status,rs(a.cost),ret(a.p?.net),priceTag(a.gain),pct(a.p?.prob),ret(a.p?.momentum)]));
   $('sixMore').hidden=rows.length<=limit
  }
  function detail(s){
   const a=plan.rows.find(x=>x.s===s),ctx=a.c;
   $('detailName').textContent=s+' · '+a.status;
   $('detailValues').innerHTML='<p>'+esc(a.name)+' · '+esc(a.sector)+'</p>'+note(esc(a.reason))+
   (a.p?line('Last close',rs(a.price))+line('Cost for 100 shares',rs(a.cost))+line('Break-even sale price',rs(a.breakEven))+line('Model gain / loss',priceTag(a.gain))+line('Loss if price falls 10%',priceTag(-a.loss))+line('Your loss allowance',rs(plan.allowance))+
   '<p>These figures use the last close as a purchase estimate. Recheck at the next open. A larger drop can lose more. The practice exit is 20 sessions after entry.</p>':'')+
   '<h3>Company context · '+day(v.context?.asof)+'</h3>'+line('Sector score out of 100',fmt(a.quality,1))+line('Filing date',day(ctx?.fund?.date))+
   (ctx?.fund?.reason?empty(ctx.fund.reason):'')+Object.entries(ctx?.fund?.metrics||{}).map(([k,x])=>line(esc(k),typeof x==='number'?fmt(x):esc(x))).join('')+
   '<h3>Recent notices</h3>'+(ctx?.events?.map(e=>'<p><small>'+day(e.date)+' · '+esc(e.category)+'</small><br>'+(e.url?.startsWith('https://')?'<a rel="noopener noreferrer" target="_blank" href="'+esc(e.url)+'">'+esc(e.title)+'</a>':esc(e.title))+'</p>').join('')||empty('No matching notice in this snapshot. Coverage is incomplete.'))+
   '<p class="muted">These dated notices and sector comparisons are separate from the price model. They may be older than the latest close.</p>';
   $('toChart').onclick=()=>{$('detailPlan').close();changeSymbol(s);location.hash='analysis'};
   $('detailPlan').showModal()
  }
  function calculate(){
   try{
    plan=assessSix(T,v,+$('sixCash').value,+$('sixReserve').value,+$('sixRisk').value);
    limit=10;
    $('sixStatus').textContent='';
    const count=plan.rows.filter(a=>a.status==='Watch').length;
    $('sixAnswer').innerHTML='<div class="row"><h2>Wait · Keep your cash</h2><span class="symbol">NEPSE over 20 sessions · '+ret(T.index.at(-1)/T.index.at(-21)-1)+'</span></div>'+
     (!v.context?note('Company notices are unavailable for this close. The watchlist is paused.'):'')+'<p>The highest-ranked tenth averaged <b>'+ret(r.top.net)+'</b> after costs in historical tests. The model expected '+ret(r.top.estimate)+'. Use the list for practice only.</p>'+
     '<div class="balances">'+[['Cash kept',rs(plan.cash)],['Available after reserve',rs(plan.available)],['Loss allowance',rs(plan.allowance)],['Practice watchlist',count+(count===1?' company':' companies')]].map(([label,val])=>'<div><span class="muted">'+label+'</span><div class="balance">'+val+'</div></div>').join('')+'</div>'+
     '<p class="muted">Each row is a separate test. Watch means 100 shares fit your cash and a 10% price drop fits the loss allowance, with enough volume, no flagged adjustment or trading notice, positive estimated return and at least 50% estimated chance of profit. Losses can exceed the allowance.</p>';
    render();$('sixResults').hidden=false
   }catch(e){$('sixResults').hidden=true;$('sixStatus').textContent=e.message}
  }
  function show(){
   $('fivePanel').hidden=!old;$('sixPanel').hidden=old;$('sixDate').hidden=old;
   $('legacyFive').setAttribute('aria-pressed',old);$('currentSix').setAttribute('aria-pressed',!old);
   if(old){Planner();return}
   check();if(!plan){evidence();calculate()}
  }
  $('legacyFive').onclick=()=>{old=true;show()};$('currentSix').onclick=()=>{old=false;show()};
  $('sixForm').onsubmit=e=>{e.preventDefault();calculate()};
  $('sixForm').oninput=()=>{$('sixResults').hidden=true;$('sixStatus').textContent='Check budget to update results.'};
  $('sixMore').onclick=()=>{limit+=25;render()};
  $('sixSearch').oninput=()=>{limit=10;render()};
  $('sixRows').onclick=e=>{const b=e.target.closest('[data-six]');if(b)detail(b.dataset.six)};
  $('sixCsv').onclick=()=>csv('NEPSE-V6-'+T.end+'.csv',[['date','model','symbol','check','cost_100','net_fraction','profit_probability','estimated_gain','break_even','loss_at_minus_10','reason'],...filtered().map(a=>[T.end,v.model,a.s,a.status,a.cost,a.p?.net,a.p?.prob,a.gain,a.breakEven,a.loss,a.reason])]);
  return {show,check}
 })();
 window.Six=SixUI;
}
