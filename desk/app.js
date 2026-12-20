'use strict';
const $=id=>document.getElementById(id),esc=v=>String(v).replace(/[&<>"']/g,t=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[t]));
const {tape:T,samples}=JSON.parse($('bundle').textContent);
const fmt=(v,d=2)=>Number.isFinite(v)?(Math.round(v*1e9)/1e9).toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d}):'—';
const short=v=>!Number.isFinite(v)?'—':v>=1e9?fmt(v/1e9,2)+'B':v>=1e6?fmt(v/1e6,2)+'M':v>=1000?fmt(v/1000,1)+'K':fmt(v,0);
const percent=(v,unit='%')=>v==null?'—':(v>0?'+':'')+fmt(v)+unit;
const tone=v=>v>0?'up':v<0?'down':'',change=v=>'<b class="'+tone(v)+'">'+percent(v)+'</b>';
const metrics=rows=>rows.map(([l,v])=>'<div>'+l+'<b>'+v+'</b></div>').join('');
const line=(l,v)=>'<div class="line"><span>'+l+'</span><b>'+v+'</b></div>';
const table=(head,rows)=>'<div class="scroller"><table><thead><tr>'+head.map(c=>'<th>'+c+'</th>').join('')+'</tr></thead><tbody>'+rows.map(row=>'<tr>'+row.map(c=>'<td>'+c+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
const empty=t=>'<div class="empty">'+t+'</div>';
const getNumber=id=>$(id).valueAsNumber;
const nptDate=(d=Date.now())=>new Date(d+20700000).toISOString().slice(0,10);
const stale=()=>Date.now()-Date.parse(T.end+'T15:00:00+05:45')>72*3600000;
function file(name,rows){
 const a=document.createElement('a'),q=x=>{let str=x??'';if(typeof str==='string'&&/^[=+@\-\t\r]/.test(str))str="'"+str;return '"'+String(str).replaceAll('"','""')+'"'};
 a.href=URL.createObjectURL(new Blob([rows.map(row=>row.map(q).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}));
 a.download=name;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}
const all=Object.entries(T.firms).map(([s,f])=>Engine.calc(s,f,T)), bySymbol=new Map(all.map(x=>[x.s,x]));
const symbols=all.slice().sort((a,b)=>a.s.localeCompare(b.s)),ranked=all.filter(x=>x.ok).sort((a,b)=>b.mom-a.mom||a.s.localeCompare(b.s));
let selected=bySymbol.get('ADBL')||all.find(x=>x.active),days=60,page=0,filtered=[];
const index=T.index.at(-1);
$('marketInfo').innerHTML='NEPSE <b>'+fmt(index)+'</b>'+change((index/T.index.at(-2)-1)*100)+'<span>Daily close · '+T.end+' &nbsp; / &nbsp; '+T.audit.quoted+' of '+all.length+' shares</span>';
for(const k of ['filterSector','sectorPlan'])for(const sect of [...new Set(all.map(x=>x.sector))].sort())$(k).add(new Option(sect,sect));
for(const x of symbols)$('owned').add(new Option(x.s+' · '+x.name,x.s));
$('owned').value=selected.s;
function gotoSymbol(s){
 if(!bySymbol.has(s))return;
 selected=bySymbol.get(s);
 $('verdict').querySelector('details')?.removeAttribute('open');
 $('matches').hidden=true;$('find').value='';
 if(!$('qty').value&&!$('basis').value)$('owned').value=s;
 if(location.hash==='#charts'){showChart();window.scrollTo(0,0)}else location.hash='charts';
}
const button=x=>'<button class="link" data-firm="'+esc(x.s)+'">'+esc(x.s)+'</button>';
document.addEventListener('click',e=>{
 const b=e.target.closest('[data-firm]');
 if(b)gotoSymbol(b.dataset.firm);
 if(!e.target.closest('#lookupBox'))$('matches').hidden=true;
});
function lookup(){
 const q=$('find').value.trim().toLowerCase();
 const hits=symbols.filter(x=>(x.s+' '+x.name).toLowerCase().includes(q)).sort((a,b)=>Number(b.s.toLowerCase().startsWith(q))-Number(a.s.toLowerCase().startsWith(q))).slice(0,9);
 $('matches').innerHTML=hits.map(x=>'<button data-firm="'+esc(x.s)+'">'+esc(x.s)+'<small>'+esc(x.name)+'</small></button>').join('')||empty('No matching symbol.');
 $('matches').hidden=false;
}
$('find').oninput=$('find').onfocus=lookup;
$('find').onkeydown=e=>{if(e.key==='Enter')$('matches').querySelector('button')?.click();if(e.key==='Escape')$('matches').hidden=true};
function quoteLine(){
 const x=selected;
 const q=x.tick,age=q?(Date.now()-q.time)/1000:Infinity;
 $('quoteLine').textContent=q&&age<90?'Relay quote NPR '+fmt(q.price)+' · '+q.t+' · Unverified relay':x.quote[0]?'Delayed LTP '+fmt(x.quote[0])+' · '+x.quote[1].replace('T',' ')+' NPT* · YONEPSE':'No dated quote available';
 if(!x.active)$('quoteLine').textContent+=' · Older chart, screen disabled';
}
const read=(label,t)=>'<div class="read"><h3>'+label+'</h3><p>'+t+'</p></div>';
function showChart(){
 const x=selected,b=x.b;
 const detailsOpen=$('verdict').querySelector('details')?.open;
 $('verdict').innerHTML=verdict(x);
 if(detailsOpen)$('verdict').querySelector('details').open=true;
 $('tryPractice').onclick=()=>{$('pool').value=x.ok&&x.active&&!stale()?'chosen':'screen';$('sectorPlan').value=''};
 $('sector').textContent=x.sector+'  /  NEPSE';
 $('company').innerHTML=esc(x.s)+'<small>'+esc(x.name)+'</small>';
 $('price').innerHTML='<em>NPR</em><b>'+fmt(b?.c)+'</b>'+change(b?.m)+'<em>Close · '+(x.last||'missing')+'</em>';
 $('analogs').innerHTML=b?describeHistory(x):'';
 $('badge').innerHTML='<span class="tag '+(x.ok?'good':'')+'">'+x.reason+'</span>';
 quoteLine();
 if(!b){for(const id of ['viz','ohlc','filing','interpret','measures','barNote'])$(id).textContent='Insufficient data';return}
 const trend=b.s50==null?'Only '+b.n+' consecutive comparable bars. A 50-day trend needs more history.':(b.s20>b.s50?'The 20-day average is above the 50-day average.':b.s20===b.s50?'The two averages are equal.':'The 20-day average is below the 50-day average.')+' The close is '+fmt(Math.abs((b.c/b.s50-1)*100))+'% '+(b.c>=b.s50?'above':'below')+' the 50-day average.';
 const rel=x.perf==null?'No comparable 20-session return.':'Over 20 sessions the share moved '+percent(x.mom)+', '+fmt(Math.abs(x.perf))+' percentage points '+(x.perf>=0?'ahead of':'behind')+' NEPSE.';
 const pulse=b.rsi==null?'RSI needs 15 linked closes.':'RSI is '+fmt(b.rsi,1)+(b.rsi>=70?', in the upper range.':b.rsi<=30?', in the lower range.':', between 30 and 70.');
 const vol=x.ratio==null?'':' Volume is '+fmt(x.ratio)+'× the previous 20-session mean.';
 $('interpret').innerHTML=(x.active?'':empty('Archive only. This symbol did not trade in the latest available sample.'))+
 read('Trend',trend)+read('Relative performance',rel)+read('Momentum and volume',pulse+vol)+read('Price range',x.roof==null?'No continuous 20-session range.':(b.c>x.roof?'Close above':b.c<x.floor?'Close below':'Close within')+' the prior range of NPR '+fmt(x.floor)+' to '+fmt(x.roof)+'. Average true range is NPR '+fmt(b.atr)+'.');
 $('measures').innerHTML=metrics([['Prior 20 low',fmt(x.floor)],['Prior 20 high',fmt(x.roof)],['RSI · 14',fmt(b.rsi)],['ATR · 14',fmt(b.atr)],['MA · 20',fmt(b.s20)],['MA · 50',fmt(b.s50)],['MA · 200',fmt(b.s200)],['Avg. turnover · 20',short(x.adv)],['MACD · 12, 26',fmt(b.macd)],['Signal · 9',fmt(b.sig)],['Lower band · 20',fmt(b.lower)],['Upper band · 20',fmt(b.upper)]]);
 const r=x.report;
 $('filing').innerHTML=r?'<p>'+esc(r.period)+' · FY '+esc(r.fy)+'<br>Filed '+esc(r.filed)+'</p>'+line('EPS · NPR',fmt(r.eps))+line('Book value / share',fmt(r.book))+line('Reported P/E',fmt(r.pe))+line('Profit · NPR',short(r.profit))+'<p class="small">Latest dated submission in the source. P/E is from the filing. Check for revisions and newer results.</p>':empty('No dated filing found.');
 document.querySelectorAll('#periods button').forEach(b=>{b.classList.toggle('active',+b.dataset.n===days);b.setAttribute('aria-pressed',String(+b.dataset.n===days))});
 paint(x,days);
}
$('periods').onclick=e=>{if(e.target.dataset.n){days=+e.target.dataset.n;showChart()}};
for(const id of ['avg','bb','levels','lower'])$(id).onchange=showChart;
new ResizeObserver(()=>{if(!$('charts').hidden)paint(selected,days)}).observe($('viz'));
$('csv').onclick=()=>file(selected.s+'-daily.csv',[['date','open','high','low','close','volume','NPR_turnover','change_pct','linked_bars','sma20','sma50','rsi14','atr14','macd','signal','upper','lower'],...selected.bars.map(b=>[T.cal[b.day],b.o,b.h,b.l,b.c,b.v,b.t,b.m,b.n,b.s20,b.s50,b.rsi,b.atr,b.macd,b.sig,b.upper,b.lower])]);
function scan(){
 const u=$('universe').value,k=$('sorting').value,q=$('contains').value.trim().toLowerCase(),s=$('filterSector').value;
 const score=x=>(k==='rsi'?x.b?.rsi:x[k])??-Infinity;
 filtered=symbols.filter(x=>(!s||x.sector===s)&&(x.s+' '+x.name).toLowerCase().includes(q)&&(u==='all'||u==='active'&&x.active||u==='new'&&x.active&&x.bars.length<60||u==='ok'&&x.ok));
 if(k!=='symbol')filtered.sort((a,b)=>score(b)-score(a)||a.s.localeCompare(b.s));
 const start=12*page,part=filtered.slice(start,start+12);
 $('scanTitle').textContent=filtered.length+' matches · '+T.end;
 $('scan').innerHTML=part.length?table(['Company','Close (NPR)','Delayed LTP*','Day','20 sessions','vs NEPSE','Vol. ratio','RSI 14','NPR turnover · 20','Status'],part.map(x=>[button(x)+'<small>'+esc(x.name)+'</small>',fmt(x.b?.c)+'<small>'+esc(x.last||'')+'</small>',fmt(x.quote[0])+'<small>'+esc(x.quote[1]?.replace('T',' ')||'')+'</small>',change(x.b?.m),change(x.mom),percent(x.perf,' pp'),x.ratio==null?'—':fmt(x.ratio)+'×',fmt(x.b?.rsi,1),short(x.adv),x.reason])):empty('No shares meet these criteria.');
 $('pageText').textContent=part.length?(start+1)+'–'+(start+part.length)+' of '+filtered.length:'No matches';
 $('back').disabled=!page;$('forward').disabled=start+part.length>=filtered.length;
}
for(const id of ['universe','sorting','filterSector','contains'])$(id).oninput=()=>{page=0;scan()};
$('back').onclick=()=>{page--;scan()};$('forward').onclick=()=>{page++;scan()};
$('scanCsv').onclick=()=>file('nepse-'+T.end+'.csv',[['ticker','name','sector','date','close','20d_pct','excess_pp','volume_ratio','rsi14','average_turnover_20','status'],...filtered.map(x=>[x.s,x.name,x.sector,x.last,x.b?.c,x.mom,x.perf,x.ratio,x.b?.rsi,x.adv,x.reason])]);
$('testSelected').onclick=()=>{$('pool').value='chosen';$('sectorPlan').value=''};
function planner(){
 $('exportPlan').hidden=true;
 const cash=getNumber('budget'),hold=getNumber('reserve'),risk=getNumber('risk')/100,cap=getNumber('cap')/100,slip=getNumber('slip')/100,tax=+($('tax').value)/100;
 const only=$('pool').value==='chosen',sector=$('sectorPlan').value,horizon=getNumber('horizon');
 const values=(id)=>[...$(id).querySelectorAll('input')].every(t=>t.validity.valid);
 const candidates=(only?[selected]:ranked).filter(x=>!sector||x.sector===sector);
 $('pool').options[1].textContent=selected.s+' only';
 try{
  if(!values('prefs')||!Number.isInteger(horizon))throw Error('Check the amounts, percentages and review period.');
  if(!Number.isFinite(cash))throw Error('Enter a pretend budget to see how many shares it could cover.');
  if(hold>cash)throw Error('The reserve cannot exceed the cash budget.');
  const result=Engine.plan(candidates,{budget:cash,reserve:hold,loss:risk,cap,tax,slip,lot:10,count:only?1:5});
  const pos=result.positions;
  $('exportPlan').hidden=!pos.length;
  $('exportPlan').onclick=()=>file('paper-scenario-'+T.end+'.csv',[['paper_only','date','ticker','quantity','entry_with_slippage','cost_with_fees','review_low','review_high','modeled_loss','modeled_gain','budget','reserve','cash_left','review_sessions','tax_pct','slippage_pct','risk_pct','position_cap_pct'],...pos.map(p=>['simulation',T.end,p.s,p.q,p.entry,p.buy,p.exit,p.goal,p.loss,p.win,cash,hold,result.cash,horizon,100*tax,100*slip,100*risk,100*cap])]);
  $('paper').innerHTML=planSummary(pos,cash,result,horizon)+'<p class="small">Based on closing prices from '+plainDate(T.end)+'. All amounts are in rupees.</p>'+
   '<div class="totals">'+metrics([['Purchase outlay',fmt(cash-result.cash)],['Cash remaining',fmt(result.cash)],['Modeled loss',fmt(result.risk)],['Loss allowance',fmt(result.investable*risk)]])+'</div>'+
   (pos.length?table(['Symbol','Shares','Entry estimate','Cost with fees','Loss review','Profit review','Loss if filled','Gain if filled'],pos.map(p=>[button(p),p.q,fmt(p.entry),fmt(p.buy),fmt(p.exit),fmt(p.goal),fmt(p.loss),fmt(p.win)]))+
   '<p class="small">Review levels are prices per share. The last two columns show net position scenarios including fees, assumed tax and slippage. These are conditional examples. Real losses can exceed the allowance.</p>':empty('No qualifying position fits. All paper funds stay in cash.'+(only&&!selected.ok?' '+selected.s+' · '+selected.reason+'.':'')));
 }catch(e){$('paper').innerHTML=empty(esc(e.message))}
 const x=bySymbol.get($('owned').value),n=getNumber('qty'),basis=getNumber('basis'),goal=getNumber('need'),st=getNumber('stop'),pt=getNumber('target'),sale=$('sale').value?getNumber('sale'):x.b?.c;
 const box=$('liquidate');
 $('sale').placeholder='Close '+fmt(x.b?.c);
 if(!values('holding')||!(n>0&&Number.isInteger(n)&&basis>0&&sale>0&&slip>=0&&slip<=.1)||st>=pt){box.innerHTML=empty('Enter whole shares and a positive cost basis. If you set both review levels, the loss level must be lower.');return}
 const net=q=>Engine.proceeds(q,sale,basis,tax,slip),sold=net(n);
 let trigger='No review levels set.';
 if(x.b&&(st>0||pt>0))trigger=x.b.c<=st?'Loss review triggered.':x.b.c>=pt?'Profit review triggered.':'Neither review level was crossed at this close.';
 if(!x.active||stale())trigger='Older reference. Review alerts are suspended.';
 const diff=sold.net-basis*n;
 const comparison=Math.abs(diff)<.005?'That’s about what you paid.':'That’s '+rs(Math.abs(diff))+' '+(diff<0?'below':'above')+' what you paid.';
 const review=!x.active||stale()?'Wait for a fresh closing price before comparing it with your limits.':
 x.b.c<=st||x.b.c>=pt?'The closing price reached a limit you set. Review your plan before deciding whether to sell.':
 st>0||pt>0?'The closing price hasn’t reached a limit you set. Check after the next trading day.':'This test can’t tell you when to sell. You can set prices above to remind you when to check.';
 let request='';
 if(goal>0){
  if(sold.net<goal)request='All shares sold would still leave a shortfall of NPR '+fmt(goal-sold.net)+'.';
  else{
   let lo=1,hi=n;
   while(lo<hi){const m=Math.floor((lo+hi)/2);if(net(m).net>=goal)hi=m;else lo=m+1}
   request='At least '+fmt(lo,0)+' shares would be needed in this scenario. Confirm actual lot rules and availability.';
  }
 }
 box.innerHTML='<div class="simpleBox"><h3>Should I sell?</h3><p>'+review+'</p><p><b>What would I get back?</b> '+(sold.net>0?'Selling '+fmt(n,0)+' '+esc(x.s)+' '+(n===1?'share':'shares')+' in this example would leave about '+rs(sold.net)+' after costs and taxes. '+comparison:'The estimated fees would use up all the money from the sale.')+'</p><p><b>When can I use it?</b> Wait until your bank confirms the deposit. That can take a few working days.</p></div><p>'+esc(x.s)+' · '+esc(x.last)+' close '+fmt(x.b?.c)+' · '+trigger+'</p><div class="totals">'+metrics([['Gross after slippage',fmt(sold.gross)],['Fees and tax',fmt(sold.fee+sold.levy)],['Estimated net cash',fmt(sold.net)],['Versus cost basis',fmt(diff)]])+'</div><p>'+request+'</p>';
}
$('prefs').oninput=$('holding').oninput=planner;
$('owned').onchange=()=>{for(const id of ['qty','basis','sale','need','stop','target'])$(id).value='';planner()};
$('reset').onclick=()=>{document.querySelectorAll('#prefs input').forEach(el=>el.value=el.defaultValue);document.querySelectorAll('#prefs select').forEach(el=>el.selectedIndex=0);planner()};
function proof(){
 const c=$('cost').value;
 const labels={regmi:'2019–22 · Regmi',sapkota:'2025–26 · Sapkota',baral:'2026 · Baral',strict:'2026 · Stricter chart checks'};
 const rows=Object.entries(samples).map(([k,d])=>{
  const a=d.screen.by_cost[c],b=d.eligible.by_cost[c],int=d.comparison[c].eligible.interval;
  return [labels[k]+'<small>'+d.dates.first_entry+' to '+d.dates.last_exit+'</small>',d.cycles,change(a.cumulative*100),change(b.cumulative*100),'0.00%',percent(a.max_drawdown*100),d.screen.unresolved+' / '+d.screen.entered,int?int.map(v=>fmt(100*v)).join(' to '):'Too few cycles']
 });
 $('proof').innerHTML=resultSummary(c)+table(['Test period','Cycles','Screen','Eligible','Cash','Drawdown','Unresolved','95% interval · pp'],rows)+
 '<p class="small">The interval estimates the mean screen return minus the eligible return per cycle, in percentage points, using blocks of three cycles. Drawdown is for the screen. Returns are cumulative over each row, with different durations.</p>'+
 (samples.strict?'<p>The final row repeats the same Baral dates after excluding bars with opens outside the daily range. This additional check matches the chart rule and overlaps the previous row.</p>':'<p>The chart enforces an additional open-within-range rule. The original experiment only checked that the close was within range.</p>')+
 '<p><b>Missing positions matter.</b> At 1% round-trip costs, assigning a 10% loss to unresolved Regmi holdings changes the screen return from '+percent(100*samples.regmi.screen.by_cost['1'].cumulative)+' to '+percent(100*samples.regmi.sensitivity.both_minus10.screen.cumulative)+'. The rule has no established edge.</p>';
}
$('cost').onchange=proof;
const src=(url,title)=>'<a target="_blank" rel="noreferrer" href="'+esc(url)+'">'+esc(title)+' ↗</a>';
$('fresh').textContent='The daily archive ends '+T.end+'. '+T.audit.matched+' closes matched that day’s delayed last prices across '+T.audit.quoted+' valid symbols. '+(all.length-T.audit.quoted)+' other symbols had older or unavailable closes. The sources may have common upstream data.';
$('footnotes').innerHTML='<h3>Prices, publication times and share coverage</h3><p>'+src('https://github.com/binayabaral/nepal-market-data/tree/'+T.rev,'Binaya Baral’s daily archive')+' · '+src('https://github.com/Shubhamnpk/yonepse','YONEPSE quotes and filings')+' · '+src('https://www.sharesansar.com/today-share-price','Cross-check quotes')+'. The source directory identifies '+all.length+' listed ordinary shares. It may lag listing changes. We retained up to 360 valid bars per symbol. Raw prices, missing bars and actions can distort returns. The asterisk denotes a source timestamp interpreted as Nepal time. A live exchange license and measured real-time delivery remain unverified.</p>'+
 '<h3>Chart calculation</h3><p>Solid lines show simple 20- and 50-session averages. Optional bands use two population standard deviations around MA20. Dashed separators mark missing sessions or a difference above 0.02 percentage points between the reported move and the change in raw closes. Indicators then restart. RSI and ATR use Wilder smoothing over 14 changes. MACD subtracts a 26-session EMA from a 12-session EMA and uses a nine-session EMA signal. Missing figures are shown as a dash. Interval controls use 20, 60, 120 or 250 recorded bars.</p>'+
 '<h3>Costs for ordinary shares</h3><p>Assume a single order per share and side. Commission is 0.36%, 0.33%, 0.31%, 0.27% or 0.24%, with thresholds of NPR 50,000, 500,000, 2 million and 10 million. Minimum NPR 10, plus 0.015% transaction charge. The scenario budgets NPR 25 per transfer on each side. Actual billing can differ. Modeled tax applies to positive gains before selling charges. For resident individuals, the 17 July 2026 rates used here are 10% up to 365 days and 7.5% above 365 days. Confirm the tax treatment and cost basis for your circumstances.</p><p>'+
 [src('https://sebon.gov.np/uploads/2024/05/17/DkuBfohqAhpu8im8aKSMajgCyi9JGLusaXJCCNtV.pdf','SEBON commission schedule'),src('https://www.nabilstockdealer.com.np/commission-rate/','Broker tariff'),src('https://ird.gov.np/content/13566/economic-act--2083--date-of-publication-in/','Finance Act 2083'),src('https://cdsc.com.np/cmsettlementprocedure','CDSC settlement')].join(' · ')+'</p>';
let source=null,checking=false;
function note(s){$('alert').hidden=false;$('alert').textContent=s;$('qcheck').textContent=s}
function acceptQuotes(rows){
 let changes=0,overlap=0;
 if(!Array.isArray(rows))throw Error('Unexpected reply');
 for(const a of rows){
  const x=bySymbol.get(a?.symbol),stamp=(typeof a?.last_updated==='string'?a.last_updated:'').slice(0,19);
  if(!x?.b||!Number.isFinite(a.ltp)||a.ltp<=0||!/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d$/.test(stamp))continue;
  const epoch=Date.parse(stamp+'+05:45');
  if(!Number.isFinite(epoch)||epoch>Date.now()+5000||stamp.slice(0,10)<x.last||stamp.slice(0,10)<T.end||stamp<(x.quote[1]||''))continue;
  overlap++;
  if(stamp!==x.quote[1]){x.quote=[a.ltp,stamp];changes++}
 }
 if(!overlap)throw Error('Stale feed');
 quoteLine();if(!$('discover').hidden)scan();
 return changes;
}
const fromURL=async(url,ms=12000)=>{const r=await fetch(url,{cache:'no-store',credentials:'same-origin',signal:AbortSignal.timeout(ms)});if(!r.ok)throw Error('Unavailable');return await r.json()};
async function check(manual){
 if(checking)return;checking=true;$('refresh').disabled=$('checkQuote').disabled=true;
 let msg='';
 try{
  let q;
  try{if(location.protocol==='file:')throw Error();q=await fromURL('quotes.json')}
  catch{q=await fromURL('https://raw.githubusercontent.com/Shubhamnpk/yonepse/main/data/nepse_data.json')}
  const count=acceptQuotes(q);
  msg=count?count+' delayed quotes updated. Daily charts use completed sessions.':'Checked the delayed feed. No newer valid quotes.';
 }catch{msg='Quote check failed or the feed was older. Last dated observations retained.'}
 $('refresh').disabled=$('checkQuote').disabled=false;checking=false;
 if(manual)note(msg);else $('qcheck').textContent=msg;
}
$('refresh').onclick=$('checkQuote').onclick=()=>{check(true);dailyStatus()};
setInterval(()=>{if($('poll').checked&&!document.hidden){check(false);dailyStatus()}},900000);
async function dailyStatus(){
 if(location.protocol==='file:')return;
 try{
  const d=await fromURL('session.json',20000);
  if(d.end>T.end){$('dailyNotice').hidden=false;$('dailyNotice').textContent='New daily archive available for '+d.end+'. Reload to apply it and clear any unsaved inputs.'}
  else if(d.pending)setTimeout(dailyStatus,8500);
  else if(d.error){$('dailyNotice').hidden=false;$('dailyNotice').textContent='Daily update unavailable. Retaining the archive dated '+T.end+'.'}
 }catch{}
}
function disconnect(){
 if(source)source.close();source=null;$('connect').disabled=false;$('disconnect').disabled=true;
 for(const x of all)delete x.tick;
 $('streamState').textContent='Disconnected · no exchange stream verified.';quoteLine();
}
$('disconnect').onclick=disconnect;
$('connect').onclick=()=>{
 try{
  const u=new URL($('stream').value);
  if(u.protocol!=='https:'||u.username||u.password||u.search||u.hash)throw Error();
  disconnect();source=new EventSource(u.href);$('connect').disabled=true;$('disconnect').disabled=false;
  $('streamState').textContent='Connecting to relay…';
  source.onopen=()=>{$('streamState').textContent='Relay connected. Waiting for a recent timestamped observation.'};
  source.onmessage=event=>{
   try{
    const d=JSON.parse(event.data),x=bySymbol.get(d.symbol);
    if(!Engine.validTick(x,d.price,d.asof)||Date.parse(d.asof)<=Date.parse((x.quote[1]||'1970-01-01T00:00:00')+'+05:45'))return;
    x.tick={price:d.price,t:d.asof,time:Date.parse(d.asof)};
    $('streamState').textContent='Relay · last accepted '+x.s+' · '+d.asof+' · source unverified';
    if(x===selected)quoteLine()
   }catch{}
  };
  source.onerror=()=>{disconnect();$('streamState').textContent='Relay unavailable. Dated prices retained.'}
 }catch{$('streamState').textContent='Use an HTTPS relay URL with no user credentials, query or fragment.'}
};
setInterval(quoteLine,5000);
function route(){
 let id=location.hash.slice(1);
 if(['results','studies','methods','replay'].includes(id)){location.replace('research.html#'+id);return}
 if(!['discover','plan','evidence','data','charts'].includes(id))id='charts';
 document.querySelectorAll('main>section').forEach(el=>el.hidden=el.id!==id);
 document.querySelectorAll('nav a').forEach(a=>{a.classList.toggle('active',a.hash==='#'+id);if(a.hash==='#'+id)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current')});
 if(id==='charts')showChart();if(id==='discover')scan();if(id==='plan')planner();if(id==='evidence')proof();
 window.scrollTo(0,0)
}
window.addEventListener('hashchange',route);
if(stale()){$('dailyNotice').hidden=false;$('dailyNotice').textContent='Historical mode · the latest daily close is more than 72 hours old. All scenarios refer to '+T.end+'.'}
$('qcheck').textContent='Dated quotes packaged with the archive · '+T.built+'.';
if(location.protocol==='file:'){$('kit').hidden=true;$('poll').checked=false}
else{dailyStatus();check(false)}
route();
