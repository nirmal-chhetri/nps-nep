'use strict';
// Draw directly from observed bars. Missing or broken links stop every path.
const Plot=(()=>{
 const green='#07846c',red='#c95247',ink='#62737a',blue='#416ab9',gold='#bb7d24',purple='#8550a1',gray='#e5ecec';
 const label=(x,y,t,col=ink,anchor='start',size=11)=>'<text x="'+x+'" y="'+y+'" text-anchor="'+anchor+'" font-size="'+size+'" fill="'+col+'">'+esc(t)+'</text>';
 const line=(x,y,a,b,col=gray,dash='')=>'<line x1="'+x+'" y1="'+y+'" x2="'+a+'" y2="'+b+'" stroke="'+col+'" stroke-dasharray="'+dash+'"/>';
 const box=(x,y,w,h,c)=>'<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" fill="'+c+'"/>';
 const path=(d,c,width=2)=>'<path d="'+d+'" stroke-linecap="round" stroke-linejoin="round" stroke="'+c+'" stroke-width="'+width+'" fill="none"/>';
 function rangeReadout(b){
  if(b.low20==null)return 'The prior range needs 20 linked sessions before this bar.';
  const above=b.c>b.high20,below=b.c<b.low20;
  let status='Inside prior range';
  if(above)status=fmt(100*(b.c/b.high20-1))+'% above prior high';
  if(below)status=fmt(100*(1-b.c/b.low20))+'% below prior low';
  const volume=b.volumeRatio==null?'—':fmt(b.volumeRatio)+'×';
  return '<b class="'+(above?'up':below?'down':'')+'">'+status+'</b>'+
   '<span>Prior 20 · '+fmt(b.low20)+' – '+fmt(b.high20)+'</span>'+
   '<span>Volume · '+volume+' average</span><span>CMF · '+signed(b.cmf20,2)+'</span>';
 }
 function draw(id,values,options={}){
  const el=$(id),W=el.clientWidth,H=el.clientHeight,main=id==='graph',n=values.length;
  if(!W||!H)return;
  if(main)$('rangeReadout').hidden=!options.expert||!n;
  if(!n){el.innerHTML=empty('No daily prices to show.');if(main)$('reader').textContent=$('legend').textContent='';return}
  const expert=main&&options.expert,lower=expert?$('study').value:'none',bottom=H-28;
  const base=lower==='none'?bottom:H*.68,top=10,foot=base-(main?H*.14:0),R=W-60;
  const step=(R-6)/n,x=i=>3+(i+.5)*step,cw=Math.max(.9,Math.min(18,step*.7));
  const end=values.at(-1),color=end.c>=values[0].c?green:red,vol=Math.max(...values.map(b=>b.v));
  const overlays=[],levels=expert&&$('levels').checked;
  if(expert&&$('avg').checked)overlays.push(['s20',blue,'MA 20'],['s50',gold,'MA 50']);
  if(expert&&$('bands').checked)overlays.push(['upper','#77969e','Bands'],['lower','#77969e','']);
  if(expert&&$('vwap').checked)overlays.push(['vwap20',purple,'VWAP 20']);
  if(expert&&$('compare').checked)overlays.push(['benchmark','#7a63d0','NEPSE rebased']);
  if(levels)overlays.push(['high20','#97678a','Prior 20 range'],['low20','#97678a','']);
  const bars=values.map(b=>({...b,benchmark:T.index[b.day]*values[0].c/T.index[values[0].day]}));
  const prices=bars.flatMap(b=>[...options.candle?[b.l,b.h]:[b.c],...overlays.map(([k])=>b[k])]).filter(Number.isFinite);
  const lo=Math.min(...prices),hi=Math.max(...prices),pad=(hi-lo)*.09||Math.max(1,lo*.01);
  const py=p=>top+(hi+pad-p)/(hi-lo+2*pad)*(foot-top);
  let h='',ticks=Math.min(W<500?4:7,n);
  const curve=(key,scale,col,width)=>{
   let d='',last=-1;
   bars.forEach((b,i)=>{
    const v=b[key];
    if(!Number.isFinite(v)){last=-1;return}
    d+=(last===i-1&&i>0&&!b.broken?'L':'M')+x(i).toFixed(2)+' '+scale(v).toFixed(2)+' ';last=i;
   });
   if(d)h+=path(d,col,width)
  };
  const toAxis=v=>fmt(v,hi>9999?0:hi>999?1:2);
  for(let k=0;k<=4;k++){
   const p=lo-pad/2+(hi-lo+pad)*k/4,y=py(p);
   h+=line(0,y,R,y);
   if(Math.abs(py(end.c)-y)>16)h+=label(R+6,y+4,toAxis(p))
  }
  for(let k=0;k<ticks;k++){
   const i=Math.round((n-1)*k/Math.max(1,ticks-1));
   h+=label(x(i),H-5,day(T.cal[bars[i].day],true),ink,k===0?'start':k===ticks-1?'end':'middle',W<440?10:11);
  }
  if(!options.candle){
   h+='<defs><linearGradient id="shade'+id+'" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="'+color+'" stop-opacity=".18"/><stop offset="100%" stop-color="'+color+'" stop-opacity=".01"/></linearGradient></defs>';
   for(let i=0;i<n;){
    const from=i;let d='M'+x(i)+' '+foot;
    do{d+=' L'+x(i)+' '+py(bars[i].c);i++}while(i<n&&!bars[i].broken);
    h+='<path d="'+d+' L'+x(i-1)+' '+foot+'Z" fill="url(#shade'+id+')"/>';
    if(i-from===1)h+='<circle cx="'+x(from)+'" cy="'+py(bars[from].c)+'" r="2" fill="'+color+'"/>';
   }
   curve('c',py,color,2.2);
  }
  bars.forEach((b,i)=>{
   const pos=x(i),clr=b.c>=b.o?green:red;
   if(b.broken&&i)h+=line(pos-step/2,top,pos-step/2,base,'#b28e5c','3 4');
   if(options.candle)h+=line(pos,py(b.h),pos,py(b.l),clr)+box(pos-cw/2,Math.min(py(b.o),py(b.c)),cw,Math.max(1,Math.abs(py(b.o)-py(b.c))),clr);
   if(main){const vh=b.v/vol*(base-foot-7);h+=box(pos-cw/2,base-vh,cw,vh,clr+'64')}
  });
  for(const [k,c] of overlays)curve(k,py,c,1.45);
  const lastY=py(end.c),clr=options.candle?(end.c>=end.o?green:red):color;
  h+=line(0,lastY,R,lastY,clr+'90','3 4')+box(R,lastY-10,60,20,clr)+label(R+30,lastY+4,toAxis(end.c),'white','middle');
  if(!options.candle)h+='<circle cx="'+x(n-1)+'" cy="'+lastY+'" r="4.3" stroke="white" stroke-width="1.7" fill="'+clr+'"/>';
  if(main)h+=label(R+6,base-6,'Vol.');
  let tracks=[];
  if(lower!=='none'){
   tracks={
    rsi:[['rsi','RSI',blue]],macd:[['macd','MACD',blue],['sig','Signal',gold]],
    adx:[['adx','ADX',blue],['plusDI','+DI',green],['minusDI','−DI',red]],
    stoch:[['k','%K',blue],['d','%D',gold]],obv:[['obv','OBV',blue]],
    cmf:[['cmf20','CMF 20',purple]],rvol:[['volumeRatio','Volume × prior 20',blue]],
    rs:[['rs20','Vs NEPSE · 20 (%)',blue]],corr:[['corr20','Corr.',blue]]
   }[lower];
   const data=bars.flatMap(b=>tracks.map(([k])=>b[k])).filter(Number.isFinite);
   const a=base+26,z=bottom;
   h+=line(0,base+6,R,base+6);
   let low=Math.min(...data),high=Math.max(...data),refs=[];
   if(lower==='rsi'||lower==='stoch'){low=0;high=100;refs=lower==='rsi'?[30,70]:[20,80]}
   if(lower==='adx'){low=0;high=Math.max(50,high);refs=[25]}
   if(lower==='corr'){low=-1;high=1;refs=[-1,0,1]}
   if(lower==='cmf'||lower==='rs'){
    high=Math.max(lower==='cmf' ? .1 : 1,Math.abs(low),Math.abs(high));
    low=-high;refs=[low,0,high]
   }
   if(lower==='rvol'){low=0;high=Math.max(2,high);refs=[1,high]}
   if(lower==='macd'){high=Math.max(.01,Math.abs(low),Math.abs(high),...bars.map(b=>b.sig==null?0:Math.abs(b.macd-b.sig)));low=-high;refs=[0]}
   if(lower==='obv')refs=[low,high];
   const sy=v=>z-(z-a)*(v-low)/(high-low||1);
   if(!data.length)h+=label(1,a+16,'More linked sessions needed.');
   else{
    if(lower==='rsi'||lower==='stoch')h+=box(0,sy(refs[1]),R,sy(refs[0])-sy(refs[1]),'#f1f4fc');
    for(const r of refs){
     const tick=lower==='cmf'?fmt(r):lower==='rs'?fmt(r,1)+'%':lower==='rvol'?fmt(r,1)+'×':short(r);
     h+=line(0,sy(r),R,sy(r),'#adbfc8','4 4')+label(R+6,sy(r)+3,tick)
    }
    if(lower==='macd')bars.forEach((b,i)=>{if(b.sig!==null){const v=b.macd-b.sig;h+=box(x(i)-cw/2,Math.min(sy(0),sy(v)),cw,Math.abs(sy(v)-sy(0)),v>0?'#9ad7c4':'#edb2a9')}});
    for(const [k,l,c] of tracks)curve(k,sy,c,1.55);
   }
  }
  el.innerHTML='<svg viewBox="0 0 '+W+' '+H+'" aria-hidden="true">'+h+'<g id="'+id+'Cursor"></g></svg>';
  if(!main)return;
  const countBreak=bars.filter((b,i)=>b.broken&&i).length;
  $('legend').innerHTML=[[null,color,options.candle?'Daily candles':'Close'],...overlays].filter(d=>d[2]).map(([,c,t])=>'<span><i style="background:'+c+'"></i>'+t+'</span>').join('')+(countBreak?'<span>'+countBreak+' breaks</span>':'');
  let focus=n-1;
  function at(i,show=true){
   focus=Math.min(n-1,Math.max(0,i));const b=bars[focus],pos=x(focus);
   if(expert)$('rangeReadout').innerHTML=rangeReadout(b);
   $('reader').innerHTML='<b>'+day(T.cal[b.day])+'</b>'+[...expert||options.candle?[['O',b.o],['H',b.h],['L',b.l]]:[],['Close',b.c],['Vol',b.v],...expert?overlays.filter(a=>a[2]&&a[0]!=='upper'&&a[0]!=='high20').map(([k,c,l])=>[l,b[k],c]):[]].map(([l,v,c])=>'<span style="color:'+(c||ink)+'">'+l+' '+(l==='Vol'?short(v):fmt(v))+'</span>').join('');
   let extra=tracks.map(([k,l,c],j)=>label(j*(W<430?85:110),base+21,l+' '+(k==='obv'?short(b[k]):fmt(b[k])),c)).join('');
   if(show)extra+=line(pos,top,pos,bottom,ink,'4 3')+line(0,py(b.c),R,py(b.c),ink,'3 4')+'<circle cx="'+pos+'" cy="'+py(b.c)+'" r="4" fill="#173942" stroke="white"/>';
   $('graphCursor').innerHTML=extra;
  }
  el.onpointermove=el.onpointerdown=e=>at(Math.floor((e.clientX-el.getBoundingClientRect().left-3)/step));
  el.onpointerleave=()=>at(n-1,false);
  el.onkeydown=e=>{if(['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();at(focus+(e.key==='ArrowLeft'?-1:1))}};
  at(n-1,false)
 }
 function spark(values){
  const a=Math.min(...values),b=Math.max(...values);
  return '<svg viewBox="0 0 150 55">'+path(values.map((v,i)=>(i?'L':'M')+(3+144*i/(values.length-1||1))+' '+(b===a?27:50-44*(v-a)/(b-a))).join(' '),values.at(-1)>=values[0]?green:red)+'</svg>'
 }
 return {draw,spark};
})();
