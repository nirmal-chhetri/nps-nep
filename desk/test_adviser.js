'use strict';
const assert=require('node:assert/strict'),Adviser=require('./adviser.js');
const end='2026-12-18',through='2026-12-17';
const limits={cash:100000,loss:10000,max:240};
const rows=Array.from({length:21},(_,i)=>[i,250,260,240,250,10000]);
const info={events:[],adjustment:false,fund:{date:'2026-11-02',score:80,metrics:{'EPS (NPR)':8}}};
const short={3:[.55,.007],5:[.56,.01],10:[.6,.012]};
const scenarios=()=>[{pooled:false,days:100,n:1000,returns:Array(51).fill(.2),last_exit:through}];
const source={
 tape:{end,cal:rows.map(r=>r[0]),firms:{ABC:{rows}}},
 net:{asof:end,predictions:{[end]:{ABC:short}}},
 v6:{trained:through,context:{asof:end,firms:{ABC:info}},predictions:{ABC:{prob:.5,net:.01}},
     sector:{asof:end,through:{net:through},predictions:{ABC:{net:.012}}}},
 adviser:{through,asof:end,group:{ABC:0},tables:{60:scenarios(),120:scenarios(),240:scenarios()}}
};
const check=(p={},data=source)=>Adviser.decide(data,'ABC',{...limits,...p});
assert.equal(check().days,3);
assert.equal(check({cash:0,loss:0}).answer,'No');
assert.equal(check({loss:1}).answer,'No');
assert.equal(check({cash:2500,loss:500}).checks[0].why,'Over budget');
assert.equal(check({max:15}).answer,'No for now');
assert.equal(Adviser.decide(source,'UNK',limits).days,0);
assert.equal(Adviser.decide(source,'ABC',null).days,0);
assert.equal(Adviser.decide(source,'ABC',limits,true).days,0);
for(const mutate of [
 d=>d.v6.context=null,d=>d.v6.context.asof=through,d=>d.v6.trained='2027-01-01',
 d=>d.adviser.through='2027-01-01',d=>d.v6.context.firms.ABC.fund=null,
 d=>d.v6.context.firms.ABC.fund.date='2025-01-01',d=>d.tape.firms.ABC.rows[3][0]=1,
 d=>d.tape.firms.ABC.rows[20][4]=NaN,d=>d.adviser.group.ABC=null
]){
 const copy=structuredClone(source);mutate(copy);
 assert.equal(check({},copy).answer,'No for now');
}
for(const mutate of [
 d=>d.v6.context.firms.ABC.events.push({category:'Rights shares'}),
 d=>d.v6.context.firms.ABC.adjustment=true,d=>d.v6.context.firms.ABC.fund.score=49,
 d=>d.v6.context.firms.ABC.fund.metrics['EPS (NPR)']=0,
 d=>d.tape.firms.ABC.rows.forEach(r=>r[5]=990)
]){
 const copy=structuredClone(source);mutate(copy);
 assert.equal(check({},copy).answer,'No');
}
short[3][1]=.006;
assert.equal(check({max:3}).answer,'No');
assert.equal(check().days,5);
short[5][0]=.54;
assert.equal(check().days,10);
assert.equal(check().checks[1].why,'Low profit rate');
short[10][1]=0;
assert.equal(check().days,20);
assert.equal(check().choice.qty,100);
source.v6.sector.through.net='2027-01-01';
assert.equal(check().days,60);
source.v6.sector.through.net=through;
assert.equal(check({max:20,cash:20000}).answer,'No');
source.v6.sector.predictions.ABC.net=-.01;
assert.equal(check().days,60);
assert.equal(check().checks[3].why,'Low sector estimate');
const tables=source.adviser.tables;
tables[60][0].returns.fill(-.4,0,7);
assert.equal(check({loss:600}).days,120);
tables[60][0].pooled=true;
tables[120][0].returns.fill(.001);
assert.equal(check().days,240);
tables[240][0].last_exit=end;
assert.equal(check().days,0);
console.log('Adviser screening, costs, risk and all seven horizons passed');

if(process.argv.includes('--built')){
 const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
 const html=fs.readFileSync(path.join(__dirname,'../public/index.html'),'utf8');
 const data=JSON.parse(html.split('<script id="bundle" type="application/json">')[1].split('</script>')[0]);
 new vm.Script(html.split('<script>')[1].split('</script>')[0]);
 const symbols=Object.keys(data.tape.firms),counts={};
 for(const s of symbols){
  const a=Adviser.decide(data,s,limits);
  assert.ok(['Yes','No','No for now'].includes(a.answer));
  assert.equal(Adviser.decide(data,s,limits,true).days,0);
  if(a.answer==='Yes'){
   assert.ok(Adviser.periods.includes(a.days));
   assert.ok(a.choice.cost<=limits.cash&&a.choice.loss<=limits.loss);
  }else assert.equal(a.days,0);
  const key=a.answer+' '+a.days;
  counts[key]=(counts[key]||0)+1;
 }
 console.log(data.tape.end,symbols.length,'stock checks',counts);
 const fields=new Map(),storage=new Map();
 function $(id){
  assert.ok(html.includes('id="'+id+'"'),id);
  if(!fields.has(id))fields.set(id,{dataset:{},hidden:id==='adviceDetails',setCustomValidity(){},
   showModal(){this.open=true},close(){this.open=false},click(){this.onclick()},reset(){},
   setAttribute(k,v){this[k]=v}});
  return fields.get(id);
 }
 const sessionStorage={setItem:(k,v)=>storage.set(k,v),getItem:k=>storage.get(k),removeItem:k=>storage.delete(k)};
 const ctx={window:{},document:{addEventListener(){}},$,sessionStorage,Paper:require('./paper.js'),
  Portfolio:require('./portfolio.js'),T:data.tape,N:data.net,research6:data.v6,adviserData:data.adviser,
  ticker:symbols[0],completedSince:()=>true,laterSession:null,today:()=>data.tape.end,quotes:new Map(),
  npt:()=>'',day:String,rs:String,ret:String,pct:String,table:JSON.stringify,esc:String};
 vm.runInNewContext(fs.readFileSync(path.join(__dirname,'adviser.js'),'utf8'),ctx);
 ctx.window.showAdviser();
 assert.equal($('adviceAnswer').textContent,'No for now');
 $('adviceReview').click();
 assert.ok($('adviceSettings').open);
 $('adviceCash').valueAsNumber=limits.cash;
 $('adviceLoss').valueAsNumber=limits.loss;
 $('adviceMax').value=String(limits.max);
 $('adviceForm').onsubmit({preventDefault(){}});
 assert.equal(storage.size,1);
 $('adviceWhy').click();
 for(const s of symbols){
  ctx.ticker=s;ctx.window.showAdviser();
  const a=Adviser.decide(data,s,limits);
  assert.ok($('adviceTitle').textContent.startsWith(s+' · Historical test'));
  assert.equal($('adviceAnswer').textContent,a.answer);
  assert.equal($('adviceTerm').textContent,a.days?a.days+' trading sessions':'0 days');
  assert.ok($('adviceDetails').innerHTML.includes(a.reason));
 }
 $('adviceReview').click();
 assert.equal($('adviceAnswer').textContent,'No for now');
 ctx.completedSince=()=>false;
 ctx.window.showAdviser();
 assert.ok($('adviceReview').hidden);
 $('adviceClear').click();
 assert.equal(storage.size,0);
 assert.equal($('adviceTerm').textContent,'0 days');
 console.log('Built adviser controls, company selection and stale close handling passed');
}
