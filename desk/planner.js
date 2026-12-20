'use strict';
const Planner=(()=>{
 const v=research5,t=v.tape,percent=x=>pct(x,1);
 let result=null,settings=null,limit=10;
 const order=()=>{const key=$('orderPlan').value,term=$('findPlan').value.toLowerCase().trim();
 const score=r=>key==='up'?r.pred?.direction?.[2]:r[key];
 return result.rows.filter(r=>(r.s+' '+t.firms[r.s].name).toLowerCase().includes(term)).sort((a,b)=>(score(b)??-Infinity)-(score(a)??-Infinity)||a.s.localeCompare(b.s))};
 const trigger=s=>'<button class="tickerLink" data-plan="'+esc(s)+'">'+esc(s)+' ›</button>';
 function compare(){
  if(!result)return;
  const rows=order();
  $('planTable').innerHTML=table(['Company','Verdict','Up','Flat','Down','Profit chance','Est. net %','Est. profit / loss','Test shares','Sector score','ML rank'],rows.slice(0,limit).map(r=>[trigger(r.s),'<b class="'+(r.verdict==='Avoid'?'down':r.verdict==='Paper buy'?'up':'')+'">'+r.verdict+'</b>',...[2,1,0].map(i=>percent(r.pred?.direction?.[i])),percent(r.prob),'<span class="'+tone(r.net)+'">'+ret(r.net)+'</span>',priceTag(r.gain),fmt(r.qty,0),fmt(r.quality,0),fmt(r.rank,0)]));
  $('morePlan').hidden=limit>=rows.length;$('planCount').textContent=Math.min(limit,rows.length)+' of '+rows.length+' shares · Tap a symbol for details.'
 }
 function show(s){
  const r=result.rows.find(z=>z.s===s),p=r.pred,f=v.fund.firms[s];
  $('detailName').textContent=s+' · '+r.verdict;
  $('detailValues').innerHTML='<p>'+esc(t.firms[s].name)+' · '+esc(r.sector)+'</p>'+note(r.reason)+line('Last close',rs(r.price))+
   line('Up / flat / down',[2,1,0].map(i=>percent(p?.direction?.[i])).join(' / '))+
   line('Test quantity',fmt(r.qty,0))+line(r.holding?'Sale proceeds now':'Estimated purchase cost',priceTag(r.cost))+
   line(r.holding?'Gain vs selling now':'Expected profit after costs',priceTag(r.gain))+line('Chance of a net gain',percent(r.prob))+
   line('Weak / strong scenario',priceTag(r.low)+' / '+priceTag(r.high))+
   (p?.returns?.length?line('Illustrative exit prices',rs(r.price*(1+p.returns[5]))+' – '+rs(r.price*(1+p.returns[45])))+'<p>'+fmt(p.n,0)+' overlapping historical examples. The 10th and 90th percentiles are scenarios. Losses can be larger.</p>':'')+
   '<p>Recheck after the next filing, a price adjustment or a major change in market conditions. The planned exit is '+settings.h+' sessions after entry.</p>'+
   '<h3 class="subhead">Financial comparison</h3>'+line('Sector score out of 100',fmt(r.quality,1))+line('Filing date',esc(f?.date||'Unavailable'))+
   Object.entries(f?.metrics||{}).map(([k,x])=>line(esc(k),typeof x==='number'?fmt(x):esc(x??'—'))).join('')+
   '<p>'+esc(f?.reason||(f?.score!=null?'Compared with '+f.peers+' sector peers including this company.':'No sector comparison available.'))+'</p>';
  $('toChart').onclick=()=>{$('detailPlan').close();if(T.firms[s]){ticker=s;expanded=null;clearTicket()}location.hash='analysis'};
  $('detailPlan').showModal()
 }
 function simulate(){
  try{
   const holdings={};
   for(const row of $('positionsInput').value.split(/\n/).filter(s=>s.trim())){
    const [s,q,b,...extra]=row.trim().toUpperCase().split(/[,\s]+/);
    if(holdings[s]||extra.length||!Number.isSafeInteger(+q)||+q<10||+q%10||+q>1e7||!Number.isFinite(+b)||+b<=0)throw Error('Enter each symbol once with a multiple of ten shares and a positive cost.');
    holdings[s]={qty:+q,basis:+b}
   }
   settings={cash:+$('capital').value,reserve:+$('reserve').value,h:+$('horizon').value,risk:+$('riskLimit').value,holdings,slip:+$('slippage').value};
   result=Portfolio.plan(t,v,settings);
   const a=result.selected,owned=result.rows.filter(r=>r.holding);
   $('allocation').innerHTML='<div class="row"><h2>'+(a.length?'Test '+a.length+' paper positions':'Wait · Keep the cash available')+'</h2><span class="symbol">'+result.regime+' market · '+ret(result.trend)+'</span></div>'+
   '<div class="balances">'+[['New purchases',result.spent],['Cash left',result.cash],['Mean gain after costs',result.gain],['Weak scenario',result.low]].map(([k,b])=>'<div><span class="muted">'+k+'</span><div class="balance">'+priceTag(b)+'</div></div>').join('')+'</div>'+
   (a.length?table(['Paper buy','Shares','Spend','Est. gain','Downside scenario'],a.map(r=>[trigger(r.s),r.qty,rs(r.cost),priceTag(r.gain),priceTag(r.low)])):'<p>No shares passed all the filters for this budget and horizon. You can still compare individual scenarios below.</p>')+
   (owned.length?'<h3 class="subhead">Existing positions</h3>'+table(['Holding','Review','Gain vs selling now','Why'],owned.map(r=>[trigger(r.s),r.verdict,priceTag(r.gain),esc(r.reason)])):'')+
   '<p><b>Research only.</b> Direction probabilities underperformed the historical baseline at every horizon. '+(settings.h===240?'Only 46.65% of mature one-year trades passed data checks. ':'')+'The weak scenario adds individual downside estimates. It is not a loss limit. Existing positions are excluded from new purchase totals.</p>';
   $('compareNote').textContent=settings.h+' sessions · Test sizes show what fits the budget. Only paper buys above count toward the plan. Figures for holdings compare keeping shares with selling now.';
   $('planOutput').hidden=true;$('planError').textContent='';limit=10;compare();$('planOutput').hidden=false;
  }catch(e){$('planOutput').hidden=true;$('planError').textContent=e.message}
 }
 function science(){
  $('planScience').innerHTML='<h2>What the planner tests</h2><p>Up, flat and down compare daily closes. Net estimates use 51 equally weighted historical scenarios for the next open through the planned exit open. The last close stands in for the unknown entry price. The grouping uses index trend, market-relative momentum and volatility. The model excludes dividends, unresolved adjustments and unusable opening bars. Long windows overlap and the company directory can omit delisted shares.</p>'+
  '<p>After your reserve, each new position gets at most one fifth of available funds and one fifth of the downside budget. Size is capped at 1% of median daily volume, in groups of ten. We allow one company per sector. New positions require positive average return, 55% profit chance, a sector score of at least 50 and a 20-session NEPSE change of at least −3%. Above +3% counts as rising. These are experimental design choices. The combined allocation has no independent performance record.</p>'+
  '<p>All estimates include both sides of the trade, tiered commission, transfer fees, slippage and 10% assumed tax on positive gross gains. Actual fills, settlement, taxes and losses can differ. Historical trade results below assume ten shares. Direction baselines use pooled historical frequencies.</p>'+
  table(['Sessions','Scored','Accuracy','Baseline','Brier loss','Baseline loss','Mean net'],Object.entries(v.long.report).map(([k,z])=>[k,fmt(z.scored,0),percent(z.accuracy),percent(z.baseline),fmt(z.brier,4),fmt(z.base_brier,4),ret(z.net_mean)]))+
  '<h3 class="subhead">20-session ranking experiment</h3><p>Six separate historical dates. Each rule tests its top tenth after a Rs 1 million turnover screen. Returns average resolved ten-share trades within dates, then dates equally. The ML percentile combines LightGBM and CatBoost. Use it for comparison only. Exclusions and limited dates make the result uncertain.</p>'+
  table(['Ranking','Tested','Resolved','Mean net'],Object.entries(v.rank.models).map(([k,ds])=>[k,ds.reduce((a,d)=>a+d.selected,0),ds.reduce((a,d)=>a+d.resolved,0),ret(ds.reduce((a,d)=>a+d.mean,0)/ds.length)]))+
  '<h3 class="subhead">Nepal Rastra Bank</h3><p>Published economic context only. Sector comparisons use available filings. The kit explains score coverage and limitations.</p>'+
  table(['Indicator','Value','Period','Released'],v.macro.indicators.map(z=>[esc(z.label),esc(z.value)+' '+esc(z.unit),esc(z.period),'<a href="'+esc(z.source)+'" target="_blank" rel="noopener">'+esc(z.date)+'</a>']))
 }
 $('planForm').onsubmit=e=>{e.preventDefault();simulate()};
 for(const id of ['capital','reserve','riskLimit','horizon','slippage','positionsInput'])$(id).oninput=()=>{$('planOutput').hidden=true;$('planError').textContent='Use Simulate plan to update the results.'};
 $('morePlan').onclick=()=>{limit+=30;compare()};
 $('findPlan').oninput=$('orderPlan').onchange=()=>{limit=10;compare()};
 $('planOutput').onclick=e=>{const b=e.target.closest('[data-plan]');if(b)show(b.dataset.plan)};
 $('savePlan').onclick=()=>csv('NEPSE-paper-'+t.end+'.csv',[['snapshot','sessions','symbol','verdict','quantity','cost_or_sale','up','flat','down','profit_probability','net_fraction','mean_NPR','weak_NPR','strong_NPR','reason'],...order().map(r=>[t.end,settings.h,r.s,r.verdict,r.qty,r.cost,r.pred?.direction?.[2],r.pred?.direction?.[1],r.pred?.direction?.[0],r.prob,r.net,r.gain,r.low,r.high,r.reason])]);
 $('planDate').textContent='Fixed research snapshot · '+day(t.end);
 return ()=>{if(!result){science();simulate()}}
})();
