"""Local incremental scoring adapter for already validated per-ticket features.
The raw-ticket -> feature contract is a separate pipeline stage.
"""
import hashlib,json,sqlite3
from contextlib import contextmanager
from pathlib import Path
from scoring.portable import score

class IncrementalScorer:
 def __init__(self,database,artifact):
  self.path=Path(database);self.path.parent.mkdir(parents=True,exist_ok=True);self.artifact=artifact
  unsigned={k:v for k,v in artifact.items() if k!='model_version'}
  expected=hashlib.sha256(json.dumps(unsigned,sort_keys=True,allow_nan=False).encode()).hexdigest()
  if artifact['model_version']!=expected:raise ValueError('Model artifact fingerprint mismatch')
  with self.connect() as db:
   db.execute('CREATE TABLE IF NOT EXISTS scores(ticket_key TEXT,model_version TEXT,revision INTEGER,feature_hash TEXT,result TEXT,PRIMARY KEY(ticket_key,model_version))')
 @contextmanager
 def connect(self):
  db=sqlite3.connect(self.path,timeout=20)
  try:
   with db:yield db
  finally:db.close()
 def score_batch(self,rows):
  keys=[r['ticket_key'] for r in rows]
  if len(keys)!=len(set(keys)):raise ValueError('Duplicate ticket in scoring batch')
  processed=0;reused=0;stale=0;results=[];version=self.artifact['model_version']
  fields=set(self.artifact['severity']['numeric']+self.artifact['severity']['categorical']+self.artifact['occurrence']['numeric']+self.artifact['occurrence']['categorical']+['discount_ratio','has_discount'])
  with self.connect() as db:
   db.execute('BEGIN IMMEDIATE')
   for r in rows:
    key=r['ticket_key'];revision=r['revision']
    if not isinstance(key,str) or not key or isinstance(revision,bool) or not isinstance(revision,int) or not 0<=revision<2**63:raise ValueError('Invalid ticket identity/revision')
    features=r['features']
    if not fields.issubset(features):raise ValueError('Missing feature fields; use explicit null for missing values')
    encoded=json.dumps({k:features[k] for k in sorted(fields)},sort_keys=True,allow_nan=False)
    digest=hashlib.sha256(encoded.encode()).hexdigest()
    old=db.execute('SELECT revision,feature_hash,result FROM scores WHERE ticket_key=? AND model_version=?',(key,version)).fetchone()
    if old and revision<old[0]:stale+=1;continue
    if old and revision==old[0] and digest!=old[1]:raise ValueError('Conflicting features at same revision')
    if old and digest==old[1]:result=json.loads(old[2]);reused+=1
    else:result=score(self.artifact,features);processed+=1
    db.execute('INSERT INTO scores VALUES(?,?,?,?,?) ON CONFLICT(ticket_key,model_version) DO UPDATE SET revision=excluded.revision,feature_hash=excluded.feature_hash,result=excluded.result',(key,version,revision,digest,json.dumps(result,allow_nan=False)))
    results.append({'ticket_key':key,'revision':revision,**result})
  return {'scored':processed,'reused':reused,'stale':stale,'results':results}
