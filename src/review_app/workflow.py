"""Local case tracking; immutable events, stable ticket identity, optimistic concurrency."""
import json, sqlite3, uuid, hashlib
from zoneinfo import ZoneInfo
from pathlib import Path
from datetime import datetime, date, timezone

ACTIONS={'START':'PENDING','REQUEST_INFO':'FOLLOW_UP','ESCALATE':'FOLLOW_UP','FOLLOW_UP':'FOLLOW_UP','RESUME':'PENDING','CLOSE':'CLOSED','REOPEN':'PENDING','ASSIGN':None}
FOLLOW_UP_REASONS={'INFORMATION_NEEDED','ADDITIONAL_REVIEW'}
def canonical_status(status):
 return 'CLOSED' if status=='CLOSED' else 'FOLLOW_UP' if status in {'FOLLOW_UP','AWAITING_INFO','ESCALATED'} else 'PENDING'
REASONS={'AUTHORIZED_PROMOTION','APPROVED_EXCEPTION','VERIFIED_RECEIPT'}
SCHEMA='''CREATE TABLE IF NOT EXISTS workflow_events(id TEXT PRIMARY KEY,ticket_key TEXT NOT NULL,body TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS workflow_ticket ON workflow_events(ticket_key);'''

def read_events(path):
 p=Path(path).resolve()
 if not p.exists():return []
 db=sqlite3.connect(p.as_uri()+'?mode=ro',uri=True)
 try:
  if not db.execute("SELECT 1 FROM sqlite_master WHERE name='workflow_events'").fetchone():return []
  return [json.loads(r[0]) for r in db.execute('SELECT body FROM workflow_events ORDER BY rowid')]
 finally:db.close()

def demo_ticket(key,case_id):
 if key!=case_id or not key.startswith('demo-'):raise ValueError('Unknown demo ticket')
 try:n=int(key[5:])-10400
 except ValueError:raise ValueError('Unknown demo ticket')
 for total,flagged in zip([1600,1700,1800,1700,1800,1700,1700],[22,28,32,40,96,74,68]):
  if 0<=n<total:
   if n>=flagged:raise ValueError('Ticket has no review signal')
   return n%7!=6
  n-=total
 raise ValueError('Unknown demo ticket')

def record_action(path,body,demo=False,actor=None,escalation_team="Review lead"):
 if not isinstance(body,dict):raise ValueError('Invalid action')
 if actor is not None:
  body={**body,'reviewer':actor,'owner':actor}
  if body.get('action')=='ASSIGN':raise ValueError('Assignment is managed by the local session')
 fingerprint=hashlib.sha256(json.dumps(body,sort_keys=True,allow_nan=False).encode()).hexdigest()
 fields=['id','key','caseId','action','reviewer','owner','note','due','reason','previous']
 event={k:body.get(k) for k in fields}
 uuid.UUID(event['id'])
 for k,limit in [('key',200),('caseId',200),('reviewer',100),('owner',100),('note',2000)]:
  if not isinstance(event[k],str) or not event[k].strip() or len(event[k])>limit:raise ValueError(f'{k} is required (maximum {limit} characters)')
  event[k]=event[k].strip()
 if len(event['note'])<5:raise ValueError('Describe the evidence or next step (at least 5 characters)')
 action=event['action']
 if action not in ACTIONS:raise ValueError('Unknown workflow action')
 if action in ['REQUEST_INFO','ESCALATE','FOLLOW_UP']:
  try:due=date.fromisoformat(event['due'])
  except (ValueError,TypeError):raise ValueError('A follow-up date is required')
  if due<datetime.now(ZoneInfo('America/Mexico_City')).date():raise ValueError('Follow-up date cannot be in the past')
 else:event['due']=None
 if action=='CLOSE' and event['reason'] not in REASONS:raise ValueError('Select a justification reason')
 if action=='FOLLOW_UP' and event['reason'] not in FOLLOW_UP_REASONS:raise ValueError('Select a follow-up reason')
 if action not in ['CLOSE','FOLLOW_UP']:event['reason']=None
 p=Path(path)
 if not demo and not p.is_file():raise ValueError('Review database does not exist')
 if demo:p.parent.mkdir(parents=True,exist_ok=True)
 db=sqlite3.connect(p,timeout=20);db.row_factory=sqlite3.Row
 try:
  db.executescript(SCHEMA)
  with db:
   db.execute('BEGIN IMMEDIATE')
   old=db.execute('SELECT body FROM workflow_events WHERE id=?',(event['id'],)).fetchone()
   if old:
    saved=json.loads(old['body'])
    if saved.get('requestHash')!=fingerprint:raise ValueError('Action ID already used with different content')
    return saved
   if demo:receipt=demo_ticket(event['key'],event['caseId'])
   else:
    head=db.execute('SELECT * FROM incremental_heads WHERE ticket_key=?',(event['key'],)).fetchone()
    if not head or head['case_id']!=event['caseId']:raise ValueError('Superseded evidence: reload the current ticket')
    receipt=db.execute('SELECT 1 FROM case_receipts WHERE case_id=?',(event['caseId'],)).fetchone() is not None
   latest=db.execute('SELECT body FROM workflow_events WHERE ticket_key=? ORDER BY rowid DESC LIMIT 1',(event['key'],)).fetchone()
   latest=json.loads(latest['body']) if latest else None
   if event['previous']!=(latest['id'] if latest else None):raise ValueError('This case changed in another window. Reload before saving.')
   status=latest['status'] if latest else 'NEW'
   if not latest and not demo:
    legacy=db.execute('SELECT body FROM events WHERE case_id=? ORDER BY rowid DESC LIMIT 1',(event['caseId'],)).fetchone()
    if legacy:status='CLOSED' if json.loads(legacy['body'])['decision']=='JUSTIFIED' else 'NEEDS_REVIEW'
   if latest and latest['caseId']!=event['caseId'] and status=='CLOSED':status='NEEDS_REVIEW'
   status=canonical_status(status)
   allowed={'PENDING':{'START','FOLLOW_UP','REQUEST_INFO','ESCALATE','CLOSE','ASSIGN'},'FOLLOW_UP':{'RESUME','FOLLOW_UP','REQUEST_INFO','ESCALATE','CLOSE','ASSIGN'},'CLOSED':{'REOPEN'}}
   if action not in allowed[status]:raise ValueError('Action is not available in the current state')
   if not demo and not head['is_candidate'] and not latest:raise ValueError('Ticket has no review signal')
   if action=='CLOSE' and not receipt:raise ValueError('A receipt is required to close as justified. Request information instead.')
   if actor is not None:
    if action=='ESCALATE':event['owner']=escalation_team
    elif action in ['REQUEST_INFO','FOLLOW_UP'] and latest:event['owner']=latest['owner']
   event['status']=ACTIONS[action] or status
   event['workflowVersion']=2
   if action=='ASSIGN':event['due']=latest.get('due') if latest else None
   event['requestHash']=fingerprint
   event['at']=datetime.now(timezone.utc).isoformat()
   db.execute('INSERT INTO workflow_events VALUES(?,?,?)',(event['id'],event['key'],json.dumps(event,allow_nan=False)))
  return event
 finally:db.close()
