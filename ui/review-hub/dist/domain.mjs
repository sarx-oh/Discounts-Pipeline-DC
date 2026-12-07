export const DECISIONS={JUSTIFIED:'Explained',INSUFFICIENT_EVIDENCE:'Needs evidence',DATA_ISSUE:'Data issue',CONFIRMED_POLICY_BREACH:'Policy breach'};
export function excess(t){return t.flagged && Number.isFinite(t.observed) && Number.isFinite(t.expected) ? Math.max(0,Math.round((t.observed-t.expected)*100)/100):null;}
export function filterTickets(tickets,{location='all',start='',end='',signal='all',search=''}={}){
 return tickets.filter(t=>(location==='all'||t.location===location)&&(!start||t.date>=start)&&(!end||t.date<=end)&&(signal==='all'||t.signal===signal)&&(!search||`${t.id} ${t.location}`.toLowerCase().includes(search.toLowerCase())));
}
export function summarize(tickets){
 const unique=[...new Map(tickets.map(t=>[t.key,t])).values()],flagged=unique.filter(t=>t.flagged),scorable=flagged.filter(t=>excess(t)!==null);
 const daily=new Map(),locations=new Map();
 for(const t of unique){const amount=excess(t)??0;for(const [map,key] of [[daily,t.date],[locations,t.location]]){if(!map.has(key))map.set(key,{key,total:0,flagged:0,excess:0});const r=map.get(key);r.total++;r.flagged+=Number(t.flagged);r.excess+=amount;}}
 const finish=r=>({...r,excess:Math.round(r.excess*100)/100,rate:r.total?r.flagged/r.total:0});
 return {total:unique.length,flagged:flagged.length,scorable:scorable.length,excess:Math.round(scorable.reduce((s,t)=>s+excess(t),0)*100)/100,rate:unique.length?flagged.length/unique.length:0,daily:[...daily.values()].map(finish).sort((a,b)=>a.key.localeCompare(b.key)),locations:[...locations.values()].map(finish).sort((a,b)=>b.excess-a.excess||a.key.localeCompare(b.key))};
}
export function prioritize(tickets,reviews=[],budget=25){const done=new Set(reviews.map(r=>r.caseId));return tickets.filter(t=>t.flagged&&!done.has(t.caseId)).sort((a,b)=>Number(['Rules','Both'].includes(b.signal))-Number(['Rules','Both'].includes(a.signal))||(excess(b)??0)-(excess(a)??0)||a.key.localeCompare(b.key)).slice(0,budget);}
export function demoData(){
 const counts=[1600,1700,1800,1700,1800,1700,1700],flags=[22,28,32,40,96,74,68],amounts=[600,700,800,900,2200,1600,1400],locations=['012','019','007','025'];const tickets=[];
 let id=10400;
 counts.forEach((count,d)=>{const date=new Date(Date.UTC(2026,10,27+d)).toISOString().slice(0,10);const n=flags[d],eligible=Array.from({length:n},(_,i)=>i).filter(i=>i%12!==11),base=Math.floor(amounts[d]*100/eligible.length),remainder=amounts[d]*100-base*eligible.length;let k=0;
  for(let i=0;i<count;i++){const flagged=i<n,location=locations[(i%20<8)?0:(i%20<13)?1:(i%20<17)?2:3],signal=flagged?['Both','Rules','Model'][i%3]:'None',scoreMissing=flagged&&i%12===11,expected=scoreMissing?null:Math.round((12+(i%9)*1.25)*100)/100,extra=flagged&&!scoreMissing?(base+(k++<remainder?1:0))/100:0,observed=scoreMissing?35:Math.round((expected+extra)*100)/100;
   const key=`demo-${id++}`;tickets.push({id:String(id),key,caseId:key,date,location,flagged,signal,observed,expected,policyConfirmed:false,receipt:flagged&&i%7!==6,model:'Baseline · frozen regressors',reason:signal==='Rules'?'Discount combination matches a policy-review rule.':signal==='Model'?'The discount is above the model’s contextual estimate.':'A policy-review rule and an unusual discount coincide.',time:`${String(12+i%10).padStart(2,'0')}:${String(i*7%60).padStart(2,'0')}`,gross:Math.max(180,Math.ceil(observed/0.35)),snapshot:'synthetic-v1',policyVersion:'demo-policy-v1'});
  }
 });return {mode:'demo',label:'Illustrative demo',currency:'USD',tickets,reviews:[],writable:true,coverage:'Synthetic population, not Applebee’s business results.'};
}

export const STATUSES={PENDING:'Pending',FOLLOW_UP:'Follow-up',CLOSED:'Closed'};
export const ACTIONS={FOLLOW_UP:'Set follow-up',RESUME:'Resume review',CLOSE:'Close as justified',REOPEN:'Reopen case',START:'Started review',REQUEST_INFO:'Requested information',ESCALATE:'Escalated',ASSIGN:'Assigned'};
export const FOLLOW_UP_REASONS={INFORMATION_NEEDED:'Information needed',ADDITIONAL_REVIEW:'Additional review'};
export function canonicalStatus(status){return status==='CLOSED'?'CLOSED':['FOLLOW_UP','AWAITING_INFO','ESCALATED'].includes(status)?'FOLLOW_UP':'PENDING';}
export function workflowState(ticket,events=[],reviews=[]){
 const last=events.filter(e=>e.key===ticket.key).at(-1),old=reviews.filter(e=>e.caseId===ticket.caseId).at(-1);
 const updated=!!last&&last.caseId!==ticket.caseId;
 const status=last?canonicalStatus(last.status):old?.decision==='JUSTIFIED'?'CLOSED':'PENDING';
 return {status:updated&&status==='CLOSED'?'PENDING':status,owner:last?.owner??'',due:status==='FOLLOW_UP'?last?.due??null:null,last,updated,reason:last?.reason??(last?.action==='ESCALATE'?'ADDITIONAL_REVIEW':last?.action==='REQUEST_INFO'?'INFORMATION_NEEDED':null)};
}
export function availableActions(status){return ({PENDING:['CLOSE','FOLLOW_UP'],FOLLOW_UP:['RESUME','CLOSE','FOLLOW_UP'],CLOSED:['REOPEN']})[status]??[];}
export function trackingQueue(tickets,events=[],reviews=[],status='open',owner='all'){
 return [...new Map(tickets.map(t=>[t.key,t])).values()].filter(t=>{
  const w=workflowState(t,events,reviews);
  return (t.flagged||w.last)&&(status==='all'||(status==='open'?w.status!=='CLOSED':w.status===status))&&(owner==='all'||(owner==='unassigned'?!w.owner:w.owner===owner));
 }).sort((a,b)=>{
  const wa=workflowState(a,events,reviews),wb=workflowState(b,events,reviews);
  return (wa.due??'9999').localeCompare(wb.due??'9999')||Number(['Rules','Both'].includes(b.signal))-Number(['Rules','Both'].includes(a.signal))||(excess(b)??0)-(excess(a)??0)||a.key.localeCompare(b.key);
 });
}
