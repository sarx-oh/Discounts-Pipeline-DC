import test from 'node:test';import assert from 'node:assert/strict';import {demoData,summarize,filterTickets,prioritize,excess} from '../dist/domain.mjs';
const d=demoData();
test('Overview derives totals from the synthetic population, not display constants',()=>{const s=summarize(d.tickets);assert.equal(s.total,12000);assert.equal(s.flagged,360);assert.equal(s.excess,8200);assert.equal(s.daily.reduce((v,r)=>v+r.excess,0),8200);assert.equal(s.locations.reduce((v,r)=>v+r.excess,0),8200);assert.equal(s.rate,.03);assert.ok(s.scorable<360);});
test('Missing and negative estimates do not inflate exposure; duplicates counted once',()=>{const t={key:'1',date:'2026-12-03',location:'012',flagged:true,observed:10,expected:20};assert.equal(excess(t),0);assert.equal(excess({...t,expected:null}),null);const s=summarize([t,t,{...t,key:'2',expected:null}]);assert.equal(s.total,2);assert.equal(s.scorable,1);assert.equal(s.excess,0);});
test('Date and location filters change both amount and rate denominator',()=>{const subset=filterTickets(d.tickets,{start:'2026-12-01',end:'2026-12-01',location:'012'}),s=summarize(subset);assert.ok(s.total<12000&&s.total>0);assert.equal(s.daily.length,1);assert.equal(s.locations.length,1);assert.equal(s.rate,s.flagged/s.total);assert.ok(subset.every(t=>t.location==='012'));});
test('Queue budget, policy-first order and completed exclusion hold',()=>{const q=prioritize(d.tickets,[],25);assert.equal(q.length,25);assert.ok(q.every(t=>t.signal!=='Model'));const reviewed=[{caseId:q[0].caseId}];assert.ok(!prioritize(d.tickets,reviewed,25).some(t=>t.caseId===q[0].caseId));assert.equal(summarize(d.tickets).excess,8200);});
test('Empty filters do not produce NaN or pretend estimates',()=>{const s=summarize(filterTickets(d.tickets,{location:'missing'}));assert.equal(s.total,0);assert.equal(s.rate,0);assert.equal(s.scorable,0);assert.deepEqual(s.daily,[]);});
import {workflowState,trackingQueue,availableActions} from '../dist/domain.mjs';
test('Follow-up cases remain visible, closures reopen on changed evidence, identity deduplicates',()=>{
 const t=d.tickets[0],e={key:t.key,caseId:t.caseId,status:'AWAITING_INFO',owner:'Operations',due:'2026-12-10'};
 assert.equal(trackingQueue([t,t],[e]).length,1);assert.equal(workflowState(t,[e]).owner,'Operations');
 const closed={...e,status:'CLOSED'};assert.equal(trackingQueue([t],[closed]).length,0);
 const revised={...t,caseId:'new-evidence'};assert.equal(workflowState(revised,[closed]).status,'PENDING');assert.equal(trackingQueue([revised],[closed]).length,1);
 assert.ok(availableActions('FOLLOW_UP').includes('CLOSE'));assert.deepEqual(availableActions('CLOSED'),['REOPEN']);
});
test('Open tracked cases remain visible when a new model publication clears the signal',()=>{const t={...d.tickets[0],flagged:false};assert.equal(trackingQueue([t],[{key:t.key,caseId:t.caseId,status:'ESCALATED',owner:'Ops'}]).length,1);assert.equal(trackingQueue([t],[]).length,0);});
test('Three visible states preserve legacy history and closed filtering',()=>{
 const t=d.tickets[0];for(const status of ['NEW','IN_REVIEW','NEEDS_REVIEW','PENDING'])assert.equal(workflowState(t,[{key:t.key,caseId:t.caseId,status}]).status,'PENDING');
 for(const status of ['AWAITING_INFO','ESCALATED','FOLLOW_UP'])assert.equal(workflowState(t,[{key:t.key,caseId:t.caseId,status}]).status,'FOLLOW_UP');
 const events=[{key:t.key,caseId:t.caseId,status:'ESCALATED',action:'ESCALATE',due:'2026-12-10'}],before=JSON.stringify(events);
 assert.equal(trackingQueue([t],events,[],'FOLLOW_UP').length,1);assert.equal(workflowState(t,events).reason,'ADDITIONAL_REVIEW');assert.equal(JSON.stringify(events),before);
 assert.deepEqual(availableActions('PENDING'),['CLOSE','FOLLOW_UP']);assert.deepEqual(availableActions('CLOSED'),['REOPEN']);
});
