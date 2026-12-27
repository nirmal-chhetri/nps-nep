'use strict';
let outlook=5;
const ret=r=>Number.isFinite(r)?signed(r*100,2,'%'):'—';
const rangeLabel=(a,format)=>a.map(format).join(' to ');
const horizonNames={3:'3 sessions',5:'5 sessions',10:'10 sessions'};
const ruleNames={net3:'Net · 3 days',net5:'Net · 5 days',net10:'Net · 10 days',rank:'Top 10% · 5 days',matched:'Direction · 5 days',turn:'Direction · reversal',hold:'Buy once and hold',stress:'Net · 5 days at 0.5% slippage'};
const priceTag=v=>!Number.isFinite(v)?'—':(v<0?'−':'')+'Rs '+fmt(Math.abs(v));
const chartInputs={
 relative:'Return vs sector',sector:'Sector momentum',volume:'Relative volume',
 prior_volume:'Prior 20-day volume',vol:'Volatility',downside:'Downside risk',
 cost:'Flat-trade cost',cmf:'Chaikin money flow',vwap_gap:'Close vs VWAP',
 signed_volume:'Signed volume',volume_trend:'Volume trend',drawdown:'Drawdown',
 range_ratio:'Range expansion',daily_return:'Daily return',opening_gap:'Opening gap',
 stochastic:'Stochastic %K'
};
function twentyDayCard(x){
 const p=x.active?research6.predictions[ticker]:null;
 $('timeframe').textContent='V6 · 20 sessions after entry';
 $('viewTitle').textContent=!p?'No estimate':completedSince()||laterSession?'Past estimate':'After costs';
 $('try').textContent='Open V6 planner →';
 $('chance').innerHTML=p?netPair(p.prob,p.net):empty('This model needs 21 linked daily bars ending on the latest market date.');
 if(!p){$('answer').textContent='';return}
 const drivers=Object.entries(research6.drivers[ticker]||{});
 $('answer').innerHTML='<h3>What moved the estimate?</h3>'+
  drivers.map(([key,effect])=>line(chartInputs[key],signed(effect*100,2,' pp'))).join('')+
  '<p>Largest changes to estimated net return, in percentage points, compared with average peer ranks. Other inputs and costs also count.</p>'+
  '<p class="basis">100 shares at the next open, sold 20 sessions later. Assumes both fills. In historical tests only '+fmt(research6.report.profit_calls,0)+' of '+fmt(research6.report.scored,0)+' forecasts reached 50%. The top tenth averaged '+ret(research6.report.top.net)+' after costs.</p>';
}
function netPair(prob,estimate){
 return '<div class="netPair"><div><span>Chance of profit</span><strong>'+pct(prob)+'</strong></div><div><span>Est. net return</span><strong class="'+tone(estimate)+'">'+ret(estimate)+'</strong></div></div>';
}
function forecastCard(x){
 window.showAdviser();
 $('foreDate').textContent=day(T.end);
 switchGroup('outlooks',outlook);
 $('simulateNow').hidden=outlook===20;
 if(outlook===20){twentyDayCard(x);return}
 if(!outlook){nextCloseCard(x);return}
 const p=Policy.quote(N,T.end,ticker,outlook),old=completedSince()||!!laterSession;
 const candidate=Policy.eligible(p);
 $('timeframe').textContent=outlook+' trading days after entry';
 $('viewTitle').textContent=!p?'No estimate':old?'Past estimate':candidate?'Test a practice buy':'Wait';
 $('chance').innerHTML=p?netPair(p[0],p[1]):empty(x.active?'The model needs 21 consecutive, comparable closes.':'No recent close for this company.');
 const why=!p?'A missing or interrupted price history can make the comparison unreliable.':p[1]<=0?'The model expects no profit after costs.':p[0]<.55?'The chance of profit falls below the 55% practice rule.':'Both the estimated return and the chance of profit pass the practice rule.';
 const what=!p||old?'Check again after the next verified close.':candidate?'The replay tries to buy 10 shares at the next open and sell '+outlook+' trading days later.':'Skip this practice buy and check again after the next close.';
 $('answer').innerHTML='<h3>'+why+'</h3><p>'+what+'</p>'+(p?'<p class="basis">For 10 shares bought at the next open and held for '+outlook+' sessions. Both trades must fill. Includes simulated costs.</p>':'');
 $('try').textContent='Try '+ticker+' in sandbox →';
}
group('outlooks',v=>{outlook=+v;forecastCard(data(ticker))});
function panel(title,inside){
 return '<details class="subsheet"><summary>'+title+'</summary>'+inside+'</details>'
}
function netDetail(s){
 const rank=Policy.ranked(N,T.end,s);
 const rows=Policy.horizons.map(h=>{
  const [chance,estimate]=Policy.quote(N,T.end,s,h)||[];
  const r=A.bySymbol[s]?.['net'+h];
  return [h+' days',pct(chance),ret(estimate),r?.closed??'—',r?priceTag(r.pnl):'—']
 });
 return '<details class="sheet"><summary>After-cost estimates · '+esc(s)+'</summary><p>Each forecast assumes 10 shares at the next opening price. Trading days count from the buy to the scheduled opening sale. The first two columns show estimates from the last close. The last two show each rule’s full historical replay with Rs 100,000.</p>'+
 table(['Holding time','Profit chance','Mean return','Closed trades','Replay profit / loss'],rows)+
 (rank?'<p>Five-session return rank at '+day(T.end)+' · '+rank.rank+' of '+rank.count+'. A high rank can still mean an expected loss.</p>':'')+
 '<p>The net model uses 39 inputs. It adds the estimated two-sided cost of a flat trade to the price, index, volume and sector signals. The profit probability combines past frequencies, logistic regression and boosted trees. The mean return uses historical returns, ridge regression and boosted trees. Each model is fitted separately for each holding period.</p></details>'
}
function historyPanel(){
 const a=V.archive,v=V.evaluation,last=a.latest;
 const rows=['direction','3','5','10'].map(h=>{
  const z=v.scores[h];
  return [h==='direction'?'Next close':h+' sessions',z.issued,z.pending,z.scored,z.issued-z.pending-z.scored,z.dates,fmt(z.brier,5),h==='direction'?pct(z.accuracy):ret(z.mean)]
 });
 return '<h2 class="subhead">Forecasts saved before the outcome</h2>'+
 (last?'<p>Latest record · '+esc(last.issued_at.slice(0,16).replace('T',' '))+' NPT · '+esc(last.status.replaceAll('_',' '))+' · '+esc(last.experimental_count)+' companies. '+a.on_time+' original dates met the local deadline. '+a.revisions+' revisions, '+a.late+' late and '+a.unverified+' unverified records are excluded.</p>':empty('No dated original forecast has been recorded.'))+
 (v.scores.direction.scored===0?note('Waiting for later trading days. Historical replays do not count toward this score.'):'')+
 table(['Target','Issued','Pending','Scored','Skipped','Dates','Brier loss','Accuracy or return'],rows)+
 '<p>The last column shows next-close accuracy or mean hypothetical net return by horizon. Each date gets equal weight. First records are saved with a linked hash and a local issue time. The archive can detect changes to the records it retains. It has no independent timestamp certification. Later forecasts count only if saved before the deadline. Updates depend on the server being in use and receiving a verified daily file.</p>'+
 (last?'<p class="recordID">Model '+esc(last.model_version)+' · Record '+esc(last.record_sha256)+'</p>':'')
}
function testPanels(){
 const primary=A.models.net5,control=A.models.matched;
 const label=primary.fills?'The five-day rule averaged <b>'+priceTag(primary.mean)+'</b> per account after costs.':'<b>The five-day rule made no trades.</b> Cash stayed unchanged. There is no evidence from this replay that the rule can trade profitably.';
 const rows=Policy.roles.map(k=>{
  const q=A.models[k],a=[ruleNames[k],q.active,q.closed,q.wins,q.open,q.warnings,q.missed,pct(q.exposure),priceTag(q.charges),priceTag(q.mean)];
  a.feature=k==='net5';return a
 });
 $('moneyTest').innerHTML='<h2>Did the rules make money?</h2><p>'+label+' The older 55% direction rule averaged '+priceTag(A.models.turn.mean)+' under the same settlement and volume checks.</p>'+
 '<p>'+day(A.start)+' to '+day(A.asof)+' · '+A.accounts+' independent accounts with Rs 100,000 each and ten shares per buy. Cash earned Rs 0. Mean results include accounts that stayed in cash.</p>'+
 table(['Practice rule','Active','Closed trades','Profitable','Open','Warnings','Missed orders','Time invested','Mean fees + tax','Mean profit / loss'],rows)+
 panel('Rules, costs and uncertainty',
 '<p>Net rules require a positive estimated return and at least a 55% chance of profit. At the next opening price the simulation attempts to buy ten shares. It tries to sell at the open 3, 5 or 10 trading days later. Five was the main test chosen in advance. The stress row increases slippage per side from 0.2% to 0.5%. A rule that never trades has no slippage.</p>'+
 '<p>Direction buys at 55% up and exits after five sessions or at 55% down, depending on the row. Buy once tries at first eligibility. Top 10% tests the highest ranked five-day mean returns even when negative. We added it after seeing the initial results. These rules have different exposure. Missed orders include blocked, unaffordable and cancelled orders.</p>'+
 '<p>Checks use completed daily bars. Ten shares need at least 1,000 shares of total daily volume and more than one price on each fill date. A missing record can cancel an order. A possible reference change can freeze a position at its last comparable price. Open holdings include no future sale costs. The replay counts two later market sessions for settlement. These checks cannot confirm fills at the open.</p>'+
 '<p>Mean five-day profit or loss minus cash · '+priceTag(primary.mean)+' (95% range '+rangeLabel(A.intervals.cash,priceTag)+'). Minus the five-day direction rule · '+priceTag(primary.mean-control.mean)+' (95% range '+rangeLabel(A.intervals.matched,priceTag)+'). We resampled changes in account value in blocks of ten dates 3,000 times. These exploratory ranges only describe the observed dates and exposures.</p>');
 const netRows=Policy.horizons.map(h=>{
  const r=N.report[h];
  return [h+' days',r.dates,fmt(r.scored,0),fmt(r.excluded,0),fmt(r.pending,0),pct(r.positive_rate),ret(r.mean_return),fmt(r.model.brier,5),fmt(r.base.brier,5)]
 });
 const diagnostics=Policy.horizons.map(h=>{
  const r=N.report[h];
  return [h+' days',pct(r.model.mean_probability),pct(r.positive_rate),pct(r.model.mae,2),pct(r.base.mae,2),rangeLabel(r.comparison.brier.interval,v=>signed(v,5))]
 });
 $('forecastTests').innerHTML='<h2 class="subhead">How accurate were the profit estimates?</h2><p>These are separate hypothetical trades at every eligible date. They overlap. The results describe individual forecasts and cannot be added up as account returns.</p>'+
 table(['Horizon','Dates','Scored','Excluded','Pending','Profitable','Mean net return','Brier loss','Baseline loss'],netRows)+
 panel('How to read the numbers', '<p>A lower Brier loss means the forecast probabilities were closer to the outcomes. The baseline uses past profit frequencies. The final days without a known exit are pending. Gaps, possible reference changes, single-price fills and thin volume can exclude a completed window. The return error is the mean absolute gap between the estimate and outcome in percentage points.</p>'+
 table(['Horizon','Predicted profit','Observed profit','Return error','Base error','95% range of Brier improvement'],diagnostics)+
 '<p>Only outcomes fully observable at each training cutoff entered the fit. Each origin date has the same weight. We resampled 20-date blocks 3,000 times. An interval that includes zero leaves the direction of improvement uncertain. Results are exploratory and conditional on the simulated orders being possible.</p>')+historyPanel()+'<h2 class="subhead">Next-close direction</h2>';
}
$('models').ontoggle=()=>{if($('models').open&&!$('moneyTest').innerHTML)testPanels()};
