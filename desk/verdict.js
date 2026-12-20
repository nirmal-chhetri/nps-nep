'use strict';
// The strict run overlaps the Baral dates, so it is never a fourth period.
function pastResults(cost='1'){
 const periods=['regmi','sapkota','baral'];
 const values=periods.map(k=>samples[k].screen.by_cost[cost].cumulative);
 return {losses:values.filter(n=>n<0).length,periods:values.length,example:Math.round(100*(1+values[0]))};
}
const rs=v=>'Rs '+fmt(v,Number.isInteger(v)?0:2);
function plainDate(day){
 return new Date(day+'T12:00:00Z').toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'});
}
function explanation(x){
 const last=x.b,prev=x.bars.at(-2);
 if(!last)return 'We have no usable price for this share.';
 const d=plainDate(x.last);
 if(!x.active||stale())return 'The last closing price we have is '+rs(last.c)+' on '+d+'. It may be out of date.';
 if(!prev||last.broken)return 'The price was '+rs(last.c)+' at closing time on '+d+'. We can’t safely compare it with the previous day.';
 if(last.c===prev.c)return 'The price stayed at '+rs(last.c)+' on '+d+'.';
 return 'The price '+(last.c>prev.c?'rose':'fell')+' from '+rs(prev.c)+' to '+rs(last.c)+' on '+d+'.';
}
function verdict(x){
 const history=pastResults(),old=!x.active||stale(),name=esc(x.s);
 const reason=old?'We need a newer closing price for '+name+'.':x.ok?name+' passed the price test. That doesn’t tell us if it will rise next time.':
 x.b?.n<50?'There aren’t enough recent prices we can compare.':
 x.adv<1e6?'The value of shares traded was too low for this test.':name+' didn’t pass the price test.';
 const item=(label,answer)=>'<div><dt>'+label+'</dt><dd>'+answer+'</dd></div>';
 return '<div class="verdictHead"><div><div class="crumb">Quick answer · '+name+'</div><h2>'+(old?'Wait for a newer price.':'Practice only.')+'</h2></div><strong>Real money · Rs 0</strong></div>'+
 '<dl class="answers">'+item('What happened?',explanation(x))+
 item('Why wait?',reason+' This way of picking shares lost money in '+history.losses+' of '+history.periods+' past tests after costs.')+
 item('How do I practice?',x.ok&&!old?'Try '+name+' with pretend money.':'Use the practice plan to test other shares.')+
 item('When do I check?',old?'When a new closing price appears for '+name+'.':'After the next trading day ends. Prices here can be delayed.')+'</dl>'+
 '<div class="verdictLinks"><a href="#plan" class="button" id="tryPractice">'+(x.ok&&!old?'Practice with '+name:'Try a practice plan')+' →</a><details><summary>Show me an example</summary>'+
 '<p>In the 2019–22 test, Rs 100 became about Rs '+history.example+'. We counted Rs 1 in buying and selling costs for each Rs 100 invested per trade. Some prices were missing. This example covers a group of shares.</p><a href="#evidence">See all three tests →</a></details></div>';
}
function planSummary(pos,cash,result,horizon){
 if(!pos.length)return '';
 const first=pos[0];
 const what=pos.length===1?fmt(first.q,0)+' shares of '+esc(first.s):'shares in '+pos.length+' companies';
 const when=horizon===1?'after one trading day':'after '+horizon+' trading days';
 const review=pos.length===1?' Check sooner if the price drops to '+rs(first.exit)+' or rises to '+rs(first.goal)+'.':' Check sooner if a price reaches either number in the review columns.';
 return '<div class="simpleBox"><h3>Practice only · No real money spent</h3><p>With '+rs(cash)+' in pretend money, this plan could cover '+what+' for '+rs(cash-result.cash)+' including fees. You’d have '+rs(result.cash)+' left.</p><p>Review it '+when+'.'+review+' These are reminders to check. You could lose more.</p></div>';
}
function resultSummary(cost){
 const r=pastResults(cost);
 const fees=+cost===0?'This example leaves out trading costs.':'We assumed '+rs(Number(cost))+' in buying and selling costs for each Rs 100 invested per trade.';
 return '<div class="simpleBox"><h3>How did it go?</h3><p>The rule lost money in '+r.losses+' of '+r.periods+' test periods. In the 2019–22 test, Rs 100 became about Rs '+r.example+'. '+fees+'</p></div>';
}
