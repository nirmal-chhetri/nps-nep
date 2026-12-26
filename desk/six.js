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
function rankedSix(rows,order,industry,query){
 const q=query.trim().toLowerCase();
 const matches=rows.filter(a=>!industry||industry===a.sector);
 const exact=matches.find(a=>a.s.toLowerCase()===q);
 if(exact)return [exact];
 const found=matches.filter(a=>(a.s+' '+a.name).toLowerCase().includes(q));
 if(order==='v6')return found;
 const value=a=>order==='rise'?a.chart:a.study?.net;
 return found.sort((a,b)=>(value(b)??-Infinity)-(value(a)??-Infinity)||a.s.localeCompare(b.s))
}
if(typeof module!=='undefined'&&module.exports){module.exports=assessSix;module.exports.rankedSix=rankedSix}
if(typeof document!=='undefined') {
 const SixUI=(()=>{
  const v=research6,r=v.report,f=v.forward,study=v.sector,e=study.report;
  let plan,limit=10,old=false;
  function check(){
   if(old)return;
   $('sixDate').textContent='Daily close · '+day(T.end)+(completedSince()||laterSession?' · Historical only':'');
  }
  function evidence(){
   const groups=e.net.groups,accuracy=e.recent.models;
   $('sixMarket').innerHTML='<div class="row"><b>NEPSE · '+esc(study.risk.state)+'</b><span>Daily volatility · last 20 sessions <b>'+pct(study.risk.trailing,2)+'</b> · next 20 estimate <b>'+pct(study.risk.forecast,2)+'</b></span></div>'+
    '<small>Trend compares today’s close with 20 sessions ago. Elevated means recent volatility exceeds its 60-session level. Volatility measures move size in either direction.</small>';
   $('sixIndustry').innerHTML='<option value="">All sectors</option>'+[...new Set(Object.values(T.firms).map(a=>a.sector).filter(Boolean))].sort().map(s=>'<option value="'+esc(s)+'">'+esc(s)+'</option>').join('');
   const metrics=[['V6 chart model, top 10%',r.top],['Earlier V6, top 10%',r.original],['V5 groups, top 10%',r.v5],['Recent winners',r.momentum],['All eligible',r.all]];
   $('sixEvidence').innerHTML='<h3>Historical test · '+day(r.start)+' – '+day(r.last_exit)+'</h3>'+
   '<p>Each annual fit uses earlier completed trades. V6 compares 16 signals across shares, including sector momentum, changes in volume, trading ranges and costs. Accuracy counts calls above or below the 50% profit threshold. Lower Brier scores and smaller absolute return errors are better.</p>'+
   table(['Forecast','Accuracy','Brier score','Mean absolute error'],[
    ['V6 chart model',pct(r.accuracy,2),fmt(r.brier,5),pct(r.mae,2)],
    ['Earlier V6',pct(r.original_accuracy,2),fmt(r.original_brier,5),pct(r.original_mae,2)],
    ['Historical averages',pct(r.baseline,2),fmt(r.base_brier,5),pct(r.base_mae,2)]])+
   '<p>Of '+fmt(r.scored,0)+' scored trades, V6 gave '+fmt(r.profit_calls,0)+' at least a 50% chance of profit. '+fmt(r.profitable_calls,0)+' of those made money. Across all scored trades, '+fmt(r.profitable_cases,0)+' made money.</p>'+
   table(['Group','Scored / chosen','Observed net','Stress net','Made money'],metrics.map(([label,m])=>[label,fmt(m.scored,0)+' / '+fmt(m.issued,0),ret(m.net),ret(m.stress),pct(m.positive)]))+
   '<p>On dates with both results, V6’s top tenth averaged '+ret(r.spread)+' above all shares. The 95% interval was '+ret(r.spread_interval[0])+' to '+ret(r.spread_interval[1])+'. The ranking has no demonstrated profitable edge.</p>'+
   '<p>We average within each of '+r.dates+' overlapping decision dates, then across dates. Missing, interrupted and unsuitable trades are excluded. All groups assume 100 shares per company, bought at the next open and sold at the open 20 sessions later. V5 uses its earlier grouping method repriced for 100 shares. We assume fees, 10% tax on positive gross gains and 0.2% slippage each way, raised to 0.5% in stress. Actual prices and taxes may differ. No dividends. The company list and earlier research may bias results.</p>'+
   '<h3>Experimental models · '+day(e.start)+' – '+day(e.end)+'</h3>'+
   '<p>For each close we ranked all eligible shares before checking future prices. These figures cover the highest tenth under the same 100-share assumptions. Returns can change materially when exits are missing.</p>'+
   table(['Rank by','Scored / selected','Mean net','Higher slippage','Profitable'],[
    ['Sector model',groups.estimate],['Without sector and regime',groups.simple],['Sector momentum',groups.sector_mom],['Prior-day losers',groups.reversal]
   ].map(([label,g])=>[label,fmt(g.scored,0)+' / '+fmt(g.selected,0),ret(g.net),ret(g.stress),pct(g.win)]))+
   '<p>Across '+e.risk.dates+' index dates the average absolute error for daily volatility was '+pct(e.risk.mae,3)+' versus '+pct(e.risk.base_mae,3)+' using the last 20 sessions. We measure the root mean square of daily log returns.</p>'+
   '<h3>Next-close rises · '+day(e.recent.start)+' – '+day(e.recent.end)+'</h3>'+
   '<p>For each day’s highest fifth, precision measures how often selected stocks rose. Recall measures how many of all rises were selected. The averages weight dates equally. Binary Brier error covers all comparable forecasts.</p>'+
   table(['Rank by','Precision','Recall','Brier error'],[
    ['Chart probability',accuracy.chart],['Separate rise model',accuracy.pred],['Recalibrated chart',e.adjusted.top.models.pred],['Prior-day losers',accuracy.reversal]
   ].map(([label,g])=>[label,pct(g.precision,2),pct(g.recall,2),fmt(g.brier,5)]))+
   '<p>Historical comparisons informed these choices. Experimental estimates do not change V6 practice checks or trigger trades.</p>'+
   '<p>Across all scored stocks, the original rise labels caught '+pct(e.recent.same_calls.models.label.pooled_recall,2)+' of rises with '+pct(e.recent.same_calls.models.label.pooled_precision,2)+' precision. Selecting the chart’s highest fifth daily caught '+pct(accuracy.chart.pooled_recall,2)+' with '+pct(accuracy.chart.pooled_precision,2)+' precision. These totals pool companies across dates.</p>'+
   '<h3>New V6 forecasts · first recorded version</h3>'+
   line('Waiting for outcomes',f.pending+' dates')+line('Mature dates / comparable dates',f.origins+' / '+f.paired)+line('Scored / unresolved trades',fmt(f.scored,0)+' / '+fmt(f.missing,0))+line('Late / other version or unavailable date',f.late+' / '+f.other)+
   (f.results?line('V6 / winners / all',f.results.slice(0,3).map(x=>ret(x)).join(' · '))+line('Probability error',fmt(f.results[3],4)):empty('No complete forward comparison yet. Each cohort needs the next open and 20 more market sessions.'))+
   '<p>The local server records the first run per close during daily refresh. Entries issued at or after 10:30 Nepal time on the next recorded session are excluded. A sleeping server can miss dates. No independent timestamp service is connected.</p>'+
   '<h3>Data behind this screen</h3>'+line('Model trained through',day(v.trained))+line('Disclosure and financial snapshot',day(v.context?.asof))+
   '<p>Prices update separately. Company notices and sector scores provide context only. They do not enter the fitted model. Budget and notice checks are separate from the historical ranking test. An empty news list does not establish that nothing happened.</p>'
  }
  function filtered(){
   const order=$('sixOrder').value;
   let rows=plan.rows;
   if(order==='rise'&&$('sixFifth').checked){
    const eligible=rankedSix(rows,'rise','','').filter(a=>Number.isFinite(a.chart));
    rows=eligible.slice(0,Math.ceil(eligible.length/5));
   }
   return rankedSix(rows,order,$('sixIndustry').value,$('sixSearch').value)
  }
  function render(){
   const rows=filtered(),order=$('sixOrder').value,net=e.net.groups.estimate;
   const methods={
    v6:'V6 estimates after costs for 100 shares from the next open to the open 20 sessions later.',
    net:'Experimental · Ranked by estimated net return after costs. Sector move is the median 20-session return among eligible peers. The top tenth averaged '+ret(net.net)+' historically and '+ret(net.stress)+' at higher slippage. V6 practice checks stay unchanged.',
    rise:'Ranked by the chart model’s chance of a higher next close. Separate and recalibrated probabilities are experimental comparisons. A rise can happen before the opening price and may fall short of trading costs.'
   };
   $('sixMethod').textContent=methods[order];
   $('sixFifthLabel').hidden=order!=='rise';
   $('sixCount').textContent=rows.length?'Showing '+Math.min(rows.length,limit)+' of '+rows.length+' companies. Select a symbol to inspect the estimates.':'No matches. Try clearing the filters.';
   const columns={
    v6:['V6 paper check','Cost','Model net','Model gain / loss','Profit chance','20-day move'],
    net:['Sector model net','V6 net','Sector','Sector move','Stock minus sector','V6 paper check'],
    rise:['Chart rise','Separate rise','Recalibrated','Sector','Sector move','20-day move']
   };
   $('sixRows').innerHTML=rows.length?table(['Company',...columns[order]],rows.slice(0,limit).map(a=>{
    const b=a.study;
    const cells=order==='net'?[ret(b?.net),ret(a.p?.net),esc(a.sector),ret(b?.sector),ret(b?.relative),a.status]:
     order==='rise'?[pct(a.chart),pct(b?.rise),pct(b?.adjusted),esc(a.sector),ret(b?.sector),ret(a.p?.momentum)]:
     [a.status,rs(a.cost),ret(a.p?.net),priceTag(a.gain),pct(a.p?.prob),ret(a.p?.momentum)];
    return ['<button class="tickerLink" data-six="'+esc(a.s)+'">'+esc(a.s)+' ›</button>',...cells]
   })):'';
   $('sixMore').hidden=rows.length<=limit
  }
  function detail(s){
   const a=plan.rows.find(x=>x.s===s),ctx=a.c;
   $('detailName').textContent=s+' · '+a.status;
   $('detailValues').innerHTML='<p>'+esc(a.name)+' · '+esc(a.sector)+'</p>'+note(esc(a.reason))+
   (a.p?line('Last close',rs(a.price))+line('Cost for 100 shares',rs(a.cost))+line('Break-even sale price',rs(a.breakEven))+line('Model gain / loss',priceTag(a.gain))+line('Loss if price falls 10%',priceTag(-a.loss))+line('Your loss allowance',rs(plan.allowance))+
   '<p>These figures use the last close as a purchase estimate. Recheck at the next open. A larger drop can lose more. The practice exit is 20 sessions after entry.</p>':'')+
   (a.study?'<h3>Experimental comparison · '+day(study.asof)+'</h3>'+line('Sector model net over 20 sessions',ret(a.study.net))+line('Sector median move',ret(a.study.sector))+line('Stock minus sector',ret(a.study.relative))+line('Next-close rise · chart / separate / recalibrated',[a.chart,a.study.rise,a.study.adjusted].map(x=>pct(x)).join(' / '))+'<p>Only V6 controls the practice check above.</p>':'')+
   '<h3>Company context · '+day(v.context?.asof)+'</h3>'+line('Sector score out of 100',fmt(a.quality,1))+line('Filing date',day(ctx?.fund?.date))+
   (ctx?.fund?.reason?empty(ctx.fund.reason):'')+Object.entries(ctx?.fund?.metrics||{}).map(([k,x])=>line(esc(k),typeof x==='number'?fmt(x):esc(x))).join('')+
   '<h3>Recent notices</h3>'+(ctx?.events?.map(e=>'<p><small>'+day(e.date)+' · '+esc(e.category)+'</small><br>'+(e.url?.startsWith('https://')?'<a rel="noopener noreferrer" target="_blank" href="'+esc(e.url)+'">'+esc(e.title)+'</a>':esc(e.title))+'</p>').join('')||empty('No matching notice in this snapshot. Coverage is incomplete.'))+
   '<p class="muted">These dated notices and sector comparisons are separate from the price model. They may be older than the latest close.</p>';
   $('toChart').onclick=()=>{$('detailPlan').close();outlook=20;changeSymbol(s);location.hash='analysis'};
   $('detailPlan').showModal()
  }
  function calculate(){
   try{
    plan=assessSix(T,v,+$('sixCash').value,+$('sixReserve').value,+$('sixRisk').value);
    for(const a of plan.rows){a.study=study.predictions[a.s];a.chart=F.experimental[T.end][a.s]?.[2]}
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
  $('sixOrder').onchange=$('sixFifth').onchange=$('sixIndustry').onchange=()=>{limit=10;render()};
  $('sixRows').onclick=e=>{const b=e.target.closest('[data-six]');if(b)detail(b.dataset.six)};
  $('sixCsv').onclick=()=>csv('NEPSE-V6-'+T.end+'.csv',[['date','model','symbol','check','cost_100','net_fraction','profit_probability','estimated_gain','break_even','loss_at_minus_10','reason','sector','sector_move_20','relative_move_20','sector_model_net','chart_rise','separate_rise','recalibrated_rise','market_state','forecast_daily_rms_20'],...filtered().map(a=>[T.end,v.model,a.s,a.status,a.cost,a.p?.net,a.p?.prob,a.gain,a.breakEven,a.loss,a.reason,a.sector,a.study?.sector,a.study?.relative,a.study?.net,a.chart,a.study?.rise,a.study?.adjusted,study.risk.state,study.risk.forecast])]);
  function openCompany(symbol){
   old=false;
   $('sixIndustry').value='';
   $('sixFifth').checked=false;
   $('sixOrder').value='v6';
   $('sixSearch').value=symbol;
   limit=10;
   if(plan)render();
   location.hash='planner';
  }
  return {show,check,openCompany}
 })();
 window.Six=SixUI;
}
