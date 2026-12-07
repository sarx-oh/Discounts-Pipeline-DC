"""Local end-to-end adapter for isolated ticket-change replay; never calls Databricks."""
import hashlib,json
from pathlib import Path
from incremental.events import TicketOutbox,canonical
from scoring.ticket import score_ticket
from review_app.service import ReviewService

def replay(tickets,revision,state_dir,model,channels,policy):
 state_dir=Path(state_dir);state_dir.mkdir(parents=True,exist_ok=True)
 unsigned={k:v for k,v in model.items() if k!='model_version'}
 if hashlib.sha256(json.dumps(unsigned,sort_keys=True,allow_nan=False).encode()).hexdigest()!=model['model_version']:raise ValueError('Model fingerprint mismatch')
 context=hashlib.sha256(canonical({'model':model['model_version'],'channels':channels,'policy':policy}).encode()).hexdigest()
 outbox=TicketOutbox(state_dir/'outbox.sqlite');review=ReviewService(state_dir/'review.sqlite')
 with outbox.connect() as db:
  db.executescript('CREATE TABLE IF NOT EXISTS consumed_events(event_id TEXT PRIMARY KEY); CREATE TABLE IF NOT EXISTS consumer_context(id INTEGER PRIMARY KEY CHECK(id=1),hash TEXT NOT NULL);')
  db.execute('BEGIN IMMEDIATE');old=db.execute('SELECT hash FROM consumer_context WHERE id=1').fetchone()
  if old and old[0]!=context:raise ValueError('Frozen context changed; explicit backfill/new state required')
  db.execute('INSERT OR IGNORE INTO consumer_context VALUES(1,?)',(context,))
 counts=outbox.accept(tickets,revision);counts['published_files']=outbox.publish(state_dir/'events')
 with outbox.connect() as db:pending=db.execute('SELECT o.event_id,o.body FROM outbox o LEFT JOIN consumed_events c ON c.event_id=o.event_id WHERE o.published=1 AND c.event_id IS NULL ORDER BY o.rowid').fetchall()
 if not pending:return {**counts,'scored_tickets':0,'consumed_events':0,'publication':None,'source_mode':'LOCAL_REPLAY'}
 latest={}
 for event_id,body in pending:
  event=json.loads(body);key=event['ticket_key']
  if key not in latest or event['revision']>latest[key]['revision']:latest[key]=event
 rows=[]
 for event in latest.values():
  ticket=json.loads(event['ticket_json']);channel=channels.get(str(ticket.get('RevenueCenterId')))
  candidate=score_ticket(event['ticket_json'],channel,model,policy)
  rows.append({'revision':event['revision'],'candidate':candidate,'receipt':ticket})
 publication_id=hashlib.sha256(canonical({'events':sorted(x[0] for x in pending),'context':context}).encode()).hexdigest()
 publication={'publication_id':publication_id,'source_mode':'LOCAL_REPLAY','status':'COMPLETED','quality_status':'PASS','model_version':model['model_version'],'rows':rows}
 # An error before/during this transaction leaves previous live heads untouched.
 # A crash after it but before consume marking replays the same deterministic publication.
 result=review.import_current(publication)
 with outbox.connect() as db:
  db.executemany('INSERT OR IGNORE INTO consumed_events VALUES(?)',[(x[0],) for x in pending])
 return {**counts,'scored_tickets':len(rows),'consumed_events':len(pending),'publication':publication_id,'publication_result':result,'source_mode':'LOCAL_REPLAY'}
