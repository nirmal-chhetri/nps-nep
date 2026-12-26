'use strict';
const assert=require('node:assert/strict'),assess=require('./six.js'),P=require('./paper.js');
const tape={firms:{ABC:{rows:Array.from({length:20},()=>[0,120,130,110,120,10000])},XYZ:{rows:[]}}};
const v={predictions:{ABC:{net:.03,prob:.6}},context:{firms:{ABC:{events:[]}}}};
const row=(cash=100000,reserve=20000)=>assess(tape,v,cash,reserve,.05).rows[0];
assert.equal(row().status,'Watch');
assert.equal(row(30000,20000).status,'Skip');
assert.match(row(40000,20000).reason,/loss allowance/);
assert.throws(()=>row(10,11));
const w=P.create({cash:100000}),a=row(),basis=P.estimate(w,'buy',100,120).gross/100;
assert(P.estimate(w,'sell',100,a.breakEven,basis).net>=a.cost);
assert(P.estimate(w,'sell',100,a.breakEven-.01,basis).net<a.cost);
v.context.firms.ABC.adjustment=true;assert.equal(row().status,'Skip');
v.context=null;assert.equal(row().status,'Skip');
assert.equal(assess(tape,v,100000,0,.05).rows[1].status,'No estimate');
console.log('V6 budget and notice checks passed');
const rows=[
 {s:'AA',name:'Apex',sector:'Bank',chart:.64,study:{net:-.02}},
 {s:'AB',name:'Atlas',sector:'Energy',chart:.73,study:{net:.02}},
 {s:'BB',name:'Bay',sector:'Bank',chart:.45,study:{net:.04}},
 {s:'AD',name:'Delta',sector:'Bank'}
];
const order=(mode,sector='',query='')=>assess.rankedSix(rows,mode,sector,query).map(a=>a.s);
assert.deepEqual(order('rise'),['AB','AA','BB','AD']);
assert.deepEqual(order('net'),['BB','AB','AA','AD']);
assert.deepEqual(order('net','Bank'),['BB','AA','AD']);
assert.deepEqual(order('rise','Bank','ab'),[]);
assert.deepEqual(order('v6','','  AA '),['AA']);
assert.deepEqual(order('v6'),['AA','AB','BB','AD']);
console.log('Sector and rise filters preserve V6 order');

// Run after building to exercise the shipped payload, including filters and CSV.
if(process.argv.includes('--built')){
 const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
 const html=fs.readFileSync(path.join(__dirname,'../public/index.html'),'utf8');
 const bundle=html.split('<script id="bundle" type="application/json">')[1].split('</script>')[0];
 const {v6:research6,tape:T,forecast:F}=JSON.parse(bundle);
 const fields=new Map(),values={sixCash:'100000',sixReserve:'20000',sixRisk:'.05',sixOrder:'v6'};
 function $(key){
  assert.ok(html.includes('id="'+key+'"'),key);
  if(!fields.has(key))fields.set(key,{value:values[key]||'',setAttribute(){},showModal(){this.open=true}});
  return fields.get(key)
 }
 const text=v=>String(v??'—');
 let exported;
 const ctx={window:{},document:{},T,F,research6,Paper:P,$,day:text,esc:text,note:text,line:text,rs:text,
  empty:text,fmt:text,ret:text,pct:text,priceTag:text,table:(headers,body)=>JSON.stringify([headers,body]),
  completedSince:()=>false,laterSession:false,csv:(_,data)=>{exported=data}};
 vm.runInNewContext(fs.readFileSync(path.join(__dirname,'six.js'),'utf8'),ctx);
 ctx.window.Six.show();
 assert.match($('sixMarket').innerHTML,/volatility/);
 assert.match($('sixEvidence').innerHTML,/Recalibrated/);
 for(const mode of ['net','rise','v6']){
  $('sixOrder').value=mode;
  $('sixOrder').onchange();
  $('sixCsv').onclick();
  const [head,...out]=exported;
  assert.equal(out.length,Object.keys(T.firms).length);
  assert.ok(out.every(row=>row.length===head.length));
  const col=head.indexOf({net:'sector_model_net',rise:'chart_rise',v6:'net_fraction'}[mode]);
  assert.ok(Number.isFinite(out[0][col]));
  assert.ok(out.every((row,i)=>!i||row[col]==null||row[col]<=out[i-1][col]));
  assert.ok($('sixRows').innerHTML.includes(out[0][2]));
  if(mode==='rise'){
   $('sixFifth').checked=true;
   $('sixFifth').onchange();
   $('sixCsv').onclick();
   const n=Math.ceil(Object.keys(F.experimental[T.end]).length/5);
   assert.equal(exported.length,n+1);
   assert.equal(exported[n][2],out[n-1][2]);
   $('sixIndustry').value=T.firms[exported[1][2]].sector;
   $('sixIndustry').onchange();
   $('sixCsv').onclick();
   assert.equal(exported.length,1+out.slice(0,n).filter(a=>T.firms[a[2]].sector===$('sixIndustry').value).length);
   $('sixIndustry').value='';
  }
 }
 const s=exported[1][2];
 $('sixIndustry').value=T.firms[s].sector;
 $('sixIndustry').onchange();
 $('sixSearch').value=s;
 $('sixSearch').oninput();
 $('sixRows').onclick({target:{closest:()=>({dataset:{six:s}})}});
 assert.ok($('detailPlan').open);
 assert.match($('detailValues').innerHTML,/Experimental comparison/);
 console.log('Built planner controls, details and export passed')
}
