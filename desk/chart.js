'use strict';
// A candle represents a recorded daily bar. Gaps interrupt curves and are marked.
function paint(x,count){
 const plot=$('viz'), bars=x.bars.slice(-count), n=bars.length;
 if(!n){plot.innerHTML='<p>No valid bars.</p>';return}
 const W=plot.clientWidth,H=plot.clientHeight;
 if(!W||!H)return;
 const blue='#3866b6',orange='#c18b31',green='#078773',red='#cf564c',ink='#536979',gray='#e5ebef';
 const w=W-57,top=14,base=H*.56,vol=H*.70,mid=vol+24,end=H-24,step=(w-6)/n;
 const xx=i=>4+(i+.5)*step, cw=Math.max(.85,Math.min(17,step*.67));
 const avg=$('avg').checked,bb=$('bb').checked,levels=$('levels').checked;
 const keys=['h','l',...(avg?['s20','s50']:[]),...(bb?['upper','lower']:[])];
 const vals=bars.flatMap(b=>keys.map(k=>b[k])).concat(levels?[x.roof,x.floor]:[]).filter(Number.isFinite);
 const hi=Math.max(...vals),lo=Math.min(...vals),pad=(hi-lo)*.07||1;
 const py=v=>base-(base-top)*(v-lo+pad)/(hi-lo+2*pad);
 const maxV=Math.max(...bars.map(b=>b.v)), yy=b=>vol-b.v/maxV*(vol-base-12);
 const text=(x,y,v,color=ink,anchor='start',size=11)=>'<text x="'+x+'" y="'+y+'" fill="'+color+'" text-anchor="'+anchor+'" font-size="'+size+'">'+v+'</text>';
 const line=(a,b,c,d,color,width=1,dash='')=>'<line x1="'+a+'" x2="'+c+'" y1="'+b+'" y2="'+d+'" stroke="'+color+'" stroke-width="'+width+'" stroke-dasharray="'+dash+'"/>';
 const rect=(a,b,c,d,color)=>'<rect x="'+a+'" y="'+b+'" width="'+c+'" height="'+d+'" fill="'+color+'"/>';
 let html='';
 function path(k,y,col,stroke=1.6){
  let d='',draw=false;
  bars.forEach((b,i)=>{if(b.broken)draw=false;
   if(!Number.isFinite(b[k])){draw=false;return}
   d+=(draw?'L':'M')+xx(i).toFixed(2)+' '+y(b[k]).toFixed(2)+' ';draw=true});
  if(d)html+='<path d="'+d+'" fill="none" stroke="'+col+'" stroke-width="'+stroke+'"/>';
 }
 for(let k=0;k<=4;k++){
  const p=lo+(hi-lo)*k/4;
  html+=line(0,py(p),w,py(p),gray)+text(w+6,py(p)+4,fmt(p,hi>999?0:1));
 }
 const ticks=Math.min(W<480?4:7,n);
 for(let k=0;k<ticks;k++){
  const i=Math.round((n-1)*k/Math.max(1,ticks-1)), pos=xx(i);
  html+=line(pos,top,pos,end,gray,.7)+text(pos,H-4,T.cal[bars[i].day].slice(5),ink,k===0?'start':k===ticks-1?'end':'middle');
 }
 if(bb){path('upper',py,'#95aabb',1.2);path('lower',py,'#95aabb',1.2)}
 if(levels&&x.roof!=null)for(const v of [x.roof,x.floor])html+=line(0,py(v),w,py(v),'#9b5d96',1.4,'5 4');
 bars.forEach((b,i)=>{
  const c=b.c>=b.o?green:red,pos=xx(i);
  if(b.broken&&i>0)html+=line(pos-step/2,top,pos-step/2,end,'#d1ad76',1,'2 4');
  html+=line(pos,py(b.h),pos,py(b.l),c)+rect(pos-cw/2,Math.min(py(b.o),py(b.c)),cw,Math.max(1,Math.abs(py(b.c)-py(b.o))),c);
  html+=rect(pos-cw/2,yy(b),cw,Math.max(1,vol-yy(b)),c+'73')
 });
 if(avg){path('s20',py,blue);path('s50',py,orange)}
 const last=bars.at(-1),close=py(last.c),clr=last.m>=0?green:red;
 html+=line(0,close,w,close,clr,.8,'3 4')+rect(w,close-10,57,20,clr)+text(w+28,close+4,fmt(last.c,hi>9999?1:2),'#fff','middle',10);
 html+=line(0,vol,w,vol,gray)+text(w+6,vol-9,'VOL');
 if($('lower').value==='rsi'){
  const ry=v=>end-(end-mid)*v/100;
  html+=rect(0,ry(70),w,ry(30)-ry(70),'#f1f4fb');
  for(let v of [30,70])html+=line(0,ry(v),w,ry(v),'#b8c6da',1,'5 3')+text(w+6,ry(v)+4,v);
  path('rsi',ry,blue);
  html+=text(2,mid,'RSI 14   '+fmt(last.rsi),blue)
 }else{
  const a=Math.max(.01,...bars.flatMap(b=>[Math.abs(b.macd||0),Math.abs(b.sig||0),b.sig==null?0:Math.abs(b.macd-b.sig)]));
  const my=v=>(mid+end)/2-(end-mid)*v/(2*a);
  html+=line(0,my(0),w,my(0),gray)+text(w+6,my(0)+4,'0');
  bars.forEach((b,i)=>{if(b.sig!=null){const v=b.macd-b.sig;html+=rect(xx(i)-cw/2,Math.min(my(0),my(v)),cw,Math.abs(my(0)-my(v)),v>0?'#86c8ba':'#e5a69c')}});
  path('macd',my,blue);path('sig',my,orange);
  html+=text(2,mid-4,'MACD  '+fmt(last.macd),blue)+text(118,mid-4,'Signal  '+fmt(last.sig),orange);
 }
 plot.innerHTML='<svg viewBox="0 0 '+W+' '+H+'" aria-hidden="true">'+html+'<g id="cursor"></g></svg>';
 let focus=n-1;
 function at(i,show=true){
  focus=Math.max(0,Math.min(i,n-1));const b=bars[focus];
  $('ohlc').innerHTML='<b>'+T.cal[b.day]+'</b>'+[['O',b.o],['H',b.h],['L',b.l],['C',b.c],['Vol',b.v],...avg?[['MA20',b.s20],['MA50',b.s50]]:[]].map(([l,v])=>'<span style="color:'+(l==='MA20'?blue:l==='MA50'?orange:ink)+'">'+l+' '+(l==='Vol'?short(v):fmt(v))+'</span>').join('');
  $('cursor').innerHTML=show?line(xx(focus),top,xx(focus),end,ink,1,'4 3')+'<circle cx="'+xx(focus)+'" cy="'+py(b.c)+'" r="4" fill="#132f42" stroke="white"/>':'';
 }
 plot.onpointermove=plot.onpointerdown=e=>at(Math.floor((e.clientX-plot.getBoundingClientRect().left-4)/step));
 plot.onpointerleave=()=>at(n-1,false);
 plot.onkeydown=e=>{if(['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();at(focus+(e.key==='ArrowLeft'?-1:1))}};
 at(n-1,false);
 $('barNote').textContent=n+' bars · '+bars.filter((b,i)=>i&&b.broken).length+' breaks';
}
