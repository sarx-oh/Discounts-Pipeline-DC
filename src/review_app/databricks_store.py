"""Databricks adapter for the bounded Phase 4 trial, not a million-row UI backend.

SQL is parameterized. Delta holds authoritative workflow state; temporary SQLite
is only a disposable validator/projection reusing the local app's exact contract.
A singleton Delta row provides compare-and-swap serialization across app workers.
"""
import json, os, re, sqlite3, tempfile, time, threading
from pathlib import Path
from databricks.sdk import WorkspaceClient
from databricks.sdk.service.sql import StatementParameterListItem
from review_app.web import dataset
from review_app.workflow import SCHEMA, record_action

class Unavailable(RuntimeError): pass

class Sql:
 def __init__(self, client, warehouse): self.client=client; self.warehouse=warehouse
 def run(self, statement, **params):
  api=self.client.statement_execution
  result=api.execute_statement(warehouse_id=self.warehouse,statement=statement,wait_timeout='50s',parameters=[StatementParameterListItem(name=k,value=str(v)) for k,v in params.items()])
  deadline=time.monotonic()+120
  while result.status.state.value in ('PENDING','RUNNING'):
   if time.monotonic()>deadline:
    api.cancel_execution(result.statement_id);raise Unavailable('SQL request timed out. Reload before retrying an action.')
   time.sleep(1);result=api.get_statement(result.statement_id)
  if result.status.state.value!='SUCCEEDED': raise Unavailable('Databricks SQL request failed: '+str(result.status.error))
  if not result.manifest:return []
  if result.manifest.truncated:raise Unavailable('Dataset exceeds the trial app limit.')
  cols=[c.name for c in result.manifest.schema.columns];chunk=result.result;rows=[]
  while chunk:
   rows.extend(dict(zip(cols,row)) for row in (chunk.data_array or []))
   if chunk.next_chunk_index is None:break
   chunk=api.get_statement_result_chunk_n(result.statement_id,chunk.next_chunk_index)
  return rows

def identifier(value,parts):
 if not re.fullmatch(r'[A-Za-z_]\w*(?:\.[A-Za-z_]\w*){'+str(parts-1)+'}',value):raise ValueError('Invalid configured table identifier')
 return value

def project(rows,path):
 """Create a disposable local projection of a single pinned remote publication."""
 db=sqlite3.connect(path)
 try:
  db.executescript('''CREATE TABLE cases(case_id TEXT PRIMARY KEY,body TEXT);
CREATE TABLE incremental_heads(ticket_key TEXT PRIMARY KEY,case_id TEXT,revision INTEGER,is_candidate INTEGER,classification TEXT);
CREATE TABLE case_receipts(case_id TEXT PRIMARY KEY,body TEXT);
CREATE TABLE events(case_id TEXT,body TEXT);
'''+SCHEMA)
  latest={};seen={}
  for row in rows:
   result=json.loads(row['candidate_json']);case=result['case'];receipt=json.loads(row['ticket_json']);key=case['ticket_key'];rev=int(row['revision']);cid=case['case_id']
   identity=(key,rev)
   if identity in seen and seen[identity]!=cid:raise Unavailable('Conflicting revisions in pipeline output')
   seen[identity]=cid
   db.execute('INSERT OR IGNORE INTO cases VALUES(?,?)',(cid,json.dumps(case)))
   db.execute('INSERT OR IGNORE INTO case_receipts VALUES(?,?)',(cid,json.dumps(receipt)))
   if key not in latest or rev>latest[key][2]:latest[key]=(key,cid,rev,int(result['is_candidate']),result['classification'])
  db.executemany('INSERT INTO incremental_heads VALUES(?,?,?,?,?)',latest.values());db.commit()
 finally:db.close()

class Store:
 def __init__(self,client=None):
  self.client=client or WorkspaceClient();self.sql=Sql(self.client,os.environ['DATABRICKS_WAREHOUSE_ID'])
  self.source=identifier(os.environ['SOURCE_SCHEMA'],2);self.table=identifier(os.environ['WORKFLOW_TABLE'],3);self.pipeline=os.environ['PIPELINE_ID']
  self.lock=threading.RLock();self.cache=None
 def completed(self):
  p=self.client.pipelines.get(self.pipeline)
  if p.state.value!='IDLE' or not p.latest_updates or p.latest_updates[0].state.value!='COMPLETED':raise Unavailable('Pipeline is updating or its latest run did not complete. Retry after it finishes.')
  return p.latest_updates[0].update_id
 def publication(self):
  with self.lock:
   update=self.completed()
   if self.cache and self.cache['update']==update:return self.cache
   versions={t:int(self.sql.run(f'DESCRIBE HISTORY {self.source}.{t} LIMIT 1')[0]['version']) for t in ('ticket_score_events','ticket_events')}
   rows=self.sql.run(f'''SELECT s.candidate_json,s.revision,e.ticket_json FROM {self.source}.ticket_score_events VERSION AS OF {versions['ticket_score_events']} s
JOIN {self.source}.ticket_events VERSION AS OF {versions['ticket_events']} e ON s.event_id=e.event_id LIMIT 5001''')
   if len(rows)>5000:raise Unavailable('Trial limit reached. Configure a paginated backend before expanding this population.')
   if not rows:raise Unavailable('No published tickets available.')
   if self.completed()!=update:raise Unavailable('Publication changed during loading; retry.')
   with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'projection.sqlite';project(rows,path);data=dataset(path,True,None)
   data.update(mode='databricks',label='Pipeline trial',coverage='Controlled synthetic tickets processed by the Phase 4 Databricks pipeline. Not the full restaurant population. Follow-up is saved in Databricks.',publication=update,tableVersions=versions)
   self.cache={'update':update,'rows':rows,'data':data};return self.cache
 def state(self):
  rows=self.sql.run(f'SELECT version,events FROM {self.table} WHERE id=1')
  if len(rows)!=1:raise Unavailable('Workflow state is missing or ambiguous; administrator must repair it.')
  return int(rows[0]['version']),json.loads(rows[0]['events'])
 def data(self):
  publication=self.publication();_,events=self.state()
  return {**publication['data'],'workflow':events,'workflowAvailable':True}
 def receipt(self,case_id):
  for row in self.publication()['rows']:
   if json.loads(row['candidate_json'])['case']['case_id']==case_id:return json.loads(row['ticket_json'])
  return None
 def save(self,body,actor):
  # The Delta compare-and-swap is authoritative, not this in-process lock.
  with self.lock:
   publication=self.publication();version,events=self.state()
   with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'validate.sqlite';project(publication['rows'],path)
    db=sqlite3.connect(path)
    with db:db.executemany('INSERT INTO workflow_events VALUES(?,?,?)',[(e['id'],e['key'],json.dumps(e)) for e in events])
    db.close();event=record_action(path,body,actor=actor)
   if any(e['id']==event['id'] for e in events):return event
   event['publication']=publication['update']
   new=json.dumps([*events,event],allow_nan=False)
   if len(new.encode())>2_000_000:raise Unavailable('Trial audit capacity reached. Export and migrate the workflow store before continuing.')
   if self.completed()!=publication['update']:raise ValueError('Pipeline changed. Reload the ticket before saving.')
   self.sql.run(f'UPDATE {self.table} SET version=version+1,events=:events WHERE id=1 AND version=cast(:version AS BIGINT)',events=new,version=version)
   _,saved=self.state()
   found=next((e for e in saved if e['id']==event['id']),None)
   if found is None:raise ValueError('Another reviewer saved an action. Reload before saving.')
   if found['requestHash']!=event['requestHash']:raise ValueError('Action ID already used with different content')
   return found
