function describeHistory(x){
 // State is known at the origin. A gap in the next observation is never coded flat.
 const state=b=>b.s20==null?null:(b.c>b.s20?'above':'at or below');
 const today=state(x.b);
 if(!today)return empty('There are fewer than 20 linked observations. Earlier examples cannot be compared reliably.');
 let hits=[0,0,0],skipped=0,returns=[],base=[];
 for(let i=0;i+1<x.bars.length;i++){
  const a=x.bars[i],b=x.bars[i+1],side=state(a);
  if(!side)continue;
  if(b.broken){if(side===today)skipped++;continue}
  const r=100*(b.c/a.c-1);
  base.push(r);
  if(side!==today)continue;
  hits[Math.sign(r)+1]++;
  returns.push(r);
 }
 const n=returns.length;
 if(!n)return empty('There are no comparable completed observations for this condition.');
 const share=v=>fmt(100*v/n,1)+'%';
 const rate=base.filter(r=>r>0).length/base.length;
 const line=([l,i,color])=>'<div class="hline"><span>'+l+'</span><div><i style="background:'+color+';width:'+share(hits[i])+'"></i></div><b>'+share(hits[i])+'</b><span>'+hits[i]+'</span></div>';
 return '<p>On '+n+' earlier occasions, '+esc(x.s)+' closed '+today+' its 20-session average, as it did on '+x.last+'. Here is what happened at the next comparable close.</p>'+
 [['Up',2,'#138371'],['Flat',1,'#98acb8'],['Down',0,'#cb655a']].map(line).join('')+
 '<p class="small">Across all '+base.length+' comparable dates with a 20-session average, '+fmt(rate*100,1)+'% rose. We excluded '+skipped+' matching dates with a missing or broken next observation. '+(n<30?'The matching sample is small. ':'')+'These descriptive frequencies use the available history. They do not estimate future returns or account for costs.</p>';
}
