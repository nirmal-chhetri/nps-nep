'use strict';
const $=id=>document.getElementById(id),esc=t=>String(t??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const {adviser:adviserData,v6:research6,planner:research5,tape:T,forecast:F,net:N,replays:A,forward:V}=JSON.parse($('bundle').textContent),R=F.report;
const nf=new Map(),fmt=(x,n=2)=>{if(!Number.isFinite(x))return '—';if(!nf.has(n))nf.set(n,new Intl.NumberFormat('en-US',{minimumFractionDigits:n,maximumFractionDigits:n}));return nf.get(n).format(Math.round(x*1e9)/1e9)};
const short=x=>!Number.isFinite(x)?'—':Math.abs(x)>=1e9?fmt(x/1e9,1)+'B':Math.abs(x)>=1e6?fmt(x/1e6,1)+'M':Math.abs(x)>=1000?fmt(x/1000,1)+'K':fmt(x,0);
const rs=x=>Number.isFinite(x)?'Rs '+fmt(x):'—',pct=(p,n=1)=>Number.isFinite(p)?fmt(100*p,n)+'%':'—',signed=(x,n=2,unit='')=>Number.isFinite(x)?(x>0?'+':'')+fmt(x,n)+unit:'—';
const tone=x=>x>0?'up':x<0?'down':'';
const day=(s,sm=false)=>s?new Date(s+'T12:00:00Z').toLocaleDateString('en-GB',{timeZone:'UTC',day:'numeric',month:'short',...sm?{}:{year:'numeric'}}):'—';
const npt=t=>new Date(t+20700000).toISOString().slice(0,19).replace('T',' '),today=()=>npt(Date.now()).slice(0,10);
const stale=()=>Date.now()-Paper.at(T.end)>72*3600000;
const line=(a,b)=>'<div class="statLine"><span>'+a+'</span><b>'+b+'</b></div>';
const table=(h,list)=>'<div class="scroll"><table><thead><tr>'+h.map(v=>'<th>'+v+'</th>').join('')+'</tr></thead><tbody>'+list.map(r=>'<tr'+(r.feature?' class="feature"':'')+'>'+r.map(c=>'<td>'+c+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
const empty=t=>'<p class="muted">'+esc(t)+'</p>',note=t=>'<div class="note">'+t+'</div>';
const archive=T.cal.length-1;
const names=Object.keys(T.firms).sort(),records=new Map(),quotes=new Map();
function data(s){
 if(!records.has(s))records.set(s,Engine.calc(s,T.firms[s],T));
 return records.get(s)
}
let ticker=T.firms.ADBL?'ADBL':names[0],expert=false,kind='line',range=60,view='analysis',expanded;
function switchGroup(id,value){
 $(id).querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',String(Object.values(b.dataset)[0]===String(value))));
}
function group(id,run){$(id).addEventListener('click',e=>{const b=e.target.closest('button');if(b)run(Object.values(b.dataset)[0])})}
function changeSymbol(s){
 if(!Object.hasOwn(T.firms,s))return;
 if(ticker!==s){stop();ticker=s;expanded=null;clearTicket()}
 $('choose').close();render();describe()
}
function picker(){
 const term=$('query').value.toLowerCase().trim(),scope=$('scope').value;
 const hits=names.filter(s=>(!scope||T.firms[s].sector===scope)&&(s+' '+T.firms[s].name).toLowerCase().includes(term))
  .sort((a,b)=>Number(b.toLowerCase().startsWith(term))-Number(a.toLowerCase().startsWith(term)));
 const sort=$('sort').value,k=sort==='up'?2:0;
 const before=view==='sandbox'&&mode==='replay'?account().day:archive;
 const prob=s=>sort==='net'?Policy.quote(N,T.cal[before],s,5)?.[1]:dateOdds(s,before)?.[k];
 if(sort!=='name')hits.sort((a,b)=>(prob(b)??-1)-(prob(a)??-1));
 $('number').textContent=hits.length+' shares · '+day(T.cal[before])+(sort!=='name'?(before===archive&&completedSince()?' · Past estimate':' · Experimental'):'');
 $('companies').innerHTML=hits.map(s=>{
  const f=T.firms[s],bar=f.rows.findLast(r=>r[0]===before);
  return '<button data-symbol="'+esc(s)+'"><span class="tickerPrice">'+(sort==='name'?rs(bar?.[4]):sort==='net'?pct(prob(s),2)+' net':pct(prob(s))+' '+sort)+'</span>'+esc(s)+'<small>'+esc(f.name)+'</small></button>'
 }).join('')||empty('No matching shares.');
 $('companies').scrollTop=0;
}
function openPicker(){stop();$('query').value='';$('scope').value='';picker();$('choose').showModal();$('query').focus()}
for(const s of [...new Set(names.map(k=>T.firms[k].sector))].sort())$('scope').add(new Option(s,s));
$('ticker').textContent=ticker;
$('picker').onclick=$('search').onclick=openPicker;
$('sort').onchange=$('scope').onchange=$('query').oninput=picker;
$('query').onkeydown=e=>{if(e.key==='Enter')$('companies').querySelector('button')?.click()};
document.addEventListener('click',e=>{
 const b=e.target.closest('[data-symbol]');if(b)changeSymbol(b.dataset.symbol);
 if(e.target.closest('[data-close]'))e.target.closest('dialog').close();
});
window.addEventListener('keydown',e=>{if(e.key==='/'&&!document.querySelector('dialog[open]')&&!e.target.matches('input,select')){e.preventDefault();openPicker()}});
function dateOdds(s,session,key='experimental'){
 if(F.asof!==T.end||!F[key])return null;
 return F[key][T.cal[session]]?.[s]||null
}
function distribution(p){
 if(!p)return '';
 const a=p.map(v=>v*1000),v=a.map(Math.floor),order=[0,1,2].sort((i,j)=>(a[j]-v[j])-(a[i]-v[i]));
 const remaining=1000-v[0]-v[1]-v[2];
 for(let k=0;k<remaining;k++)v[order[k]]++;
 return [2,1,0].map(i=>'<div class="chance"><span>'+['Down','Flat','Up'][i]+'</span><i><i style="background:'+['#ce675c','#95a6ab','#10846d'][i]+';width:'+(v[i]/10)+'%"></i></i><b>'+fmt(v[i]/10,1)+'%</b></div>').join('')
}
function completedSince(){
 return stale()||newer||!!(laterSession&&Date.now()>=Paper.at(laterSession))
}
function nextCloseCard(x){
 const p=x.active?dateOdds(ticker,archive):null;
 $('timeframe').textContent=completedSince()?'After the '+day(T.end,true)+' close':'Next trading day';
 $('viewTitle').textContent=!p?'No estimate':completedSince()?'Historical estimate':Math.max(...p)<.5?'No clear direction':p[2]>p[0]?'Leaning up':p[0]>p[2]?'Leaning down':'No clear direction';
 $('chance').innerHTML=p?distribution(p):empty(x.active?'The model needs 21 comparable daily prices.':'This share has no price for the last market day.');
 const why=x.mom===null||x.mom===undefined?'Recent prices have gaps or the history is short.':'Over 20 trading days, the share '+(x.mom===0?'was flat':(x.mom>0?'gained ':'lost ')+pct(Math.abs(x.mom)/100))+'.'+(x.ratio!=null?' The last day’s volume was '+fmt(x.ratio,1)+'× its usual level.':'');
 const tag=p?'Experimental estimate from '+day(x.last)+'.':'Wait for comparable prices.';
 const action=!p?'The model waits for enough price data.':completedSince()?'Wait for fresh daily prices before testing a new signal.':p[2]>=.55?'The 55% rule would queue a practice buy if you hold no shares.':p[0]>=.55?'The 55% rule would sell a practice holding. Otherwise it waits.':'The 55% rule waits. Neither direction reached the limit.';
 $('answer').innerHTML='<h3>'+tag+'</h3><p>'+why+'</p><p><b>Practice only.</b> '+action+' Check again after the next close.</p>';
 $('try').textContent='Try '+ticker+' in sandbox →';
}
function showPrice(){
 const x=data(ticker),b=x.b,q=quotes.get(ticker);
 $('price').innerHTML='<strong>'+rs(b?.c)+'</strong>'+(b?'<b class="'+tone(b.m)+'">'+signed(b.m,2,'%')+'</b>':'');
 $('asof').textContent=b?'Daily close · '+day(x.last)+(x.active?'':' · Older price'):'No closing price';
 if(q&&q.time>Paper.at(x.last||'2000-01-01'))$('asof').textContent+='  /  '+q.source+' '+rs(q.price)+' · '+day(npt(q.time).slice(0,10),true)+' '+npt(q.time).slice(11,16)+' NPT';
}
function drawAnalysis(){
 const x=data(ticker);if(!expanded)expanded=Technical.analyze(x,T);
 const a=x.bars.map((b,i)=>({...b,...expanded.series[i]})).slice(-range);
 Plot.draw('graph',a,{expert,candle:kind==='candle'});
}
function showAnalysis(){
 const x=data(ticker);showPrice();forecastCard(x);
 $('chartPane').classList.toggle('detailed',expert);$('layers').hidden=$('expert').hidden=!expert;
 $('advanced').setAttribute('aria-pressed',String(expert));switchGroup('ranges',range);switchGroup('kind',kind);
 drawAnalysis();if(expert)deep(x)
}
function deep(x){
 const b=x.b,t=expanded.summary;
 if(!b||!t){$('expert').innerHTML=empty('No data available.');return}
 const card=(title,description,stats)=>'<article><h2>'+title+'</h2><p>'+description+'</p>'+stats.map(([k,v])=>line(k,v)).join('')+'</article>';
 const vs=(a,b)=>a===b?'equal to':a>b?'above':'below';
 const price20=x.mom==null?'Insufficient history for a 20-session comparison.':'The close is '+vs(b.c,b.s20)+' the 20-day average and '+(b.c>x.roof?'above the previous high.':b.c<x.floor?'below the previous low.':'inside the previous 20-day range.');
 const mom=b.rsi==null?'RSI needs 14 linked price changes.':(b.rsi>70?'RSI is above 70.':b.rsi<30?'RSI is below 30.':'RSI is between 30 and 70.')+(b.sig==null?' MACD is warming up.':' MACD is '+vs(b.macd,b.sig)+' its signal line.')+' Neither predicts a reversal on its own.';
 let flow='The typical price needs 20 consecutive bars.';
 if(t.vwap20!=null){
  flow='The close is '+vs(b.c,t.vwap20)+' the volume-weighted typical price. ';
  if(Math.abs(t.cmf20)<.005)flow+='Volume-weighted closes were near the middle of daily ranges.';
  else flow+='Weighted by volume, closes leaned toward daily '+(t.cmf20>0?'highs.':'lows.');
 }
 const risk=t.beta20==null?'No stable comparison with NEPSE is available.':'A 1% NEPSE move was associated with a '+signed(t.beta20,2,'%')+' move in this share over the last 20 returns. The relationship can change.';
 let body=card('Trend & range',price20,[['Simple average · 20 / 50 / 200',[b.s20,b.s50,b.s200].map(v=>fmt(v)).join(' / ')],['Prior 20 low / high',fmt(x.floor)+' / '+fmt(x.roof)],['Bollinger bands · 20, ±2σ',fmt(b.lower)+' / '+fmt(b.upper)],['ADX · 14',fmt(t.adx)],['Positive / negative DI',fmt(t.plusDI)+' / '+fmt(t.minusDI)]])+
 card('Momentum',mom,[['RSI · 14',fmt(b.rsi)],['MACD · 12, 26 / Signal · 9',fmt(b.macd)+' / '+fmt(b.sig)],['Histogram',b.sig==null?'—':signed(b.macd-b.sig,3)],['Stochastic %K / %D',fmt(t.k)+' / '+fmt(t.d)],['20-day return',signed(x.mom,2,'%')]])+
 card('Volume & liquidity',flow,[['Shares traded',fmt(b.v,0)],['Volume vs prior 20-day mean',t.volumeRatio==null?'—':fmt(t.volumeRatio)+'×'],['Typical-price VWAP · 20',rs(t.vwap20)],['On-balance volume',fmt(t.obv,0)],['Turnover / 20-day average',short(b.t)+' / '+short(x.adv)],
  ['Chaikin money flow · 20',signed(t.cmf20,3)],['Signed volume share · 20',pct(t.signedVolume20)],
  ['Volume · last 5 vs prior 15',t.volumeTrend==null?'—':fmt(t.volumeTrend)+'×']])+
 card('Risk & NEPSE',risk,[['ATR · 14',rs(b.atr)],['Daily volatility · 20',t.vol20==null?'—':fmt(t.vol20)+'%'],['Below 20-day peak',signed(t.drawdown20,2,'%')],['Beta / correlation · 20',fmt(t.beta20)+' / '+fmt(t.corr20)],['Return relative to index · 20',signed(t.rs20,2,'%')],
  ['True range · 5 vs 20',t.rangeRatio==null?'—':fmt(t.rangeRatio)+'×']]);
 const pivots=expanded.series.slice(-b.n).flatMap(z=>z.pivots).slice(-6).reverse();
 const swings=pivots.length?table(['Swing','Price','Occurred','Confirmed','RSI','Price vs prior','RSI change'],pivots.map(p=>[p.kind,rs(p.value),day(T.cal[p.day]),day(T.cal[p.confirmed]),fmt(p.rsi),signed(p.priceChangePct,2,'%'),signed(p.rsiChange)])):empty('No confirmed pivots since the last break.');
 const score=A.bySymbol[ticker]?.turn;
 const trading=score?'<p>Using the 55% direction rule under the new settlement checks, 10 shares and Rs 100,000 cash, this replay had '+score.fills+' fills and '+rs(score.pnl)+' profit or loss after simulated costs. '+(score.warning?'The holding is frozen at its last comparable price.':score.open?'The last holding is still open.':'')+'</p>':'';
 const rows=[];let hits=0;
 for(let i=1;i<x.bars.length;i++){
  const old=x.bars[i-1],next=x.bars[i],p=dateOdds(ticker,old.day);
  if(!p||next.broken||old.day!==next.day-1)continue;
  const actual=Math.sign(next.c-old.c)+1,pred=p.indexOf(Math.max(...p));
  if(actual===pred)hits++;
  rows.push([day(T.cal[old.day]),pct(p[2]),pct(p[1]),pct(p[0]),day(T.cal[next.day]),['Down','Flat','Up'][actual]])
 }
 $('expert').innerHTML='<div class="pairs">'+body+'</div>'+netDetail(ticker)+'<details class="sheet"><summary>Confirmed swing highs and lows</summary>'+swings+'<p>Each swing must beat the two bars on either side. RSI and price changes compare swings of the same kind. A swing is confirmed two sessions later.</p></details>'+
 '<details class="sheet"><summary>Forecast history · '+esc(ticker)+'</summary><p>'+hits+' of '+rows.length+' comparable closes matched the experimental model’s most likely outcome. Small samples can mislead.</p>'+trading+table(['Made on','Up','Flat','Down','Next close','Observed'],rows.reverse())+'</details>'+
 '<details class="sheet"><summary>Data quality &amp; formulas <span class="summaryHint">'+b.n+' linked bars</span></summary><p>Raw prices · '+x.bars.length+' valid bars, '+b.n+' since the last reset. A missing session or a mismatch over 0.02 percentage points between reported and raw price changes restarts indicators. A break can reflect a corporate action or a data error. We do not infer its cause.</p><p>NEPSE is rescaled to the first visible close. VWAP uses daily typical price weighted by shares traded. Bands use population standard deviation. Volatility is the sample standard deviation of daily returns. RSI, ADX and ATR use Wilder smoothing. Dashes indicate insufficient data. Chart ranges represent up to 20, 60, 120 or 250 recorded sessions.</p><button id="saveBars" class="quiet">Export daily chart data ↓</button></details>';
 $('saveBars').onclick=()=>{const keys=['o','h','l','c','v','t','broken','s20','s50','s200','rsi','atr','macd','sig','upper','lower','adx','plusDI','minusDI','k','d','obv','vwap20','vol20','drawdown20','beta20','corr20','high20','low20','volumeRatio','cmf20','signedVolume20','volumeTrend','rangeRatio','rs20','gap'];csv(ticker+'-chart.csv',[['date',...keys],...x.bars.map((r,i)=>[T.cal[r.day],...keys.map(k=>r[k]??expanded.series[i][k])])])};
}
function csv(name,rows){
 const q=x=>'"'+(typeof x==='string'&&/^[=+@\-\t\r]/.test(x)?"'":'')+String(x??'').replaceAll('"','""')+'"';
 const a=document.createElement('a');a.download=name;a.href=URL.createObjectURL(new Blob([rows.map(r=>r.map(q).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}));document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),2000);
}
group('ranges',v=>{range=+v;showAnalysis()});group('kind',v=>{kind=v;showAnalysis()});
$('advanced').onclick=()=>{expert=!expert;kind=expert?'candle':'line';showAnalysis()};
$('layers').onchange=drawAnalysis;
$('try').onclick=()=>{
 if(outlook===20){Six.openCompany(ticker);return}
 mode='replay';$('rule').value=outlook?'net'+outlook:'turn';location.hash='sandbox'
};
function evidence(){
 const model=R.models.experimental,base=R.models.frequency;
 $('scoreHint').textContent='5-day rule · '+(A.models.net5.fills?rs(A.models.net5.mean)+' mean profit or loss':'No trades')+'    /    '+pct(model.accuracy)+' next-close accuracy';
 const nm={frequency:'Past frequencies',shared:'Market + sector',logistic:'Company logistic',boosted:'Boosted trees',ensemble:'Original calibrated blend',previous:'Previous 50/50 blend',experimental:'Chart model · 50/50'};
 const scores=Object.entries(nm).map(([key,title])=>{const m=R.models[key],row=[title,pct(m.accuracy,2),fmt(m.brier,5),fmt(m.move,5),fmt(m.logloss,5)];row.feature=key==='experimental';return row});
 const cmp=R.experimentalComparisons.shared.brier;
 const earlier=F.earlier;
 const followUp=T.end==='2026-12-16'?'<p><b>One later day · 17 Dec 2026.</b> Using delayed last trades after market hours, the blend matched 170 of 258 comparable moves. The frequency model matched 161. One changed reference was excluded. These provisional prices can differ from the final close. A single day gives little evidence.</p>':'';
 $('evaluation').innerHTML=note('<b>Experimental result.</b> Across '+R.dates+' dates, the experimental direction model called the next move correctly '+pct(model.accuracy)+' of the time. Using only past frequencies got '+pct(base.accuracy)+'. These figures do not measure profit.')+
 '<p>'+day(R.start)+' to '+day(R.end)+' · '+fmt(R.scored,0)+' comparable outcomes from '+fmt(R.issued,0)+' forecasts for '+R.symbols+' symbols. Each day has equal weight. The highest probability counts as the call. Lower loss is better.</p>'+
 table(['Model','Accuracy','Brier loss','Brier on moves','Log loss'],scores)+followUp+
 '<h3>Earlier year-end tests · 2019–2025</h3><p>On the last 100 trading dates of each year, the chart model matched '+pct(earlier.scores.experimental_accuracy,2)+' of next closes versus '+pct(earlier.scores.previous_accuracy,2)+' for the earlier blend and '+pct(earlier.scores.frequency_accuracy,2)+' for past frequencies. The comparison covers '+fmt(earlier.scored,0)+' outcomes across '+earlier.dates+' dates.</p>'+
 '<p>The chart model averages logistic regression and boosted trees with '+R.chart_features.length+' inputs, including gaps, candle position, money flow and changes in volume. Compared with the earlier '+R.features.length+'-input blend, accuracy changed by '+signed(100*R.chart_gain.accuracy.delta,2,' percentage points')+' (95% interval '+R.chart_gain.accuracy.interval.map(v=>signed(100*v,2)).join(' to ')+'). We selected the chart inputs after comparing these dates. Independent testing is still needed.</p>'+
 '<p>Five consecutive 20-day tests refit only on outcomes known at the time. Compared with the market and sector model, the experimental blend reduced Brier loss by '+signed(cmp.delta,5)+' (95% interval '+signed(cmp.interval[0],5)+' to '+signed(cmp.interval[1],5)+'). Whole dates were resampled in 10-day blocks. These exploratory comparisons have no adjustment for multiple tests.</p>'+
 '<div class="pairs"><div><h3 class="subhead">By market trend</h3>'+table(['NEPSE · 20 days','Days','Blend','Baseline'],Object.entries(R.regimes).map(([k,r])=>[({falling:'Below −3%',middle:'−3% to +3%',rising:'Above +3%'})[k],r.dates,pct(r.models.experimental.accuracy),pct(r.models.frequency.accuracy)]))+'</div><div><h3 class="subhead">Predicted and observed rises</h3>'+table(['Probability','Cases','Predicted','Observed'],R.experimentalCalibration.up.bins.map(c=>[c.bin*10+'–'+(c.bin+1)*10+'%',fmt(c.n,0),pct(c.mean),pct(c.actual)]))+'</div></div>'+
 '<p>The odds assume the share has a comparable close on the next index day. Missing observations, later revisions and a fixed company directory may bias results. The estimated direction covers close to close. A paper trade starts at a later price and includes fees. The research kit contains the full method, raw scores and tests.</p>';
}
