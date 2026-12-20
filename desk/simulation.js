'use strict';
const Simulation=(()=>{
 const form=$('simForm'),slider=$('simSlider'),key='nepse.paths.v1';
 let run=null;
 function anchor(x){
  const q=quotes.get(ticker);
  return q&&q.time>Paper.at(x.last)?{price:q.price,label:q.source+' · '+npt(q.time)+' NPT',broken:q.broken}:
   {price:x.b.c,label:'Daily close · '+day(x.last)}
 }
 function check(){
  if(run&&(today()!==run.date||newer||anchor(data(ticker)).label!==run.label))
   $('simStatus').textContent='This run is frozen. Load any daily update and run again for a fresh starting point.'
 }
 function inspect(){
  if(!run)return;
  const i=+slider.value,p=run.points[i],dot=$('simDot');
  if(dot)dot.setAttribute('transform','translate('+run.x(i)+' '+run.y(p.mid)+')');
  $('simRead').innerHTML='<b>'+(i?'Day '+i:'Start')+' · '+rs(p.mid)+'</b> median &nbsp; · &nbsp; Middle 80% &nbsp; '+rs(p.lo)+' – '+rs(p.hi)
 }
 function draw(){
  const w=$('fan').clientWidth;
  if(!run||!w)return;
  const {points,days,price}=run,l=12,r=w-72;
  const low=Math.min(...points.map(p=>p.lo)),high=Math.max(...points.map(p=>p.hi)),pad=Math.max(price*.001,(high-low)*.08),span=high-low+2*pad;
  const x=run.x=i=>l+i*(r-l)/days,y=run.y=v=>24+205*(high+pad-v)/span;
  const path=k=>points.map((p,i)=>x(i)+','+y(p[k]));
  let s='<svg width="100%" height="264" role="img" aria-label="Projected price in rupees. Teal line shows the median. Shading covers the middle 80 percent of simulations." font-size="11" fill="#596b73">';
  for(let i=0;i<=4;i++){
   const v=high+pad-i*span/4;
   s+='<path stroke="#e5ebea" d="M'+l+' '+y(v)+'H'+r+'"/><text x="'+(r+7)+'" y="'+(y(v)+4)+'">'+fmt(v,v>9999?0:2)+'</text>'
  }
  for(let i=0;i<=Math.min(days,w<460?2:5);i++){
   const d=Math.round(days*i/Math.min(days,w<460?2:5));
   s+='<text x="'+x(d)+'" y="252" text-anchor="'+(d?'middle':'start')+'">'+(d?'Day '+d:'Start')+'</text>'
  }
  $('fan').innerHTML=s+'<polygon fill="#c9efe6" points="'+path('hi').concat(path('lo').reverse()).join(' ')+'"/><path stroke="#759891" stroke-dasharray="4 4" d="M'+l+' '+y(price)+'H'+r+'"/><polyline fill="none" stroke="#086a59" stroke-width="2.5" points="'+path('mid').join(' ')+'"/><circle id="simDot" r="6" fill="#086a59" stroke="white" stroke-width="2"/></svg>';
  $('fan').onpointermove=e=>{slider.value=Math.round(days*(e.clientX-$('fan').getBoundingClientRect().left-l)/(r-l));inspect()};
  inspect()
 }
 new ResizeObserver(draw).observe($('fan'));slider.oninput=inspect;
 function history(){
  try{return JSON.parse(localStorage.getItem(key)||'[]')}catch{return []}
 }
 function log(){
  const rows=history().filter(a=>a.symbol===ticker);
  $('simLog').hidden=!rows.length;
  $('simLog').innerHTML='<h2>Tracked forecasts · '+esc(ticker)+'</h2><p class="muted">Saved in this browser. Each new daily archive adds actual closes. A missing trade or suspected adjustment stops comparison.</p>'+table(['Started (NPT)','Start','Progress','Projected median so far','Actual close','Final projection','Status'],rows.map(a=>{
   const d=T.cal.filter(t=>t>a.date).slice(0,a.days),i=d.length;
   const bars=data(ticker).bars.filter(b=>T.cal[b.day]>a.date).slice(0,i);
   const valid=bars.length===i&&bars.every((b,j)=>T.cal[b.day]===d[j]&&!b.broken&&b.v>0&&Math.abs(b.c/(j?bars[j-1].c:a.price)-1)<=.2);
   const close=valid&&i?bars.at(-1).c:null;
   return [esc(a.stamp),rs(a.price),i+' / '+a.days,rs(a.mids[i]),rs(close),rs(a.mids.at(-1)),!valid?'Interrupted':i<a.days?'Tracking':close<a.lo?'Below band':close>a.hi?'Above band':'Inside band']
  }))
 }
 function dirty(){
  run=null;$('simOutput').hidden=true;$('simStatus').textContent='Run simulation to see the new settings.';
  for(const b of $('simPresets').children)b.setAttribute('aria-pressed',+b.textContent===+$('simDays').value)
 }
 function show(){
  dirty();log();
  if(!form.checkValidity())return;
  const days=+$('simDays').value,budget=+$('simBudget').value,x=data(ticker);
  if(!x.active||stale()||newer||T.end>today()){
   $('simStatus').textContent='No current daily history for this share. Last available close was '+day(x.last)+'. Check for a daily update.';return
  }
  const {price,label,broken}=anchor(x);
  if(broken){$('simStatus').textContent='Price continuity is uncertain. Wait for a verified close.';return}
  let result;
  try{result=Future.run({bars:x.bars,price,days,symbol:ticker})}catch(e){$('simStatus').textContent=e.message;return}
  const {points,prices,n,paths}=result,end=points.at(-1),stamp=npt(Date.now()),date=stamp.slice(0,10);
  const wallet=Paper.create({cash:budget}),qty=Strategy.size(wallet,price,budget);
  const buy=Paper.estimate(wallet,'buy',qty||10,price);
  const profit=p=>qty?Paper.estimate(wallet,'sell',qty,p,buy.gross/qty).net-buy.net:null;
  const gains=prices.map(profit),median=profit(end.mid),up=prices.filter(p=>p>price).length/paths;
  run={points,days,price,label,date};
  $('simOutput').hidden=false;$('simStatus').textContent='';
  $('simTitle').textContent=ticker+' · '+rs(price)+' per share';
  $('simQuote').textContent=label+'  ·  Run '+stamp+' NPT';
  slider.max=days;slider.value=days;draw();
  const p=!laterSession&&!completedSince()&&label.startsWith('Daily')?dateOdds(ticker,archive):null;
  $('simSummary').innerHTML='<div class="eyebrow">Day '+days+' · Median price</div><h2>'+rs(end.mid)+' <small>'+ret(end.mid/price-1)+'</small></h2>'+
   line('Paths ending higher',pct(up))+(qty?
   line('Practice shares',fmt(qty,0))+line('Purchase cost',rs(buy.net))+line('Cash left',rs(budget-buy.net))+line('Paths making money',pct(gains.filter(g=>g>0).length/paths))+
   line('Median profit / loss','<span class="'+tone(median)+'">'+priceTag(median)+'</span>')+line('Median final balance',rs(budget+median)):
   note('You need '+rs(buy.net)+' for 10 shares. Only the price is simulated.'))+
   '<p class="muted">These paths assume no average price rise or fall. Costs can turn a small rise into a loss.</p>'+
   (p?'<div class="eyebrow">Separate next-close prediction</div>'+distribution(p):'');
  const audit={5:[23.3,20.0,60],20:[34.8,23.8,15],60:[39.0,23.1,5]}[days];

  $('simEvidence').innerHTML=(audit?'Across '+audit[2]+' historical '+days+'-session windows, simulated gains occurred in '+audit[0].toFixed(1)+'% of paths versus '+audit[1].toFixed(1)+'% of comparable ten-share trades using later closes. These are market-wide averages for Aug 2025–Dec 2026.':'This exact duration has no separate V5 calibration check. The tested durations overestimated how often trades made money.')+' <a href="research.html#profits">Read the profit study →</a>';
  $('simEnd').textContent='If you sell on day '+days;
  $('simRows').innerHTML=table(['Scenario','Share price','Price change','Net gain / loss','Budget return','Final balance'],[['Weak · 10th',end.lo],['Middle · 50th',end.mid],['Strong · 90th',end.hi]].map(([name,v])=>{
   const g=profit(v);return [name,rs(v),ret(v/price-1),priceTag(g),qty?ret(g/budget):'—',qty?rs(budget+g):'—']
  }))+'<p class="muted">10% of simulated prices fall below the weak case and 10% above the strong case, subject to ties. Real losses can be larger. No orders are placed.</p>';
  $('simMethod').innerHTML=panel('How this works', '<p>Starting at the displayed price, we resample five-day stretches from '+n+' usable daily changes for '+esc(ticker)+' through '+day(x.last)+'. We remove average drift and generate '+fmt(paths,0)+' repeatable paths. Each shaded slice shows the middle 80% for that day. The median is a neutral forecast. These frequencies have no verified real-world accuracy. The separate next-close model on Analysis does not drive the paths.</p><p>Day 1 is the first NEPSE session after '+day(date)+'. Holidays and closures do not count. A delayed price may differ from an executable quote. We assume immediate fills in lots of 10, trading charges, 0.2% slippage on each side and 10% tax on positive gross gains. Liquidity, settlement, news, dividends and future adjustments are omitted. A quick sale may be impossible.</p>');
  $('simCsv').onclick=()=>csv(ticker+'-'+date+'-'+days+'d.csv',[['Symbol','Run NPT','Reference','Budget NPR','Shares','Session','P10','Median','P90','Mean','Net at median NPR'],...points.map((v,i)=>[ticker,stamp,label,budget,qty,i,v.lo,v.mid,v.hi,v.mean,i?profit(v.mid):null])]);
  const save=$('simSave');
  save.disabled=false;save.textContent='Track this forecast';
  save.onclick=()=>{
   if(today()!==date){check();return}
   const row={symbol:ticker,stamp,date,price,label,days,lo:end.lo,hi:end.hi,mids:points.map(p=>p.mid)};
   try{localStorage.setItem(key,JSON.stringify([row,...history()]));save.disabled=true;save.textContent='Tracking ✓';log()}
   catch{$('simStatus').textContent='Browser storage unavailable. Export the CSV to keep this run.'}
  }
 }
 $('simulateNow').onclick=()=>location.hash='simulate';
 form.onsubmit=e=>{e.preventDefault();show()};form.oninput=dirty;
 for(const b of $('simPresets').children)b.onclick=()=>{$('simDays').value=b.textContent;form.requestSubmit()};
 return {show,check}
})();
