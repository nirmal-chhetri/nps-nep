'use strict';
const get=id=>document.getElementById(id);
const {study:S,replay:R,audit:A,studies:P,log,protocol}=JSON.parse(get('payload').textContent);
const fmt=n=>n.toLocaleString('en-US');
const pct=(n,k=1)=>(100*n).toFixed(k)+'%';
const signed=(n,k=5)=>(n>0?'+':n<0?'−':'')+Math.abs(n).toFixed(k);
const esc=t=>String(t).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const line=(label,value)=>'<div class="line"><span>'+label+'</span><b>'+value+'</b></div>';
const table=(h,rows)=>'<div class="scroll"><table><thead><tr>'+h.map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr'+(r.best?' class="best"':'')+'>'+r.map(c=>'<td>'+c+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
const stat=(l,v)=>'<div class="stat"><span>'+l+'</span><b>'+v+'</b></div>';
const outlink=(url,t)=>'<a rel="noreferrer" target="_blank" href="'+esc(url)+'">'+esc(t)+' ↗</a>';
const periodText={development:'2019 – 2020',test:'Jan 2021 – Jun 2022',external:'Sep 2025 – Apr 2026'};
const names={frequency:'Historical frequencies',shared:'Market + sector',company:'Market + sector + company'};
const descriptions={
 development:'An initial improvement appeared here. Only four dates were scored in the second quarter of 2020. This period was used for development.',
 test:'Company history did not beat the market and sector model consistently. On days with a move, it made the probability score worse.',
 external:'With training frozen in June 2022, simple historical frequencies beat both fitted models on this later archive. Ticker identities and publication times remain uncertain.'
};
let period='test', metric='tri',page=0, matching=[];
const save=(file,data,type)=>{
 const a=document.createElement('a'); a.href=URL.createObjectURL(new Blob([data],{type:type||'text/plain;charset=UTF-8'}));a.download=file;
 document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),1500);
};
function csv(file,rows){
 const cell=x=>{let q=String(x);if(typeof x==='string'&&/^[=+@\-\t\r]/.test(q))q="'"+q;return '"'+q.replace(/"/g,'""')+'"'};
 save(file,rows.map(r=>r.map(cell).join(',')).join('\r\n')+'\r\n','text/csv;charset=UTF-8');
}
function nav(){
 let target=location.hash.slice(1);
 if(!['profits','results','replay','data','studies','methods'].includes(target))target='results';
 document.querySelectorAll('.view').forEach(el=>el.hidden=el.id!==target);
 document.querySelectorAll('nav a').forEach(el=>{
   const current=el.hash==='#'+target;
   el.classList.toggle('active',current);
   if(current) el.setAttribute('aria-current','page'); else el.removeAttribute('aria-current');
 });
 window.scrollTo(0,0);
}
window.addEventListener('hashchange',nav);
function bindGroup(id,change){
 get(id).querySelectorAll('button').forEach(btn=>btn.onclick=()=>{change(btn.dataset.id);render()})
}
function selectGroup(id,value){
 get(id).querySelectorAll('button').forEach(btn=>btn.setAttribute('aria-pressed',String(btn.dataset.id===value)));
}
function render(){
 const t=S[period], tri=metric==='tri', m=metric, block=get('block').value;
 selectGroup('windows',period);selectGroup('metric',metric);
 const evaluated=tri?t.n:t.n-t.classes[1];
 get('stats').innerHTML=stat(tri?'Scored observations':'Scored moves',fmt(evaluated))+stat(tri?'Scored symbols':'Full sample symbols',fmt(t.symbols))+stat(tri?'Scored dates':'Full sample dates',fmt(t.dates))+stat('Comparable closes',pct(t.n/t.issued,2));
 const val=k=>t.scores[k+'_'+m];
 const best=Math.min(...Object.keys(names).map(val));
 get('scores').innerHTML=table(['Model','Brier loss'],Object.entries(names).map(([k,name])=>{
    const r=[name+(val(k)===best?'<span class="rank">Lowest loss</span>':''),val(k).toFixed(5)];r.best=val(k)===best;return r;
 }));
 const comp=get('comparator').value, diff=t.intervals[comp+'_'+m], [lo,hi]=diff.blocks[block];
 const extent=Math.ceil(Math.max(Math.abs(lo),Math.abs(hi))*1000)/1000;
 const at=x=>50+46*x/extent;
 const tone=lo>0?'var(--green)':hi<0?'var(--orange)':'var(--blue)';
 get('forest').innerHTML='<div class="line"><span>Loss reduction</span><b>'+signed(diff.delta)+'</b></div>'+
 '<div class="axis" aria-hidden="true"><i class="zero"></i><i class="bound" style="left:'+at(lo)+'%;width:'+(at(hi)-at(lo))+'%;background:'+tone+'"></i><i class="point" style="left:'+at(diff.delta)+'%;background:'+tone+'"></i></div>'+
 '<div class="scale"><span>← Worse</span><span>0</span><span>Better →</span></div>'+
 line('95% interval',signed(lo)+' to '+signed(hi));
 const message=lo>0?'The interval favors including company history.':hi<0?'The interval favors '+(comp==='shared'?'the market and sector model.':'historical frequencies.'):'The interval includes zero, so the difference is inconclusive.';
 get('interpret').textContent=message+' Based on 4,000 resamples of '+block+'-date blocks. The scale follows the interval.';
 get('period').textContent=periodText[period];
 const cls=['Down','Unchanged','Up'],cs=['#476e9c','#bbc6cd','#148572'];
 const filter=tri?[0,1,2]:[0,2];
 get('coverage').innerHTML='<div class="stack" aria-hidden="true">'+filter.map(j=>'<div style="flex:'+t.classes[j]+';background:'+cs[j]+'"></div>').join('')+'</div>'+
 filter.map(j=>line('<i class="bullet" style="background:'+cs[j]+'"></i>'+cls[j],fmt(t.classes[j])+' &nbsp; · &nbsp; '+pct(t.classes[j]/evaluated))).join('')+
 (tri?'':'<span class="hint">'+fmt(t.classes[1])+' unchanged cases set aside. Probabilities rescaled across up and down.</span>');
 get('quality').innerHTML='<h3>Outcome checks</h3>'+line('Eligible observations',fmt(t.issued))+line('Next record missing',fmt(t.status.absent||0))+line('Unusable next record',fmt(t.status.invalid||0))+line('Reference price changed',fmt(t.status.reference||0))+
 '<div class="callout">'+descriptions[period]+'</div>';
 get('hits').innerHTML=Object.entries(names).map(([k,v])=>'<div><span>'+v+'</span><b>'+pct(t.scores[k+'_acc'],2)+'</b></div>').join('');
 const rank=t.ranking;
 get('ranking').innerHTML=table(['Model','Mean AUC','Company advantage','95% interval for advantage'],
 Object.entries(names).map(([k,v])=>{
   const d=rank.comparisons[k], points=z=>signed(100*z,2);
   return [v,pct(rank.means[k],2),d?points(d.delta)+' pp':'—',d?d.interval.map(points).join(' to ')+' pp':'—'];
 }))+'<p class="hint">Equal weight for each of '+rank.dates+' of '+t.dates+' dates with both rises and falls. Advantages are in percentage points (pp). Intervals use 10-date blocks. We added this test after seeing the first results.</p>';
 const values=t.calibration[get('outcome').value];
 const max=Math.max(...values.map(d=>d.n));
 get('cal').innerHTML=table(['Probability band','Cases','Case volume','Mean prediction','Observed rate'],values.map(d=>[
    d.b*10+'–'+(d.b+1)*10+'%',fmt(d.n),'<div class="spark"><span style="width:'+100*d.n/max+'%"></span></div>',pct(d.mean),pct(d.actual)
 ]))+'<p class="note">Three-way predictions grouped by share and date, with one vote per observation. Small groups are noisy. A well-calibrated model has similar predicted and observed rates.</p>';
}
bindGroup('windows',x=>period=x);bindGroup('metric',x=>metric=x);
get('block').onchange=get('comparator').onchange=render;
get('outcome').onchange=render;
get('export').onclick=()=>{
 const rows=[['window','period_start','period_end','model','scored','dates','symbols','brier_3','brier_nonflat','accuracy_3','date_weight']];
 for(const [key,t] of Object.entries({development:S.development,test:S.test,external:S.external,...S.quarterly})){
  for(const k in names)rows.push([key,t.start,t.end,names[k],t.n,t.dates,t.symbols,t.scores[k+'_tri'],t.scores[k+'_move'],t.scores[k+'_acc'],'equal'])
 }
 csv('nepse-historical-scores.csv',rows)
};
function sources(){
 get('archives').innerHTML='<h2>Four public data archives</h2>'+
 table(['Archive and uploader','Raw rows','Recorded dates','Names or symbols','Close outside range','Duplicate keys'],
 Object.values(A.sources).map(s=>[outlink(s.URL,s.person+' · v'+s.version)+'<small>'+s.first+' to '+s.last+'</small>',fmt(s.raw),fmt(s.dates),fmt(s.keys),fmt(s.range_issues),fmt(s.duplicates)]))+
 '<div class="note">Counts overlap across archives. Regmi uses company names. The other archives use symbols. Sapkota has 75 blank placeholders excluded from date and symbol counts. The uploaders’ license labels do not establish upstream redistribution rights.</div>';
 get('closecheck').innerHTML='<p style="margin:14px 0">Sapkota records both a closing price and the last trade. These fields differed at the following rates.</p>'+
 A.ltp.map((r,i)=>line(i?'From 23 Sep 2025':'Before 23 Sep 2025',fmt(r.different)+' / '+fmt(r.n)+' · '+pct(r.different/r.n))).join('')+
 '<p class="note">Consistent with a '+outlink('https://www.sharesansar.com/newsdetail/nepse-to-reintroduce-last-traded-price-as-closing-price-from-tuesday-2025-09-21','reported rule change')+'. This sample alone cannot verify the exact rule for each session.</p><div class="divider"></div>'+
 '<div class="big">'+fmt(A.flips)+' <small>direction labels changed</small></div><p class="note" style="margin-top:8px">Across '+fmt(A.pairs)+' comparable pairs on adjacent archive dates, the next reference differed from the earlier close in '+A.changed+' cases. The cause is unresolved for most of them.</p>';
 get('agreement').innerHTML=table(['Shared archive keys','Same closes','Matched rows','Agreement','Conflict dates'],
 A.joins.map(j=>[esc(j.pair),fmt(j.same),fmt(j.common),pct(j.same/j.common,2),fmt(j.conflict_dates)]))+
 '<div class="note">Common keys can hide missing records. Among Kasichhwa’s 100 symbols in the overlap, Sapkota had '+A.extra+' additional records, '+A.last_only+' on the last date alone. Similar prices may reflect a common upstream source.</div>';
 showEvent();
 [...new Set(S.coverage.map(o=>o.sector))].sort().forEach(s=>get('sector').add(new Option(s,s)));
 searchCoverage();
}
function showEvent(){
 const e=A.events[Number(get('event').value)];
 const change=v=>signed((e.next_close/v-1)*100,2)+'%';
 get('case').innerHTML='<p class="hint">'+e.prior_date+' → '+e.next_date+' &nbsp; · &nbsp; '+e.bonus_percent+'% bonus</p>'+
 line('Previous close','NPR '+e.prior_close.toFixed(2))+line('Adjusted reference','NPR '+e.next_prev_close.toFixed(2))+line('Next close','NPR '+e.next_close.toFixed(2))+
 '<div class="divider"></div>'+line('Using prior close',change(e.prior_close))+line('Using adjusted reference',change(e.next_prev_close))+
 '<p class="note">'+(e.id==='UPCL'?'The sign flips because the bonus changed the price basis.':'The sign stays the same, but the size of the move changes.')+' '+outlink(e.source,'Adjustment notice')+'</p>';
}
get('event').onchange=showEvent;
function searchCoverage(){
 const search=get('filter').value.toLowerCase().trim(),sel=get('sector').value;
 matching=S.coverage.filter(c=>(!sel||c.sector===sel)&&[c.name,c.symbol].join(' ').toLowerCase().includes(search));page=0;drawCoverage();
}
function drawCoverage(){
 const start=page*10,visible=matching.slice(start,start+10);
 get('companies').innerHTML=visible.length?table(['Symbol','Company','Eligible','Scored','Coverage'],visible.map(c=>[esc(c.symbol),esc(c.name)+'<small>'+esc(c.sector)+'</small>',fmt(c.issued),fmt(c.scored),pct(c.scored/c.issued)])):'<p style="margin:12px 0">No matching companies in this historical sample.</p>';
 get('count').textContent=matching.length?(start+1)+'–'+(start+visible.length)+' of '+matching.length+' companies':'0 companies';
 get('prev').disabled=page===0;get('next').disabled=start+10>=matching.length;
}
get('filter').oninput=searchCoverage;get('sector').onchange=searchCoverage;
get('prev').onclick=()=>{page--;drawCoverage()};get('next').onclick=()=>{page++;drawCoverage()};
get('downloadcoverage').onclick=()=>csv('nepse-company-coverage.csv',[['symbol','name','sector','eligible','scored','first_target','last_target'],...matching.map(c=>[c.symbol,c.name,c.sector,c.issued,c.scored,c.start,c.end])]);
function library(){
 const q=get('query').value.toLowerCase().trim(),s=get('scope').value;
 const rows=P.filter(d=>(!s||s===(/^(Mixed|Individual)/.test(d.scope)?'share':'index'))&&Object.values(d).join(' ').toLowerCase().includes(q));
 get('papers').innerHTML=rows.map(d=>'<details><summary><small>'+esc(d.author)+' &nbsp; · &nbsp; '+d.year+' &nbsp; · &nbsp; '+esc(d.scope)+'</small>'+esc(d.title)+'</summary><div class="paper">'+
 Object.entries({period:'Period',target:'Question',evaluation:'Evaluation',benchmark:'Comparison',finding:'Finding',limitation:'Limitation'}).map(([k,label])=>'<b>'+label+'</b><span>'+esc(d[k])+'</span>').join('')+
 '<b>Reference</b><span>'+outlink(d.url,'Original study')+' · '+esc(d.location)+'</span></div></details>').join('')||'<p>No matching papers. Try another term.</p>';
}
get('query').oninput=library;get('scope').onchange=library;
get('repl').onclick=()=>save('replication.txt',log);get('protocol').onclick=()=>save('protocol.md',protocol);
const audit=S.audit;
get('funnel').innerHTML='<p class="note" style="margin:11px 0">Regmi archive, January 2016 to June 2022. Includes training, development and test periods.</p>'+
 [['Archive rows',audit.raw],['Unmapped names',audit.unmapped],['Excluded instruments',audit.excluded_type],['Exact duplicates',audit.exact_duplicates],['Conflicting rows',audit.conflicts],['Failed basic checks',audit.bad_rows],['Valid rows',audit.valid_rows],['Eligible after history checks',audit.eligible]].map(([l,n])=>line(l,fmt(n))).join('')+
 '<p class="note">Sapkota’s later archive has '+fmt(A.sources.bibeksapkota22.late)+' records with a creation date after the trading date. Publication times are unverified.</p>';
get('folds').innerHTML=table(['Period','Last label in fit','First origin','First outcome','Training rows','Eligible','Scored'],[...S.folds,{...S.external.fit,quarter:'Later check'}].map(x=>[x.quarter,x.matured,x.origin,x.first,fmt(x.training),fmt(x.issued),fmt(x.scored)]));
if(location.protocol==='file:')get('package').hidden=true;
nav();render();sources();library();

// The replay reads only derived historical outputs. Outcome codes never enter the filters.
const labels=['Down','Flat','Up','Missing','Invalid','Reference change'];
let replayPage=0, revealed=false;
const fields=['industry','direction','lookup','budget','cap','allowance','vol'];
const costs=r=>Math.ceil(r[5]*500*(10000+Math.round(get('allowance').valueAsNumber*100))/10000);
function updateReplay(){
 const [origin,target,rows]=R[Number(get('origin').value)];
 const cap=get('cap').valueAsNumber, budget=get('budget').valueAsNumber;
 const vol=get('vol').value, s=get('industry').value, q=get('lookup').value.trim().toLowerCase(), move=get('direction').value;
 const budgetSet=get('budget').value!=='';
 const ok=['cap','allowance','budget'].every(k=>get(k).validity.valid)&&Number.isFinite(cap)&&Number.isFinite(get('allowance').valueAsNumber);
 const limit=budgetSet?Math.floor(budget*Math.round(cap*10)/1000):Infinity;
 const rowsHere=ok?rows.filter(r=>{
   const meta=S.coverage[r[0]];
   return (!s||meta.sector===s)&&(!move||r[3]===Number(move))&&(!vol||r[6]<=Number(vol))&&costs(r)<=limit&&
     (!q||(meta.symbol+' '+meta.name).toLowerCase().includes(q));
 }):[];
 const offset=10*replayPage, visible=rowsHere.slice(offset,offset+10);
 get('dayTitle').textContent=origin+' → '+target;
 get('dayInfo').textContent=ok?rowsHere.length+' of '+rows.length+' eligible symbols match'+(budgetSet?' · NPR '+fmt(limit)+' limit per company':' · No budget limit'):'Check the inputs. Use a nonnegative whole-rupee budget and percentages between 0 and 100.';
 get('showMove').textContent=revealed?'Hide next moves':'Reveal next moves';
 get('showMove').disabled=!rowsHere.length;
 get('showMove').setAttribute('aria-pressed',String(revealed));
 get('dayResult').innerHTML='';
 if(revealed&&rowsHere.length){
   const scored=rowsHere.filter(r=>r[4]<3),right=scored.filter(r=>r[3]===r[4]).length;
   get('dayResult').innerHTML='<div class="callout">'+(scored.length?right+' of '+scored.length+' comparable moves predicted correctly. ':'No comparable moves. ')+(rowsHere.length-scored.length)+' unscored. These counts apply only to the current date and filters.</div>';
 }
 const heads=['Company','Prediction','Up','Flat','Down','Volatility','10 shares + allowance'];
 if(revealed)heads.splice(2,0,'Observed');
 get('dayTable').innerHTML=visible.length?table(heads,visible.map(r=>{
    const meta=S.coverage[r[0]], prob=v=>(v/100).toFixed(2)+'%';
    const item=['<b>'+esc(meta.symbol)+'</b><small>'+esc(meta.name)+'</small>',labels[r[3]],prob(r[2]),prob(10000-r[1]-r[2]),prob(r[1]),prob(r[6]),'NPR '+fmt(costs(r))];
    if(revealed)item.splice(2,0,'<span class="'+(r[4]>=3?'hint':r[4]===r[3]?'green':'red')+'">'+labels[r[4]]+'</span>');
    return item
 })):ok?'<div class="callout">No matches on this date. Try another date or adjust the filters.</div>':'';
 get('range').textContent=rowsHere.length?(offset+1)+'–'+(offset+visible.length)+' of '+rowsHere.length:'0 matches';
 get('backDay').disabled=!offset;get('moreDay').disabled=offset+visible.length>=rowsHere.length;
}
function refreshReplay(){replayPage=0;revealed=false;updateReplay()}
R.forEach((r,i)=>get('origin').add(new Option(r[0],String(i))));
[...new Set(S.coverage.map(c=>c.sector))].sort().forEach(s=>get('industry').add(new Option(s,s)));
get('origin').value=String(R.findIndex(row=>row[0]>='2021-01-01'));
for(const id of ['origin',...fields])get(id).addEventListener('input',refreshReplay);
get('clearReplay').onclick=()=>{
 for(const id of fields)get(id).value=id==='cap'?'100':id==='allowance'?'0':'';
 refreshReplay()
};
get('showMove').onclick=()=>{revealed=!revealed;updateReplay()};
get('backDay').onclick=()=>{replayPage--;updateReplay()};
get('moreDay').onclick=()=>{replayPage++;updateReplay()};
refreshReplay();
