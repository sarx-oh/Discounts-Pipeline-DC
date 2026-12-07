"""Local single-operator review service. No remote writes or inferred human decisions."""
import json,sqlite3,hashlib
from pathlib import Path
from contextlib import contextmanager
from detection.core import validate_case_review,review_metrics,stable_id
from common.review_contract import validate_review

class ReviewService:
 def __init__(self,path):
  self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True)
  with self.connect() as db:
   db.executescript('''CREATE TABLE IF NOT EXISTS runs(snapshot TEXT PRIMARY KEY,pilot TEXT NOT NULL,manifest TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS cases(case_id TEXT PRIMARY KEY,snapshot TEXT NOT NULL,body TEXT NOT NULL,membership TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS events(event_id TEXT PRIMARY KEY,case_id TEXT NOT NULL,body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS receipts(snapshot TEXT PRIMARY KEY,body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS case_receipts(case_id TEXT PRIMARY KEY,content_hash TEXT NOT NULL,body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS review_settings(key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS publications(publication_id TEXT PRIMARY KEY,content_hash TEXT NOT NULL,body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS incremental_heads(ticket_key TEXT PRIMARY KEY,revision INTEGER NOT NULL,case_id TEXT NOT NULL,is_candidate INTEGER NOT NULL,classification TEXT NOT NULL,model_version TEXT NOT NULL,publication_id TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS incremental_history(ticket_key TEXT NOT NULL,revision INTEGER NOT NULL,model_version TEXT NOT NULL,result_hash TEXT NOT NULL,case_id TEXT NOT NULL,PRIMARY KEY(ticket_key,revision,model_version));
CREATE INDEX IF NOT EXISTS incremental_alerts ON incremental_heads(is_candidate,ticket_key);
CREATE INDEX IF NOT EXISTS review_events_by_case ON events(case_id);''')
 @contextmanager
 def connect(self):
  db=sqlite3.connect(self.path,timeout=20);db.row_factory=sqlite3.Row
  try:
   with db:yield db
  finally:db.close()
 def import_run(self,folder):
  folder=Path(folder)
  data={name:json.loads((folder/name).read_text()) for name in ['cases.json','pilot.json','manifest.json']}
  cases=data['cases.json'];pilot=data['pilot.json'];manifest=data['manifest.json'];snapshot=manifest['snapshot']
  if pilot['snapshot']!=snapshot:raise ValueError('Pilot snapshot mismatch')
  byid={c['case_id']:c for c in cases}
  if len(byid)!=len(cases):raise ValueError('Duplicate case identity')
  chosen=pilot['selected'];ids=[x['case_id'] for x in chosen];keys=[x['ticket_key'] for x in chosen]
  if len(set(ids))!=len(ids) or len(set(keys))!=len(keys):raise ValueError('Duplicate pilot selection')
  for member in chosen:
   c=byid.get(member['case_id'])
   if not c or c['ticket_key']!=member['ticket_key'] or c['evidence_snapshot']!=snapshot:raise ValueError('Case lineage mismatch')
  # Compare complete input identity before accepting an idempotent reimport.
  fingerprint={name:hashlib.sha256((folder/name).read_bytes()).hexdigest() for name in data}
  lineage=json.dumps({'source_manifest':manifest,'import_sha256':fingerprint},sort_keys=True)
  with self.connect() as db:
   db.execute('BEGIN IMMEDIATE')
   old=db.execute('SELECT manifest FROM runs WHERE snapshot=?',(snapshot,)).fetchone()
   if old:
    if old['manifest']!=lineage:raise ValueError('Snapshot already exists with different content')
    return {'snapshot':snapshot,'selected':len(chosen),'imported':False}
   db.execute('INSERT INTO runs VALUES(?,?,?)',(snapshot,json.dumps(pilot),lineage))
   for m in chosen:db.execute('INSERT INTO cases VALUES(?,?,?,?)',(m['case_id'],snapshot,json.dumps(byid[m['case_id']]),json.dumps(m)))
  return {'snapshot':snapshot,'selected':len(chosen),'imported':True}
 def case(self,case_id):
  with self.connect() as db:
   row=db.execute('SELECT body,membership,snapshot FROM cases WHERE case_id=?',(case_id,)).fetchone()
   if row is None:raise ValueError('Unknown case')
   events=[json.loads(x['body']) for x in db.execute('SELECT body FROM events WHERE case_id=? ORDER BY rowid',(case_id,))]
  with self.connect() as db:
   linked=db.execute('SELECT body FROM receipts WHERE snapshot=?',(row['snapshot'],)).fetchone()
  evidence=json.loads(row['body'])
  with self.connect() as db:
   head=db.execute('SELECT case_id,revision,is_candidate FROM incremental_heads WHERE ticket_key=?',(evidence['ticket_key'],)).fetchone()
   direct=db.execute('SELECT body FROM case_receipts WHERE case_id=?',(case_id,)).fetchone()
  bundle=json.loads(linked['body']) if linked else None
  receipt=json.loads(direct['body']) if direct else bundle['records'].get(evidence['ticket_key']) if bundle else None
  return {'evidence':evidence,'selection':json.loads(row['membership']),'reviews':events,'receipt':receipt,
          'receipt_status':'AVAILABLE' if receipt is not None else 'MISSING',
          'receipt_snapshot':evidence['evidence_snapshot'] if direct else bundle['snapshot'] if receipt is not None else None,
          'is_current':None if head is None else head['case_id']==case_id,
          'current_case_id':head['case_id'] if head else None}
 def queue(self,snapshot,budget=50,include_controls=False):
  if isinstance(budget,bool) or not isinstance(budget,int) or not 1<=budget<=100:raise ValueError('Budget must be 1..100')
  with self.connect() as db:
   run=db.execute('SELECT pilot FROM runs WHERE snapshot=?',(snapshot,)).fetchone()
   if not run:raise ValueError('Unknown snapshot')
   # Preserve the original pilot selection, rather than invent a new model ranking.
   selected=json.loads(run['pilot'])['selected']
  selected=[m for m in selected if include_controls or m['is_alert']]
  return [self.case(m['case_id']) for m in selected[:budget]]
 def record(self,event):
  with self.connect() as db:
   db.execute('BEGIN IMMEDIATE')
   row=db.execute('SELECT body FROM cases WHERE case_id=?',(event.get('case_id'),)).fetchone()
   if row is None:raise ValueError('Unknown case')
   case=json.loads(row['body'])
   head=db.execute('SELECT case_id FROM incremental_heads WHERE ticket_key=?',(case['ticket_key'],)).fetchone()
   if head and head['case_id']!=case['case_id']:raise ValueError('Superseded evidence: open the current ticket before reviewing')
   existing={x['event_id']:json.loads(x['body']) for x in db.execute('SELECT * FROM events')}
   validate_case_review(event,json.loads(row['body']),existing,validate_review)
   if any(str(event.get(k,'')).startswith('REPLACE_') for k in ['review_event_id','reviewed_at','reviewer_id','reason_code','justification']):raise ValueError('Unfilled template')
   encoded=json.dumps(event,allow_nan=False)
   db.execute('INSERT INTO events VALUES(?,?,?)',(event['review_event_id'],event['case_id'],encoded))
  return event
 def summary(self,snapshot):
  with self.connect() as db:
   row=db.execute('SELECT pilot FROM runs WHERE snapshot=?',(snapshot,)).fetchone()
   if row is None:raise ValueError('Unknown snapshot')
   events=[json.loads(x['body']) for x in db.execute('SELECT e.body FROM events e JOIN cases c ON c.case_id=e.case_id WHERE c.snapshot=?',(snapshot,))]
  return review_metrics(json.loads(row['pilot']),events)

 def attach_receipts(self,snapshot,path):
  bundle=json.loads(Path(path).read_text())
  if not isinstance(bundle.get('records'),dict) or not bundle.get('snapshot'):raise ValueError('Invalid receipt bundle')
  with self.connect() as db:
   db.execute('BEGIN IMMEDIATE')
   run=db.execute('SELECT manifest FROM runs WHERE snapshot=?',(snapshot,)).fetchone()
   if not run:raise ValueError('Unknown snapshot')
   source=json.loads(run['manifest'])['source_manifest']['sources']
   versions=bundle.get('sources',{})
   if not versions or any(name not in source or source[name]!=version for name,version in versions.items()):raise ValueError('Receipt source versions do not match candidate sources')
   if any(not isinstance(row,dict) or row.get('ticket_key')!=key for key,row in bundle['records'].items()):raise ValueError('Receipt identity mismatch')
   encoded=json.dumps(bundle,sort_keys=True,allow_nan=False)
   old=db.execute('SELECT body FROM receipts WHERE snapshot=?',(snapshot,)).fetchone()
   if old and old['body']!=encoded:raise ValueError('Receipt bundle already linked; cannot replace evidence')
   if not old:db.execute('INSERT INTO receipts VALUES(?,?)',(snapshot,encoded))
   keys=[json.loads(x['body'])['ticket_key'] for x in db.execute('SELECT body FROM cases WHERE snapshot=?',(snapshot,))]
  return {'selected_cases':len(keys),'receipts_available':sum(k in bundle['records'] for k in keys),'snapshot':snapshot}

 def import_current(self,publication):
  """Atomically publish local replay results. Remote collector must be implemented separately.

  The mode restriction prevents a self-asserted file from masquerading as a verified
  Databricks update. Local publication integrity is verified, not cloud execution.
  """
  if publication.get('source_mode')!='LOCAL_REPLAY':raise ValueError('Only LOCAL_REPLAY accepted; remote completion verification is not wired yet')
  if publication.get('status')!='COMPLETED' or publication.get('quality_status')!='PASS':raise ValueError('Incomplete or failed update cannot be published')
  publication_id=publication.get('publication_id');version=publication.get('model_version')
  if not isinstance(publication_id,str) or not publication_id or not isinstance(version,str) or not version:raise ValueError('Publication and model identity required')
  rows=publication['rows'];keys=[r['candidate']['case']['ticket_key'] for r in rows]
  if len(keys)!=len(set(keys)):raise ValueError('Duplicate ticket in publication')
  encoded=json.dumps(publication,sort_keys=True,allow_nan=False);fingerprint=hashlib.sha256(encoded.encode()).hexdigest()
  counts={'updated':0,'stale':0,'unchanged':0}
  with self.connect() as db:
   db.execute('BEGIN IMMEDIATE')
   old=db.execute('SELECT content_hash FROM publications WHERE publication_id=?',(publication_id,)).fetchone()
   if old:
    if old['content_hash']!=fingerprint:raise ValueError('Publication identity reused with different content')
    return {'published':False,**counts}
   active=db.execute("SELECT value FROM review_settings WHERE key='active_model'").fetchone()
   if active and active['value']!=version:raise ValueError('Model switch needs an explicit rescore publication protocol')
   db.execute("INSERT OR IGNORE INTO review_settings VALUES('active_model',?)",(version,))
   for row in rows:
    result=row['candidate'];case=result['case'];key=case['ticket_key'];revision=row['revision'];kind=result['classification'];flag=result['is_candidate']
    if isinstance(revision,bool) or not isinstance(revision,int) or not 0<=revision<2**63:raise ValueError('Invalid revision')
    if kind not in ['POLICY_ONLY','STATISTICAL_ONLY','OVERLAP','NOT_FLAGGED'] or not isinstance(flag,bool) or flag!=(kind!='NOT_FLAGGED'):raise ValueError('Candidate classification mismatch')
    if any(not isinstance(case.get(k),str) or not case[k].strip() for k in ['case_id','ticket_key','evidence_snapshot','policy_version','detector_version']):raise ValueError('Case lineage required')
    if case['case_id']!=stable_id('ticket',key,case['evidence_snapshot']):raise ValueError('Case identity does not match evidence snapshot')
    if case['detector_version']!=version:raise ValueError('Mixed model versions in publication')
    expected_reasons={'POLICY_ONLY':{'POLICY_COMBINATION_CANDIDATE'},'STATISTICAL_ONLY':{'HIGH_CONDITIONAL_DISCOUNT'},'OVERLAP':{'POLICY_COMBINATION_CANDIDATE','HIGH_CONDITIONAL_DISCOUNT'},'NOT_FLAGGED':set()}[kind]
    if set(case['reasons'])!=expected_reasons:raise ValueError('Reasons do not match classification')
    if case['status']!='UNREVIEWED':raise ValueError('Scoring cannot supply a human decision')
    result_hash=hashlib.sha256(json.dumps(result,sort_keys=True,allow_nan=False).encode()).hexdigest()
    previous=db.execute('SELECT result_hash FROM incremental_history WHERE ticket_key=? AND revision=? AND model_version=?',(key,revision,version)).fetchone()
    if previous:
     if previous['result_hash']!=result_hash:raise ValueError('Conflicting scoring result at same revision/model')
     counts['unchanged']+=1;continue
    head=db.execute('SELECT * FROM incremental_heads WHERE ticket_key=?',(key,)).fetchone()
    if head and head['model_version']!=version:raise ValueError('Model switch needs an explicit rescore publication protocol')
    body=json.dumps(case,sort_keys=True,allow_nan=False)
    existing=db.execute('SELECT body FROM cases WHERE case_id=?',(case['case_id'],)).fetchone()
    if existing and json.loads(existing['body'])!=case:raise ValueError('Immutable case identity collision')
    if not existing:
     member={'ticket_key':key,'case_id':case['case_id'],'is_alert':flag,'alert_type':kind,'arms':[],'selection_probability':None,'selection_probability_scope':'incremental operational queue; no evaluation sampling'}
     db.execute('INSERT INTO cases VALUES(?,?,?,?)',(case['case_id'],case['evidence_snapshot'],body,json.dumps(member)))
    if 'receipt' in row:
     receipt=row['receipt']
     receipt_key=hashlib.sha256(f"{receipt['Id']}:{receipt['LocationId']}:{receipt['BusinessDate']}".encode()).hexdigest()
     if receipt_key!=key:raise ValueError('Receipt belongs to another ticket')
     receipt_body=json.dumps(receipt,sort_keys=True,allow_nan=False);receipt_hash=hashlib.sha256(receipt_body.encode()).hexdigest()
     prior=db.execute('SELECT content_hash FROM case_receipts WHERE case_id=?',(case['case_id'],)).fetchone()
     if prior and prior['content_hash']!=receipt_hash:raise ValueError('Immutable receipt conflict')
     if not prior:db.execute('INSERT INTO case_receipts VALUES(?,?,?)',(case['case_id'],receipt_hash,receipt_body))
    db.execute('INSERT INTO incremental_history VALUES(?,?,?,?,?)',(key,revision,version,result_hash,case['case_id']))
    if head and revision<head['revision']:counts['stale']+=1;continue
    db.execute('INSERT INTO incremental_heads VALUES(?,?,?,?,?,?,?) ON CONFLICT(ticket_key) DO UPDATE SET revision=excluded.revision,case_id=excluded.case_id,is_candidate=excluded.is_candidate,classification=excluded.classification,model_version=excluded.model_version,publication_id=excluded.publication_id',(key,revision,case['case_id'],int(flag),kind,version,publication_id))
    counts['updated']+=1
   db.execute('INSERT INTO publications VALUES(?,?,?)',(publication_id,fingerprint,encoded))
  return {'published':True,**counts}

 def current_queue(self,budget=50,location=None,include_reviewed=False):
  if isinstance(budget,bool) or not isinstance(budget,int) or not 1<=budget<=100:raise ValueError('Budget must be 1..100')
  where=['h.is_candidate=1'];args=[]
  if location is not None:
   where.append("CAST(json_extract(c.body,'$.LocationId') AS TEXT)=?");args.append(str(location))
  if not include_reviewed:where.append('NOT EXISTS (SELECT 1 FROM events e WHERE e.case_id=h.case_id)')
  # Filter/order/limit inside SQLite: do not materialize the full candidate population in Python.
  sql="SELECT h.case_id FROM incremental_heads h JOIN cases c ON c.case_id=h.case_id WHERE "+' AND '.join(where)+" ORDER BY CASE WHEN h.classification IN ('POLICY_ONLY','OVERLAP') THEN 0 ELSE 1 END, COALESCE(json_extract(c.body,'$.model_evidence.excess_amount'),0) DESC, h.ticket_key LIMIT ?"
  with self.connect() as db:ids=[row['case_id'] for row in db.execute(sql,[*args,budget])]
  return [self.case(case_id) for case_id in ids]
