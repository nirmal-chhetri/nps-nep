'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs'),vm=require('node:vm');
const Engine=require('./engine.js'), P=require('./paper.js');
const t=P.at('2025-01-12'),amount=v=>Math.sign(v)*Math.round(Math.abs(v)*100+1e-7);
const json=s=>JSON.parse(JSON.stringify(s));
const account=(cash=50000)=>P.create({mode:'forward',cash,slip:0,tax:.10});
const quote=(price,time,symbol='AAA',source='Delayed snapshot')=>({symbol,price,time,source});
const order=(side,qty,price,time,symbol='AAA')=>({...quote(price,time,symbol),side,qty});
function check(s){
 assert.deepEqual(json(s),s);
 const a=P.summary(s);
 assert.equal(amount(s.start+a.realized+a.unrealized),amount(a.equity));
 assert.equal(amount(s.start+s.fills.reduce((n,f)=>n+f.cashFlow,0)),amount(s.cash));
 assert.equal(amount(s.cash),amount(a.available+a.reserved));
 assert.ok(a.available>=0);
 assert.ok(a.positions.every(p=>p.available>=0&&p.qty>=10&&p.qty%10===0));
 assert.equal(new Set(s.fills.map(f=>f.id)).size,s.fills.length);
 for(const f of s.fills){
  const o=s.orders.find(o=>o.id===f.id);
  assert.equal(o.status,'filled');
  assert.ok(f.time>o.time);
  assert.equal(amount(f.fee),amount(Engine.fees(f.gross,f.side==='sell')));
 }
}
assert.equal(new Date(t).toISOString(),'2025-01-12T09:15:00.000Z');
assert.throws(()=>P.at('2025-02-29'));
for(const cash of [-100,0,Infinity,NaN,0.0001,'1000'])assert.throws(()=>account(cash));
for(const opts of [{tax:-.01},{tax:1.1},{slip:.11},{slip:-.1},{mode:'real'},{mode:'replay',day:-1}]){
 assert.throws(()=>P.create({cash:500,...opts}));
}
for(const qty of [0,-10,1,15,10.01,Infinity,'10'])assert.throws(()=>P.submit(account(),order('buy',qty,100,t),t));
for(const symbol of ['__proto__','<script>','','A/B'])assert.throws(()=>P.submit(account(),order('buy',10,100,t,symbol),t));
for(const bad of [NaN,Infinity,-1,0])assert.throws(()=>P.tick(account(),quote(bad,t),t));
for(const bad of [undefined,0,Infinity,'2025',t+1,t/1000,t+.1])assert.throws(()=>P.tick(account(),quote(100,bad),t));
assert.throws(()=>P.tick(account(),quote(100,t)));
assert.throws(()=>P.submit(account(),order('buy',10,100,t+1),t));
assert.throws(()=>P.submit(account(),order('sell',10,100,t),t));
assert.throws(()=>P.submit(account(1035.14),order('buy',10,100,t),t));
// Price age and receipt time are different. A delayed old trade cannot fill a new order.
const base=account(),snapshot=json(base);
let s=P.submit(base,order('buy',10,100,t-5000),t);
assert.deepEqual(base,snapshot);
assert.equal(s.orders[0].time,t);
assert.equal(s.orders[0].referenceTime,t-5000);
assert.equal(P.summary(s).reserved,1035.15);
assert.equal(P.summary(s).available,48964.85);
assert.equal(s.cash,base.cash);
const queued=json(s);
s=P.tick(s,quote(95,t-10),t+1);
s=P.tick(s,quote(97,t),t+2);
assert.equal(s.fills.length,0);
assert.equal(P.tick(s,quote(777,t),t+4),s);
assert.equal(P.tick(s,quote(999,t-1),t+5),s);
assert.throws(()=>P.submit(s,order('buy',10,98,t),t+5));
s=P.tick(s,quote(99,t+1,'BBB'),t+6);
assert.equal(s.fills.length,0);
const before=json(s);
s=P.tick(s,quote(100,t+1,'AAA','Practice relay'),t+7);
assert.equal(before.orders[0].status,'pending');
assert.deepEqual(P.tick(json(before),quote(100,t+1,'AAA','Practice relay'),t+7),s);
assert.equal(P.tick(s,quote(101,t+1),t+8),s);
assert.equal(s.fills.length,1);
assert.equal(s.fills[0].source,'Practice relay');
assert.equal(s.positions.AAA.cost,1035.15);
assert.equal(s.positions.AAA.basis,100);
assert.equal(P.summary(s).pnl,-35.15);
assert.equal(P.summary(s).reserved,0);
assert.throws(()=>P.cancel(s,1,t+10));
assert.throws(()=>P.submit(s,order('sell',10,100,t),t));
check(s);
const cancelled=P.cancel(queued,1,t+1);
assert.equal(queued.orders[0].status,'pending');
assert.equal(cancelled.orders[0].status,'cancelled');
assert.equal(P.summary(cancelled).available,base.cash);
assert.equal(P.tick(cancelled,quote(110,t+2),t+2).fills.length,0);
// Multiple buys, proportional release of fees and weighted gross tax basis.
s=P.submit(s,order('buy',10,100,t+1),t+10);
s=P.tick(s,quote(120,t+11),t+11);
assert.equal(s.positions.AAA.basis,110);
assert.equal(s.positions.AAA.cost,2270.33);
s=P.submit(s,order('sell',10,120,t+11),t+12);
assert.equal(P.summary(s).positions[0].available,10);
assert.throws(()=>P.submit(s,order('sell',20,120,t+11),t+13));
s=P.tick(s,quote(130,t+13),t+13);
assert.equal(s.fills[2].tax,20);
assert.equal(s.fills[2].fee,35.2);
assert.equal(s.fills[2].net,1244.8);
assert.equal(s.positions.AAA.cost,1135.16);
assert.equal(s.realized,109.63);
assert.equal(P.summary(s).unrealized,164.84);
check(s);
s=P.submit(s,order('sell',10,130,t+13),t+14);
s=P.tick(s,quote(90,t+15),t+15);
assert.equal(s.fills[3].tax,0);
assert.equal(s.positions.AAA,undefined);
assert.equal(P.summary(s).taxes,20);
assert.equal(P.summary(s).realized,P.summary(s).pnl);
check(s);
// A gap up must not consume another order's cash reservation.
let limited=P.submit(account(2100),order('buy',10,100,t),t);
assert.throws(()=>P.submit(limited,order('buy',20,100,t),t));
limited=P.submit(limited,order('buy',10,100,t,'BBB'),t);
limited=P.tick(limited,quote(120,t+1),t+1);
assert.equal(limited.orders[0].status,'rejected');
assert.equal(P.summary(limited).reserved,1035.15);
assert.equal(limited.cash,2100);
limited=P.tick(limited,quote(100,t+2,'BBB'),t+2);
assert.equal(limited.fills[0].id,2);
check(limited);
// A later report can flag an earlier adjustment. No frozen order may keep its reservation.
let flagged=P.submit(limited,order('sell',10,100,t+2,'BBB'),t+20);
flagged=P.tick(flagged,{...quote(55,t+9,'BBB'),broken:true},t+21);
assert.equal(flagged.orders.at(-1).status,'cancelled');
assert.equal(flagged.positions.BBB.blocked,true);
assert.equal(flagged.marks.BBB.price,100);
assert.equal(P.summary(flagged).pending.length,0);
check(flagged);
const costs=P.create({cash:30000,tax:.1,slip:.01});
assert.deepEqual(P.estimate(costs,'buy',10,100),{price:101,gross:1010,fee:35.15,tax:0,net:1045.15});
assert.deepEqual(P.estimate(costs,'sell',10,200,101),{price:198,gross:1980,fee:35.3,tax:97,net:1847.7});
for(const gross of [50000,50010,500000,500010,2000000,2000010,10000000,10000010]){
 assert.equal(amount(P.estimate(base,'buy',10,gross/10).fee),amount(Engine.fees(gross)));
}
// Replay advances one exchange session, ignoring civil-day gaps. No future prices at submission.
const tape={cal:['2025-01-12','2025-01-13','2025-01-16','2025-01-19','2025-01-20'],firms:{AAA:{rows:[
 [0,99,101,97,100,1000,100000,0],
 [1,101,107,99,105,1200,126000,5],
 [2,106,111,102,108,1500,160000,2.86],
 [3,109,110,105,106,1400,150000,-1.85],
 [4,107,111,106,109,1200,130000,2.83]
]}}};
const replay=P.create({mode:'replay',day:0,cash:10000,tax:.1,slip:0});
const r=P.submit(replay,order('buy',10,100,t),t),rCopy=json(r);
assert.throws(()=>P.tick(r,quote(99,t+1),t+1));
assert.throws(()=>P.advance(base,tape));
assert.throws(()=>P.submit(replay,order('buy',10,100,t-1),t));
const first=P.advance(r,tape);
assert.equal(first.fills.length,1);
assert.equal(first.fills[0].raw,101);
assert.equal(first.fills[0].time,P.at(tape.cal[1])-4*3600000);
assert.equal(first.marks.AAA.price,105);
assert.equal(first.marks.AAA.time,P.at(tape.cal[1]));
assert.equal(first.day,1);
assert.deepEqual(r,rCopy);
const future=json(tape);
future.firms.AAA.rows[2][1]=999;
assert.deepEqual(P.advance(r,future),first);
const day1=P.at(tape.cal[1]),sell=P.submit(first,order('sell',10,105,day1),day1);
const result=P.advance(sell,tape);
assert.equal(result.day,2);
assert.equal(result.fills[1].raw,106);
assert.equal(result.fills[1].tax,5);
assert.equal(result.positions.AAA,undefined);
assert.equal(P.summary(result).pnl,result.realized);
assert.throws(()=>P.advance({...replay,day:4},tape),/No later/);
for(const edit of [
 rows=>rows.splice(1,1),rows=>rows.push(rows[1]),rows=>{rows[1][5]=0},
 rows=>{rows[1][1]=108},rows=>{rows[1][7]=0},rows=>{rows[1][7]=null}
]){
 const gap=json(tape);edit(gap.firms.AAA.rows);
 const missed=P.advance(r,gap);
 assert.equal(missed.orders[0].status,'cancelled');
 assert.equal(missed.fills.length,0);
 assert.equal(P.summary(missed).reserved,0);
 assert.equal(P.advance(missed,gap).fills.length,0);
 check(missed);
}
const discontinuity=json(tape);
discontinuity.firms.AAA.rows[2][7]=1;
const stopped=P.advance(sell,discontinuity);
assert.equal(stopped.orders[1].status,'cancelled');
assert.equal(stopped.positions.AAA.blocked,true);
assert.equal(stopped.marks.AAA.price,105);
assert.ok(P.summary(stopped).warnings.length);
assert.throws(()=>P.submit(stopped,order('sell',10,108,P.at(tape.cal[2])),P.at(tape.cal[2])));
assert.equal(P.advance(stopped,tape).marks.AAA.price,105);
const gap=json(tape);gap.firms.AAA.rows.splice(2,1);
let aged=P.advance(sell,gap);
assert.equal(aged.marks.AAA.price,105);
assert.equal(aged.orders[1].status,'cancelled');
aged=P.advance(aged,gap);
assert.ok(P.summary(aged).warnings.length);
aged=P.advance(aged,gap);
assert.equal(aged.marks.AAA.price,109);
assert.equal(P.summary(aged).warnings.length,0);
assert.equal(aged.fills.length,1);
for(const a of [replay,r,first,sell,result,stopped,aged])check(a);
const cancelReplay=P.cancel(r,1,t+1000);
assert.equal(P.advance(cancelReplay,tape).fills.length,0);
// A matching price cannot retroactively fill a quote submitted after its timestamp.
const replayShift={...tape,cal:['2025-01-10',...tape.cal.slice(1)]};
assert.throws(()=>P.advance(r,replayShift));
assert.throws(()=>P.tick({...account(),tax:-1},quote(100,t),t));
// Run representative orders across the bundled market archive without changing the dataset.
const archive=require('./market.json'),day=archive.cal.length-2,t0=P.at(archive.cal[day]);
let inspected=0;
for(const [symbol,firm] of Object.entries(archive.firms)){
 const current=firm.rows.find(row=>row[0]===day);
 if(!current)continue;
 const next=firm.rows.find(row=>row[0]===day+1);
 const fresh=P.create({mode:'replay',day,cash:100000000,slip:0});
 const pending=P.submit(fresh,order('buy',10,current[4],t0,symbol),t0);
 const after=P.advance(pending,archive);
 if(!next||Math.abs(100*(next[4]/current[4]-1)-next[7])>.020000001){
  assert.equal(after.orders[0].status,'cancelled');
 }else{
  assert.equal(after.fills[0].price,next[1]);
  assert.equal(after.marks[symbol].price,next[4]);
 }
 assert.equal(P.summary(after).pending.length,0);
 check(after);
 inspected++;
}
assert.ok(inspected>0);
// Browser script including Engine and JSON round trip.
const vmContext=vm.createContext({});
for(const file of ['engine.js','paper.js'])vm.runInContext(fs.readFileSync(__dirname+'/'+file,'utf8'),vmContext);
assert.equal(vm.runInContext('Paper.summary(Paper.create({cash:1000})).equity',vmContext),1000);
assert.equal(vm.runInContext("Paper.estimate(Paper.create({cash:5000,slip:0}),'buy',10,100).net",vmContext),1035.15);
const offline=vm.runInContext(`(()=>{
 const a=Paper.create({cash:5000,slip:0}), t=Paper.at('2025-01-13');
 const b=Paper.submit(a,{symbol:'AAA',price:100,side:'buy',qty:10,time:t},t);
 return Paper.tick(b,{symbol:'AAA',time:t+1,price:110},t+1);
})()`,vmContext);
assert.equal(offline.fills.length,1);
assert.deepEqual(Object.keys(vmContext),[]);
console.log('Archive symbols checked:',inspected);
console.log('Virtual cash, reservations, fees, tax, dated quotes, archive replay and browser tests passed.');
