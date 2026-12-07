"""Immutable ticket revision outbox. Produces changed tickets only, not complete snapshots.
Local single-publisher adapter; Databricks consumers use the emitted revision order.
"""
import hashlib,json,sqlite3,os,uuid
from datetime import date
from pathlib import Path
from contextlib import contextmanager

def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)
def identity(ticket):
 for field in ['Id','LocationId']:
  if isinstance(ticket.get(field),bool) or not isinstance(ticket.get(field),(int,str)) or not str(ticket[field]).strip():raise ValueError('Missing/invalid ticket key')
 day=ticket.get('BusinessDate')
 if not isinstance(day,str) or date.fromisoformat(day).isoformat()!=day:raise ValueError('BusinessDate must be ISO date')
 for field in ['OpenTime','CloseTime','RevenueCenterId','TrafficCount','ServiceCharge']:
  if field not in ticket:raise ValueError('Full ticket headers required; use explicit null for unknown values')
 for field in ['ItemsSold','Payments','Discounts','Tax','Voids']:
  if field not in ticket or not isinstance(ticket[field],(list,type(None))):raise ValueError('Full ticket payload required, including child arrays')
 return canonical([str(ticket['Id']),str(ticket['LocationId']),day])

class TicketOutbox:
 def __init__(self,database):
  self.database=Path(database);self.database.parent.mkdir(parents=True,exist_ok=True)
  with self.connect() as db:
   db.executescript('''CREATE TABLE IF NOT EXISTS tickets(key TEXT PRIMARY KEY, revision INTEGER NOT NULL, hash TEXT NOT NULL, body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS revisions(key TEXT, revision INTEGER, hash TEXT NOT NULL, PRIMARY KEY(key,revision));
CREATE TABLE IF NOT EXISTS outbox(event_id TEXT PRIMARY KEY, body TEXT NOT NULL, published INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS publisher(id INTEGER PRIMARY KEY CHECK(id=1), token TEXT NOT NULL);''')
   db.execute('INSERT OR IGNORE INTO publisher VALUES(1,?)',(uuid.uuid4().hex,))
 @contextmanager
 def connect(self):
  db=sqlite3.connect(self.database,timeout=20)
  try:
   with db:yield db
  finally:db.close()
 def accept(self,tickets,revision):
  if isinstance(revision,bool) or not isinstance(revision,int) or not 0<=revision<2**63:raise ValueError('Nonnegative ordered integer revision required')
  prepared=[];seen=set()
  for t in tickets:
   key=identity(t)
   if key in seen:raise ValueError('Duplicate ticket key in batch; reject whole batch')
   seen.add(key);body=canonical(t);digest=hashlib.sha256(body.encode()).hexdigest();prepared.append((key,body,digest))
  counts={'received':len(prepared),'changed':0,'unchanged':0,'stale':0,'duplicate':0}
  with self.connect() as db:
   db.execute('BEGIN IMMEDIATE')
   for key,body,digest in prepared:
    old=db.execute('SELECT hash FROM revisions WHERE key=? AND revision=?',(key,revision)).fetchone()
    if old:
     if old[0]!=digest:raise ValueError('Conflicting payload for same key and revision')
     counts['duplicate']+=1;continue
    current=db.execute('SELECT revision,hash FROM tickets WHERE key=?',(key,)).fetchone()
    db.execute('INSERT INTO revisions VALUES(?,?,?)',(key,revision,digest))
    if current and revision<current[0]:counts['stale']+=1;continue
    if current and revision==current[0]:raise ValueError('Conflicting revision')
    db.execute('INSERT INTO tickets VALUES(?,?,?,?) ON CONFLICT(key) DO UPDATE SET revision=excluded.revision,hash=excluded.hash,body=excluded.body',(key,revision,digest,body))
    if current and current[1]==digest:counts['unchanged']+=1;continue
    event_id=hashlib.sha256(canonical([key,revision,digest]).encode()).hexdigest()
    event={'event_id':event_id,'ticket_key':key,'revision':revision,'payload_sha256':digest,'ticket_json':body}
    db.execute('INSERT INTO outbox(event_id,body) VALUES(?,?)',(event_id,canonical(event)));counts['changed']+=1
  return counts
 def publish(self,directory):
  directory=Path(directory);directory.mkdir(parents=True,exist_ok=True);published=0
  with self.connect() as db:
   token=db.execute('SELECT token FROM publisher WHERE id=1').fetchone()[0]
   already=db.execute('SELECT count(*) FROM outbox WHERE published=1').fetchone()[0]
  marker=directory/'.publisher'
  if marker.exists():
   if marker.read_text()!=token:raise ValueError('Directory belongs to another publisher')
  else:
   if already:raise ValueError('Published events exist: restore their directory including publisher marker, do not silently change destination')
   with marker.open('x') as f:f.write(token);f.flush();os.fsync(f.fileno())
  with self.connect() as db:
   pending=db.execute('SELECT event_id,body FROM outbox WHERE published=0 ORDER BY rowid').fetchall()
  for event_id,body in pending:
   path=directory/(event_id+'.json');content=(body+'\n').encode()
   if path.exists():
    if path.read_bytes()!=content:raise ValueError('Immutable event file conflict')
   else:
    # Only final .json files are consumed. A crash before rename leaves an ignored tmp.
    tmp=directory/(event_id+'.pending')
    with tmp.open('wb') as f:f.write(content);f.flush();os.fsync(f.fileno())
    os.replace(tmp,path)
    if os.name=='posix':
     handle=os.open(directory,os.O_RDONLY)
     try:os.fsync(handle)
     finally:os.close(handle)
   with self.connect() as db:db.execute('UPDATE outbox SET published=1 WHERE event_id=?',(event_id,))
   published+=1
  return published
 def current(self):
  with self.connect() as db:return [json.loads(x[0]) for x in db.execute('SELECT body FROM tickets ORDER BY key')]
