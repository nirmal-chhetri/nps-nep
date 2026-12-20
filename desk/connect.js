'use strict';
const hosted=/^https?:$/.test(location.protocol);
const delayedURL='https://raw.githubusercontent.com/Shubhamnpk/yonepse/main/data/nepse_data.json';
let updating=false,relay=null,sessionTimer,lastCheck='',laterSession=null,newer=false;
function render(){
 const f=T.firms[ticker],sandbox=view==='sandbox';
 const planning=view==='planner',sim=view==='simulate';$('simPage').hidden=!sim;
 $('planPage').hidden=!planning;document.querySelector('.tickerHead').hidden=planning;
 $('ticker').textContent=ticker;$('company').textContent=f.name;$('sector').textContent=f.sector;
 $('analysis').hidden=sandbox||planning||sim;$('sandbox').hidden=!sandbox;
 for(const id of ['simTab','sTab','aTab','pTab'])$(id).removeAttribute('aria-current');
 $(sim?'simTab':planning?'pTab':sandbox?'sTab':'aTab').setAttribute('aria-current','page');
 if(sim)Simulation.show();else if(planning)Six.show();else if(sandbox)paperView();else showAnalysis()
}
function route(){
 const next=location.hash==='#simulate'?'simulate':location.hash==='#planner'?'planner':location.hash==='#sandbox'?'sandbox':'analysis';
 if(view!==next){clearTicket();view=next;window.scrollTo(0,0)}
 render()
}
window.addEventListener('hashchange',route);
const observer=new ResizeObserver(entries=>{
 for(const {target} of entries)if(target.clientWidth){
  if(target.id==='graph')drawAnalysis();else accountChart()
 }
});
observer.observe($('graph'));observer.observe($('paperGraph'));
$('stamp').textContent='NEPSE · '+day(T.end)+' · '+names.length+' companies';
$('kit').hidden=!hosted;
function describe(){
 const q=quotes.get(ticker),age=q?Math.floor((Date.now()-q.time)/60000):0;
 const stamp=q?esc(q.source)+' · '+rs(q.price)+' · '+npt(q.time)+' NPT ('+(age<1?'under a minute':age<60?age+' min':age<1440?Math.floor(age/60)+' hours':Math.floor(age/1440)+' days')+' ago).':'No current quote available.';
 $('feedLabel').textContent=q?.source==='User relay'?(Date.now()-q.time>90000?'Older relay price':'User relay'):hosted?'Delayed prices':'Saved prices';
 if(!$('timing').open)return;
 $('sourceBody').innerHTML='<p><b>'+esc(ticker)+'</b> · '+stamp+'</p><p>Charts and forecasts use daily bars through <b>'+day(T.end)+'</b> from <a target="_blank" rel="noopener" href="https://github.com/binayabaral/nepal-market-data">Nepal Market Data</a>. The models estimate next-close direction and the result of 10-share practice trades over 3, 5 or 10 sessions. Faster quotes do not retrain them.</p><p><a target="_blank" rel="noopener" href="https://github.com/Shubhamnpk/yonepse">YONEPSE</a> supplies delayed prices. We assume Nepal time for timestamps without a time zone. The last trade time can be hours or days old. No verified exchange stream is connected.</p><p>'+(hosted?'The page checks quotes every five minutes while visible. The server checks the daily archive every 30 minutes while in use.':'This copy uses saved data. Check for updates to request delayed quotes online.')+'</p>';
 $('status').textContent=lastCheck
}
$('feedButton').onclick=$('sources').onclick=()=>{stop();$('timing').showModal();describe()};
function eventFor(symbol,price,asof,stream=false,previous=null){
 if(!Object.hasOwn(T.firms,symbol)||typeof asof!=='string'||!Number.isFinite(price)||price<=0||price>1e8)return;
 if(!/^\d{4}-\d\d-\d\dT(?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d(?:\.\d+)?(?:Z|[+-]\d\d:\d\d)?$/.test(asof))return;
 const date=Date.parse(asof.slice(0,10)+'T12:00:00Z');
 if(!Number.isFinite(date)||new Date(date).toISOString().slice(0,10)!==asof.slice(0,10))return;
 const now=Date.now(),time=Date.parse(asof+(/(Z|[+-]\d\d:\d\d)$/.test(asof)?'':'+05:45'));
 if(!Number.isFinite(time)||time>now||time<=(quotes.get(symbol)?.time||0))return;
 if(stream&&!Engine.validTick(data(symbol),price,asof,now))return;
 const last=T.firms[symbol].rows.at(-1);
 const broken=!stream&&Number.isFinite(previous)&&previous>0&&last?.[0]===archive&&npt(time).slice(0,10)>T.end&&
  Math.abs(previous-last[4])>.005&&time-Paper.at(T.end)<36*3600000;
 return {symbol,price,time,source:stream?'User relay':'Delayed',broken}
}
function ingest(events){
 let s=account('forward'),changed=false;
 for(const q of events){
  if(!q||q.time<=(quotes.get(q.symbol)?.time||0))continue;
  quotes.set(q.symbol,q);if(q.symbol===ticker)changed=true;
  const date=npt(q.time).slice(0,10);
  if(q.source==='Delayed'&&date>T.end&&(!laterSession||date<laterSession)){laterSession=date;changed=true}
  if(!s.positions[q.symbol]&&!s.orders.some(o=>o.symbol===q.symbol&&o.status==='pending'))continue;
  try{s=Paper.tick(s,q,Date.now())}catch(e){caution('Practice quote skipped. '+e.message)}
 }
 const before=account('forward');
 if(s!==before)commit(s,true);
 if(view==='planner'&&changed)Six.check();
 if(view==='simulate'&&changed)Simulation.check();
 if(view==='analysis'&&changed){showPrice();forecastCard(data(ticker))}
 if(view==='sandbox'&&mode==='forward'&&(changed||s!==before)){
  if(s.fills.length>before.fills.length)message('Filled at a later quote. See Trades for details.');
  if($('bot').checked&&changed&&!newer)autoText=algorithm();
  paperView()
 }
 describe()
}
async function getJSON(url){
 const response=await fetch(url,{cache:'no-store',credentials:'same-origin',signal:AbortSignal.timeout(24000)});
 if(!response.ok)throw Error('Source unavailable');
 return response.json()
}
async function session(){
 clearTimeout(sessionTimer);
 try{
  const info=await getJSON('/session.json');
  if(info.pending)sessionTimer=setTimeout(session,9000);
  if(info.end>T.end||info.rev&&info.rev!==T.rev){
   newer=true;
   if(mode==='forward')$('bot').checked=false;
   if(view==='planner')Six.check();
   if(view==='analysis')forecastCard(data(ticker));
   $('notice').hidden=false;$('notice').innerHTML='Updated daily data is ready. <button id="reload" class="quiet">Load new charts and forecasts →</button>';
   $('reload').onclick=()=>location.reload();
   if(view==='sandbox'&&mode==='forward')paperView()
  }else if(info.error){
   $('notice').hidden=false;$('notice').textContent='Daily refresh could not be verified. Showing the last checked archive through '+day(T.end)+'.'
  }else if(!newer)$('notice').hidden=true;
 }catch{}
}
async function refresh(){
 if(updating)return;
 updating=$('fetch').disabled=$('refresh').disabled=true;$('fetch').textContent='Checking…';lastCheck='Checking prices…';describe();
 if(hosted)session();
 try{
  const rows=hosted?await getJSON('/quotes.json').catch(()=>getJSON(delayedURL)):await getJSON(delayedURL);
  if(!Array.isArray(rows)||rows.length<150)throw Error();
  const events=rows.map(r=>eventFor(r?.symbol,r?.ltp,r?.last_updated,false,r?.previous_close)).filter(Boolean);
  ingest(events);
  lastCheck='Checked at '+npt(Date.now()).slice(11,16)+' NPT. '+events.length+' newer prices received.';
 }catch{lastCheck='Quote update unavailable. Keeping the last dated prices.'}
 updating=$('fetch').disabled=$('refresh').disabled=false;$('fetch').textContent='Check quotes';describe();
 if(view==='sandbox'&&mode==='forward'){paperView();if(!document.querySelector('dialog[open]'))message(lastCheck)}
}
$('refresh').onclick=$('fetch').onclick=refresh;
$('connect').onclick=()=>{
 try{
  const url=new URL($('relay').value);
  if(url.protocol!=='https:'||url.username||url.password||url.search||url.hash)throw Error();
  relay=new EventSource(url.href,{withCredentials:false});$('connect').disabled=true;$('disconnect').disabled=false;
  $('relayState').textContent='Connecting to relay…';
  relay.onopen=()=>{$('relayState').textContent='Connected. Waiting for a recent, dated price.'};
  relay.onmessage=e=>{
   try{
    const d=JSON.parse(e.data),q=eventFor(d.symbol,d.price,d.asof,true);
    if(!q)throw Error();
    ingest([q]);$('relayState').textContent='Received '+q.symbol+' at '+npt(q.time)+' NPT. Source unverified.'
   }catch{$('relayState').textContent='Ignored an invalid, stale or repeated observation.'}
  };
  relay.onerror=()=>{$('relayState').textContent='Relay unavailable. Disconnect to stop retries.'};
 }catch{$('relayState').textContent='Enter an HTTPS event stream URL without secrets or query parameters.'}
};
$('disconnect').onclick=()=>{relay?.close();relay=null;$('connect').disabled=false;$('disconnect').disabled=true;$('relayState').textContent='Disconnected. Last observed prices retained.'};
for(const s of names){
 const q=eventFor(s,...T.firms[s].quote);
 if(q)quotes.set(s,q)
}
const initialQuotes=Array.from(quotes.values());
quotes.clear();ingest(initialQuotes);
evidence();route();describe();
if(hosted)refresh();
setInterval(()=>{if(hosted&&!document.hidden)refresh()},300000);
setInterval(()=>{if(!document.hidden){describe();if(view==='sandbox'&&mode==='forward'){if(completedSince()&&!$('bot').disabled)paperView();else ticket()}if(view==='analysis')forecastCard(data(ticker))}},30000);
