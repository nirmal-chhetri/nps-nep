'use strict';
// Local, isolated paper accounts. There is no broker or payment interface.
const key=m=>'nepse-desk:v3:'+m,origins=Object.keys(F.experimental).sort();
const startIndex=T.cal.indexOf(origins[0]);
let mode='replay',side='buy',ledger='positions',playing=null,autoText='',writeIssue=false;
function fresh(m,cash=100000,start=startIndex){
 const state=Paper.create({mode:m,day:start,cash,strict:m==='replay'});
 return {state,curve:[cash],date:m==='replay'?T.cal[start]:null,chosen:ticker,stamp:0,lastAuto:{}}
}
function caution(t){$('storageAlert').hidden=false;$('storageAlert').textContent=t}
function restore(m){
 try{
  const saved=localStorage.getItem(key(m));if(!saved)return fresh(m);
  const o=JSON.parse(saved),s=o.state;
  if(s.mode!==m||s.version!==1||!Array.isArray(o.curve)||!Number.isFinite(Paper.summary(s).equity))throw Error();
  if(m==='replay'){
   if(s.strict&&s.day!==T.cal.indexOf(o.date))throw Error('Calendar changed.');
   if(!s.strict&&!s.orders.length&&!s.clock)return fresh(m,s.start,Math.max(startIndex,T.cal.indexOf(o.date)));
   s.day=T.cal.indexOf(o.date);
   if(s.day<0||s.day>archive||s.clock&&s.clock!==Paper.at(o.date))throw Error();
   if(s.day<startIndex)caution('This saved date is outside the current forecast window. Reset the replay for newer forecasts.');
  }
  return o
 }catch{caution('A saved practice account could not be loaded. This tab is using temporary balances. Reset this account to save again.');const o=fresh(m);o.invalid=true;return o}
}
const wallets={replay:restore('replay'),forward:restore('forward')};
const account=(m=mode)=>wallets[m].state;
function save(m=mode){
 const o=wallets[m];if(o.invalid)return;
 if(m==='replay')o.date=T.cal[o.state.day];
 try{localStorage.setItem(key(m),JSON.stringify(o))}catch{writeIssue=true;caution('Storage is unavailable. Keep this page open or save a CSV before leaving.')}
}
function commit(s,sample=false){
 const o=wallets[s.mode];
 o.state=s;
 if(sample)o.curve=[...o.curve,Paper.summary(s).equity].slice(-501);
 save(s.mode);
}
window.addEventListener('storage',e=>{
 for(const m of ['replay','forward'])if(e.key===key(m)){
  stop();wallets[m]=restore(m);
  if(view==='sandbox'&&m===mode){clearTicket();paperView();message('Account updated in another tab.')}
 }
});
function clock(s=account()){return s.mode==='replay'?Paper.at(T.cal[s.day]):Date.now()}
function reference(){
 if(mode==='forward'){
  const saved=account().marks[ticker],q=quotes.get(ticker);
  return !q||saved?.time>q.time?saved:q
 }
 const s=account(),b=data(ticker).bars.findLast(z=>z.day===s.day);
 if(b)return {symbol:ticker,price:b.c,time:clock(),source:'Replay close',broken:b.broken}
}
const message=(t='',bad=false)=>{$('orderMsg').textContent=t;$('orderMsg').classList.toggle('error',bad)};
function stop(){if(playing!==null)clearInterval(playing);playing=null;$('rule').disabled=false;$('play').textContent='Play'}
function clearTicket(){stop();$('budgetBtn').hidden=false;$('bot').checked=false;autoText='';side='buy';$('qty').value='10';$('budgetBox').hidden=true;$('budgetBtn').setAttribute('aria-expanded','false');$('budget').value='';$('sizeResult').textContent='';message()}
function accountChart(){
 const end=mode==='replay'?account().day:archive,values=data(ticker).bars.filter(b=>b.day<=end).slice(-40);
 Plot.draw('paperGraph',values,{});
}
function currentSignal(){
 const replay=mode==='replay',i=replay?account().day:archive;
 return (!replay&&completedSince())?null:dateOdds(ticker,i)
}
function entry(s,direction,qty){
 const q=reference();if(!q)throw Error('No usable price on this date.');
 if(mode==='replay'&&s.day>=archive)throw Error('Replay finished. Reset to try again.');
 if(mode==='forward'&&(Date.now()-q.time>72*3600000||q.time>Date.now()))throw Error('This quote is too old or its clock is ahead. Wait for an update.');
 return Paper.submit(s,{...q,side:direction,qty},clock())
}
function ticket(){
 $('qty').setCustomValidity('');
 const s=account(),qty=$('qty').valueAsNumber,ref=reference();switchGroup('sides',side);
 $('order').textContent='Queue practice '+side;$('order').disabled=true;
 $('fillRule').textContent=mode==='replay'?(s.strict?'Tries the next open. Thin or single-price sessions can block a fill. Shares and sale cash take two trading days to settle.':'Legacy replay uses the next recorded open. Reset for settlement checks.'):'Waits for a newer quote observed after this order. Delayed prices may take hours to update.';
 try{
  if(!ref)throw Error('No quote for this session. No order can fill.');
  if(!$('qty').validity.valid||!qty)throw Error('Use shares in groups of 10.');
  const r=Paper.estimate(s,side,qty,ref.price,s.positions[ticker]?.basis||0);
  $('estimate').innerHTML=line('Current price',rs(ref.price))+line('Est. fees & tax',rs(r.fee+r.tax))+line(side==='buy'?'Est. total cost':'Est. cash back',rs(r.net));
  if(side==='buy'){
   const basis=r.gross/qty,price=ref.price;
   let lo=Math.floor(price*100),hi=Math.ceil((price+100)*200);
   while(lo+1<hi){const mid=Math.floor((lo+hi)/2);if(Paper.estimate(s,'sell',qty,mid/100,basis).net>=r.net)hi=mid;else lo=mid}
   $('estimate').innerHTML+=line('Est. break-even sale price',rs(hi/100))
  }
  try{entry(s,side,qty);$('order').disabled=false}catch(e){$('estimate').innerHTML+=empty(e.message)}
 }catch(e){$('estimate').innerHTML=empty(e.message)}
}
function chosenRule(){return mode==='replay'&&account().strict?$('rule').value:'turn'}
function horizonFor(role){return role==='rank'?5:Number(role.slice(3))}
function algorithm(){
 const s=account(),o=wallets[mode],sesh=mode==='replay'?T.cal[s.day]:T.end,prob=currentSignal();
 const role=chosenRule(),fixed=role!=='turn';
 if(!prob&&!fixed)return 'No forecast. Waiting.';
 if(mode==='replay'&&s.day===archive)return 'End of replay.';
 if(o.lastAuto[ticker]===sesh)return 'Already checked this closing date.';
 const pctCut=parseInt($('threshold').value)/100;
 const h=s.positions[ticker];
 if(s.orders.some(a=>a.status==='pending'&&a.symbol===ticker))return 'Waiting for an existing order.';
 const horizon=horizonFor(role),pair=Policy.pairFor(N,sesh,ticker,role,horizon);
 const direction=fixed?Policy.act({position:h,day:s.day,last:archive,horizon,pair,cut:pctCut}):Strategy.decide(prob,h,pctCut);
 if(fixed&&!h&&s.day+1+horizon>archive)return 'Too few days left for both fills.';
 if(!direction)return 'No change for this date.';
 try{
  const qty=direction==='buy'?(fixed?10:$('qty').valueAsNumber):h.qty;
  if(qty>1e7)throw Error('Choose a smaller practice order.');
  const out=entry(s,direction,qty);
  o.lastAuto[ticker]=sesh;
  commit(out);
  return 'Queued a practice '+direction+' of '+fmt(qty,0)+' shares.';
 }catch(e){return e.message}
}
const stockBtn=s=>'<button class="tickerLink" data-symbol="'+esc(s)+'">'+esc(s)+'</button>';
function ledgerView(){
 const s=account(),u=Paper.summary(s),rows=u.positions;
 switchGroup('ledgers',ledger);
 $('pending').innerHTML=u.pending.map(p=>'<div class="row"><span>Pending · '+esc(p.side)+' '+fmt(p.qty,0)+' '+esc(p.symbol)+'</span><button class="quiet" data-cancel="'+p.id+'">Cancel</button></div>').join('')+u.warnings.map(s=>empty(s)).join('');
 let html;
 if(ledger==='positions')html=rows.length?table(['Symbol','Shares','Available to sell','Avg. paid','Last mark','Value','Open profit / loss','Mark time · NPT'],rows.map(p=>[stockBtn(p.symbol),fmt(p.qty,0),fmt(p.available,0),rs(p.cost/p.qty),rs(p.price),rs(p.value),'<span class="'+tone(p.unrealized)+'">'+rs(p.unrealized)+'</span>',npt(p.time).slice(0,16)])):empty('No shares held. Queue a buy or let the model test a rule.');
 if(ledger==='orders')html=s.orders.length?table(['Share','Order time · NPT','Side','Shares','Reference','Status','Notes'],s.orders.slice().reverse().map(p=>[stockBtn(p.symbol),npt(p.time),esc(p.side),fmt(p.qty,0),rs(p.price),esc(p.status),esc(p.reason||p.source)])):empty('No practice orders yet.');
 if(ledger==='fills')html=s.fills.length?table(['Share','Filled · NPT','Side','Shares','Fill price','Fees','Tax','Cash change','Source'],s.fills.slice().reverse().map(f=>[stockBtn(f.symbol),npt(f.time),esc(f.side),fmt(f.qty,0),fmt(f.price,3),fmt(f.fee),fmt(f.tax),rs(f.cashFlow),esc(f.source)])):empty('No completed trades yet.');
 $('history').innerHTML=html+'<p class="muted">Starting balance '+rs(s.start)+' · Reserved '+rs(u.reserved)+(s.strict?' · Awaiting settlement '+rs(u.unsettledCash):'')+' · Realized '+rs(u.realized)+' · Unrealized '+rs(u.unrealized)+' · Fees '+rs(u.fees)+' · Tax '+rs(u.taxes)+'</p>';
 $('export').disabled=!s.fills.length
}
function paperView(){
 const s=account(),u=Paper.summary(s),replay=mode==='replay',ended=replay&&s.day===archive,q=reference();
 switchGroup('modes',mode);$('advanceBox').hidden=!replay;$('fetch').hidden=replay;
 $('step').disabled=$('play').disabled=ended;$('bot').disabled=ended||(!replay&&completedSince());if($('bot').disabled)$('bot').checked=false;
 const vals=[['Account value',u.equity],['Cash available',u.available],['Shares held',u.value],['Profit / loss',u.pnl]];
 $('totals').innerHTML=vals.map(([k,v],i)=>'<div><div class="muted">'+k+'</div><div class="balance '+(i===3?tone(v):'')+'">'+rs(v)+'</div></div>').join('');
 $('curve').innerHTML=Plot.spark(wallets[mode].curve.length>1?wallets[mode].curve:[s.start,u.equity]);
 $('curve').title='Practice account value over time';
 $('paperDate').textContent=replay?'Replay · '+day(T.cal[s.day]):q?q.source+' · '+npt(q.time)+' NPT':'Waiting for a dated quote';
 $('paperPrice').textContent=ticker+'  '+rs(q?.price);
 document.querySelector('#ticket .symbol').textContent=ticker;
 accountChart();
 const p=currentSignal(),role=chosenRule(),fixed=role!=='turn',h=horizonFor(role),item=s.positions[ticker];
 $('planControls').hidden=!s.strict;
 $('cutLabel').hidden=role==='rank';
 $('finishGame').disabled=ended||!$('bot').checked;
 $('rule').disabled=playing!==null;
 const label='<p class="muted">'+(replay?'Daily closes through '+day(T.cal[s.day]):'Daily chart through '+day(data(ticker).last))+'</p>';
 const chance=Policy.quote(N,T.cal[s.day],ticker,h),rank=Policy.ranked(N,T.cal[s.day],ticker);
 let info='';
 if(ended){
  const got=s.fills.filter(x=>x.side==='sell').length;
  info=note('<b>Replay finished.</b> '+(s.fills.length?got+' completed trades · '+priceTag(u.pnl)+' profit or loss · '+u.positions.length+' open holdings.':'No trades filled. Cash stayed unchanged.')+' Reset to try another rule.');
 }else if(fixed){
  if(chance){
   const summary='<b>'+h+'-day estimate</b> · '+pct(chance[0])+' chance of profit · '+ret(chance[1])+' after costs';
   const action=role==='rank'?(rank?.rank<=rank?.limit?'Inside':'Outside')+' the top 10% · '+rank?.rank+' of '+rank?.count:
    Policy.eligible(chance,parseInt($('threshold').value)/100)?'The entry rule passes.':chance[1]<=0?'Wait. Estimated return is negative or zero.':'Wait. The chance of profit is below the minimum.';
   info='<p>'+summary+'</p>'+(!item?'<p>'+action+'</p>':'')
  }else info=empty('No eligible forecast for this date.');
  if(item){
   const days=item.firstDay+h-s.day;
   info+='<p>'+(item.blocked||item.warning?'Price interrupted. Review holdings.':days<=1?'The exit is due at the next available open.':'Planned exit in '+days+' trading days.')+'</p>';
  }
 }else info=p?'<p><b>Experimental next close</b> · Up '+pct(p[2])+' · Flat '+pct(p[1])+' · Down '+pct(p[0])+'</p>':empty(!replay&&completedSince()?'Waiting for the next verified daily close.':'No comparable forecast for this share and date.');
 $('modelNote').innerHTML=label+info;
 const ruleText=fixed?(role==='rank'?'Exploratory. Buys even with a negative estimate if the share ranks in the top 10%.':'Buys only when the estimated return is positive and the profit chance reaches the minimum.')+' Uses 10 shares and tries to sell the whole position after '+h+' sessions.':('Buys the selected quantity if the up chance reaches the minimum and sells the holding if the down chance reaches it.'+(replay?'':' Uses delayed quotes. This mode has no settlement simulation.'));
 $('botText').textContent=($('bot').checked&&autoText?autoText+' ':'')+ruleText+(replay&&!s.strict?' Legacy replay. Reset the account to enable the new rules.':'');
  ticket();ledgerView()
}
function advance(fast=false){
 const s=account();
 if(mode!=='replay'||s.day>=archive){stop();return}
 try{
  const before=s.fills.length;
  if($('bot').checked)autoText=algorithm();
  const next=Paper.advance(account(),T);
  if(fast){wallets.replay.state=next;wallets.replay.curve.push(Paper.summary(next).equity);return true}
  commit(next,true);
  const fills=next.fills.slice(before);
  if(fills.length)message(fills.map(f=>f.side+' '+fmt(f.qty,0)+' '+f.symbol+' at '+rs(f.price)).join(' · '));
  else message(next.orders.filter(o=>o.closedAt===next.clock||o.closedAt===next.clock-14400000).map(o=>o.reason).filter(Boolean).join(' '));
  if(next.day===archive){stop();$('bot').checked=false}
  paperView()
 }catch(e){stop();message(e.message,true)}
}
$('finishGame').onclick=()=>{
 stop();
 if(mode!=='replay'||!$('bot').checked)return;
 const before=account().fills.length;
 while(account().day<archive){if(!advance(true))break}
 save();$('bot').checked=false;autoText='';paperView();
 if(account().day===archive)message('Run complete. '+(account().fills.length-before)+' new fills. See Trades for details.')
};
$('rule').onchange=()=>{stop();autoText='';message();$('bot').checked=false;paperView()};
$('play').onclick=()=>{if(playing!==null){stop();return}$('rule').disabled=true;$('play').textContent='Pause';playing=setInterval(()=>advance(),1500)};
$('step').onclick=()=>{stop();advance()};
$('bot').onchange=()=>{autoText='';if($('bot').checked&&mode==='forward')autoText=algorithm();paperView()};
$('threshold').onchange=()=>{autoText='';paperView()};
group('modes',v=>{if(v!==mode){mode=v;clearTicket();paperView()}});
group('sides',v=>{side=v;$('budgetBtn').hidden=v!=='buy';$('budgetBox').hidden=true;$('budgetBtn').setAttribute('aria-expanded','false');message();ticket()});
$('budgetBtn').onclick=()=>{
 $('budgetBox').hidden=!$('budgetBox').hidden;$('budgetBtn').setAttribute('aria-expanded',String(!$('budgetBox').hidden));
 if(!$('budgetBox').hidden){$('sizeResult').textContent='';$('budget').focus()}
};
$('applyBudget').onclick=()=>{
 const s=account(),raw=$('budget').valueAsNumber,q=reference(),out=$('sizeResult');
 if(!Number.isFinite(raw)||!$('budget').validity.valid){out.textContent='Enter a whole rupee amount from 1 to 100,000,000.';return}
 if(!q){out.textContent='No price for this day.';return}
 const cap=Math.min(raw,Paper.summary(s).available);
 const n=Strategy.size(s,q.price,cap);
 if(!n){$('qty').value='';ticket();out.textContent='Even 10 shares exceed this amount after costs.';return}
 $('qty').value=n;ticket();message();
 out.textContent='At this price, '+fmt(n,0)+' shares fit within '+rs(cap)+'. Check each order. A later price may change the cost. This sets quantity once.';
};
$('budget').onkeydown=e=>{if(e.key==='Enter')$('applyBudget').click()};
group('ledgers',v=>{ledger=v;ledgerView()});
$('qty').oninput=()=>{$('sizeResult').textContent='';message();ticket()};
for(const k of ['minus','plus'])$(k).onclick=()=>{$('sizeResult').textContent='';$('qty').value=Math.max(10,Math.floor((+$('qty').value||0)/10)*10+(k==='minus'?-10:10));message();ticket()};
$('order').onclick=()=>{
 try{const s=entry(account(),side,$('qty').valueAsNumber);commit(s);message('Queued. You can cancel before the next price.');paperView()}catch(e){message(e.message,true)}
};
$('pending').onclick=e=>{
 const btn=e.target.closest('[data-cancel]');if(!btn)return;
 try{commit(Paper.cancel(account(),Number(btn.dataset.cancel),clock()));message('Order cancelled.');paperView()}catch(e){message(e.message,true)}
};
for(const iso of origins.slice(0,-1))$('first').add(new Option(day(iso),T.cal.indexOf(iso)));
$('newGame').onclick=()=>{
 stop();$('initial').value=account().start;$('first').value=startIndex;
 $('startField').hidden=mode!=='replay';$('resetText').textContent='Replace this '+(mode==='replay'?'replay':'quote-following')+' balance and clear its orders and trades. The other practice account stays unchanged.';
 $('resetWarning').textContent='';$('resetBox').showModal()
};
$('reset').onclick=()=>{
 const cash=$('initial').valueAsNumber;
 if(!$('initial').validity.valid||!Number.isFinite(cash)){$('resetWarning').textContent='Enter 100 to 100,000,000 whole rupees.';return}
 wallets[mode]=fresh(mode,cash,+$('first').value);save();clearTicket();ledger='positions';$('resetBox').close();paperView();
};
$('export').onclick=()=>{
 const fields=['id','symbol','side','qty','raw','price','fee','tax','cashFlow','cash','realized','source'];
 csv('nepse-practice-'+mode+'.csv',[['mode','fill_time_NPT',...fields],...account().fills.map(f=>[mode,npt(f.time),...fields.map(k=>f[k])])])
};
$('rules').innerHTML='<p><b>Replay</b> starts with Rs 100,000 of pretend money. Choose Reset account to change the budget and start date. The chart, account, forecast and order reference use only the current replay date and earlier records. The next opening price is simulated from daily bars. Missing bars or suspected price adjustments cancel affected orders. A data check uses the next completed candle, so results are retrospective.</p><p><b>Follow quotes</b> has a separate balance. An order needs a price timestamp later than submission. A newer quote may take hours or days. An authorized relay can supply faster updates. Neither quotes nor replay imply an executable price.</p><p><b>Model trades</b> apply to the selected company only. After costs uses the next open, then exits 3, 5 or 10 trading days later. Top 10% uses the five-day mean return rank, including potentially negative estimates. Both modes buy 10 shares regardless of the manual ticket. The direction rule uses the former next-close blend and the quantity in the ticket. Fixed holding rules sell the full position, including manual shares, from the date of the oldest remaining purchase. Late, unfilled exits are retried when eligible. A fixed holding rule will skip new entries too close to the end of the replay. Replay checks the rule before each advance. A weak or missing forecast skips the order. Changing company or mode turns automatic trading off. The minimum chance is an adjustable practice rule, never a validated trading threshold.</p><p><b>Costs</b> include 0.2% slippage per side, 0.24–0.36% commission (Rs 10 minimum), 0.015% transaction charge, Rs 25 per transfer and 10% assumed tax on positive sale gains. New replays allow at most 1% of daily share volume, require multiple prices and use two trading sessions as a settlement proxy. Actual execution and settlement dates can differ. Older saved accounts keep their original rules until you reset. The quote-following mode uses immediate settlement and lacks daily liquidity checks. Break-even estimates assume the displayed price at entry, with slippage, fees and tax. No dividends, short selling, borrowing or real funds. Held shares are valued before future sale costs. Accounts are stored in this browser. Keep a copy of trade history before clearing browser data.</p>';
