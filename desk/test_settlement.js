'use strict';
const assert=require('node:assert/strict');
const P=require('./paper.js');
const cal=['2026-11-05','2026-11-06','2026-11-09','2026-11-10','2026-11-12','2026-11-13','2026-11-16','2026-11-17'];
const rows=()=>cal.map((_,i)=>[i,100,101,99,100,10000,1e6,0]);
const tape={cal,firms:{AAA:{rows:rows()},BBB:{rows:rows()}}};
const clone=x=>JSON.parse(JSON.stringify(x));
const cash=(balance=15000)=>P.create({mode:'replay',strict:true,cash:balance,slip:0,tax:.1,day:0});
const clock=s=>P.at(cal[s.day]);
const account=P.summary;
const holding=(s,k='AAA')=>account(s).positions.find(p=>p.symbol===k);
const request=(s,side='buy',qty=10,symbol='AAA',price=100)=>P.submit(s,{symbol,side,qty,price,time:clock(s)},clock(s));
const cents=n=>Math.round(n*100);
function check(s){
 const a=P.summary(s);
 assert.deepEqual(s,clone(s));
 assert.ok(a.available>=0);
 assert.equal(cents(a.cash),cents(a.available+a.unsettledCash+a.reserved));
 assert.equal(cents(a.equity),cents(a.cash+a.value));
 assert.equal(cents(a.equity),cents(s.start+a.realized+a.unrealized));
 assert.equal(cents(a.cash),cents(s.start+s.fills.reduce((x,f)=>x+f.cashFlow,0)));
 for(const p of a.positions){
  assert.equal(p.firstDay,p.lots[0].day);
  assert.equal(p.qty,p.lots.reduce((n,l)=>n+l.qty,0));
  assert.ok(p.available>=0&&p.available<=p.qty);
 }
}
function advance(s,t=tape){
 const snapshot=clone(s),next=P.advance(s,t);
 assert.deepEqual(s,snapshot);
 assert.equal(next.day,s.day+1);
 check(next);
 return next;
}
const buy=(s,qty=10,k='AAA')=>advance(request(s,'buy',qty,k));
const sell=(s,qty=10,k='AAA')=>advance(request(s,'sell',qty,k));
const queued=request(cash(1100));
const held=advance(queued); // first purchase at opening of session 1
assert.equal(held.cash,64.85);
assert.equal(holding(held).available,0);
assert.equal(holding(held).firstDay,1);
assert.throws(()=>request(held,'sell'),/T\+2/);
const ready=advance(held); // session 2 close, eligible for session 3 open
assert.equal(holding(ready).available,10);
const pending=request(ready,'sell');
assert.equal(holding(pending).available,0);
assert.throws(()=>request(pending,'sell'),/unreserved/);
assert.equal(holding(P.cancel(pending,pending.orders.at(-1).id,clock(pending))).available,10);
const sold=advance(pending);
assert.equal(sold.day,3);
assert.equal(sold.fills[1].time,P.at(cal[3])-4*3600000);
assert.equal(sold.positions.AAA,undefined);
assert.deepEqual(sold.settlements,[{day:5,id:2,amount:964.85}]);
assert.equal(account(sold).cash,1029.70);
assert.equal(account(sold).equity,1029.70);
assert.equal(account(sold).available,64.85);
assert.equal(account(sold).unsettledCash,964.85);
assert.throws(()=>request(sold,'buy',10,'BBB',90),/T\+2/);
const next=advance(clone(sold));
assert.equal(account(next).available,64.85);
assert.throws(()=>request(next,'buy',10,'BBB',90),/T\+2/);
const released=advance(next);
assert.equal(account(released).available,1029.70);
assert.equal(account(released).unsettledCash,0);
assert.equal(released.settlements.length,0);
assert.equal(account(released).equity,account(sold).equity);
assert.equal(request(released,'buy',10,'BBB',90).orders.at(-1).status,'pending');
// Different purchase days, partial sales, weighted cost and earliest remaining lot.
const stacked=buy(buy(cash(),20),20);
assert.deepEqual(stacked.positions.AAA.lots,[{day:1,qty:20},{day:2,qty:20}]);
assert.equal(stacked.positions.AAA.firstDay,1);
assert.equal(holding(stacked).available,20);
assert.throws(()=>request(stacked,'sell',30),/T\+2/);
const partial=sell(stacked,10);
assert.deepEqual(partial.positions.AAA.lots,[{day:1,qty:10},{day:2,qty:20}]);
assert.equal(holding(partial).available,30);
assert.equal(holding(partial).firstDay,1);
const skippedLot=sell(partial,20);
assert.deepEqual(skippedLot.positions.AAA.lots,[{day:2,qty:10}]);
assert.equal(holding(skippedLot).firstDay,2);
assert.equal(skippedLot.settlements.length,2);
const final=sell(skippedLot,10);
assert.equal(holding(final),undefined);
assert.deepEqual(final.settlements.map(x=>x.day),[6,7]);
assert.equal(advance(advance(final)).settlements.length,0);
assert.deepEqual(sell(clone(stacked),10),partial);
// Older lot sale and purchase on the same open. New lot must remain locked.
const rotate=advance(request(request(advance(buy(cash())),'sell'),'buy',10,'AAA',100),tape);
assert.deepEqual(rotate.positions.AAA.lots,[{day:3,qty:10}]);
assert.equal(holding(rotate).available,0);
assert.equal(holding(rotate).firstDay,3);
assert.equal(rotate.settlements.length,1);
// Single-price sessions block fills without freezing an existing holding.
const onePrice=clone(tape);
onePrice.firms.AAA.rows[3]=[3,105,105,105,105,50000,5250000,5];
const noFill=advance(pending,onePrice);
assert.equal(noFill.fills.length,1);
assert.equal(noFill.orders[1].status,'cancelled');
assert.match(noFill.orders[1].reason,/Single-price/);
assert.equal(holding(noFill).price,105);
assert.equal(holding(noFill).available,10);
assert.equal(account(noFill).unsettledCash,0);
// The 1% cap is per symbol per session across successful orders on both sides.
const thin=clone(tape);
thin.firms.AAA.rows[1][5]=2000;
thin.firms.BBB.rows[1][5]=999;
let competing=request(cash(),'buy',30);
for(let i=0;i<3;i++)competing=request(competing,'buy',10);
competing=request(competing,'buy',10,'BBB');
const limited=advance(competing,thin);
assert.deepEqual(limited.orders.map(o=>o.status),['cancelled','filled','filled','cancelled','cancelled']);
assert.equal(holding(limited).qty,20);
assert.equal(account(limited).reserved,0);
assert.match(limited.orders[0].reason,/1%/);
const opposing=clone(tape);
opposing.firms.AAA.rows[3][5]=1999;
const both=advance(request(request(advance(buy(cash())),'buy'),'sell'),opposing);
assert.equal(both.orders[1].status,'filled');
assert.equal(both.orders[2].status,'cancelled');
assert.equal(holding(both).qty,20);
assert.equal(holding(both).available,10);
// Simultaneous sale proceeds cannot rescue an unexpectedly expensive new purchase.
const jump=clone(tape);
jump.firms.BBB.rows[3]=[3,111,115,99,100,50000,5000000,0];
const pair=request(request(advance(buy(cash(2140))),'sell'),'buy',10,'BBB');
const short=advance(pair,jump);
assert.equal(short.orders[1].status,'filled');
assert.equal(short.orders[2].status,'rejected');
assert.equal(holding(short,'BBB'),undefined);
assert.equal(account(short).available,1104.85);
assert.equal(account(short).unsettledCash,964.85);
// Missing or zero-volume sessions and reference breaks cannot execute stale prices.
for(const action of ['missing','suspended','adjustment']){
 const changed=clone(tape),bars=changed.firms.AAA.rows;
 if(action==='missing')bars.splice(3,1);
 if(action==='suspended')bars[3][5]=0;
 if(action==='adjustment')bars[3][7]=20;
 const paused=advance(pending,changed);
 assert.equal(holding(paused).available,0);
 assert.equal(holding(paused).time,clock(ready));
 assert.equal(paused.orders[1].status,'cancelled');
 assert.equal(account(paused).unsettledCash,0);
 assert.equal(account(paused).warnings.length,1);
 assert.throws(()=>request(paused,'sell'),/interrupted/);
 const later=advance(advance(paused,changed),changed);
 assert.equal(holding(later).available,action==='adjustment'?0:10);
 assert.equal(later.fills.length,1);
}
// Retroactive use of strict mode on legacy saved accounts must fail safely.
const legacy=P.create({mode:'replay',cash:15000,slip:0,tax:.1,day:0});
assert.equal(legacy.strict,undefined);
const oldOpen=P.advance(request(legacy),thin);
assert.equal(account(oldOpen).unsettledCash,0);
assert.equal(holding(oldOpen).available,10);
assert.equal(P.advance(request(oldOpen,'sell'),tape).fills.length,2);
assert.throws(()=>P.summary({...oldOpen,strict:true}),/Reset/);
assert.throws(()=>P.summary({...oldOpen,strict:true,settlements:[]}),/Reset/);
assert.throws(()=>P.summary({...held,positions:{AAA:{...held.positions.AAA,lots:[]}}}),/Reset/);
assert.deepEqual(P.create({mode:'forward',cash:10000,strict:true}),P.create({mode:'forward',cash:10000}));
console.log('Strict replay settlement, liquidity, reservations, saved accounts and warning checks passed.');
