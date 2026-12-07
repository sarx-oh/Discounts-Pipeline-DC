import sys,json,tempfile,unittest,threading
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from review_app.databricks_store import Store,Unavailable,project,identifier
from review_app.web import dataset

def rows(revision=1,case='case-one',flag=True):
 c={'case_id':case,'ticket_key':'key-one','BusinessDate':'2026-12-03','LocationId':'1','policy_version':'test','evidence_snapshot':case,'reasons':['HIGH_CONDITIONAL_DISCOUNT'],'model_evidence':{'gross':100,'discount_amount':60,'expected_ratio':.1}}
 return [{'revision':str(revision),'candidate_json':json.dumps({'case':c,'classification':'STATISTICAL_ONLY','is_candidate':flag}),'ticket_json':json.dumps({'Id':1})}]
def action(previous=None):
 import uuid
 return {'id':str(uuid.uuid4()),'key':'key-one','caseId':'case-one','action':'CLOSE','reason':'VERIFIED_RECEIPT','note':'Synthetic adapter verification','previous':previous}
class MemorySql:
 def __init__(self):self.version=0;self.events=[];self.race=False
 def run(self,sql,**p):
  if sql.startswith('SELECT version'):return [{'version':str(self.version),'events':json.dumps(self.events)}]
  if self.race:self.version+=1;self.race=False
  if self.version==int(p['version']):self.events=json.loads(p['events']);self.version+=1
  return []
def store():
 s=Store.__new__(Store);s.table='workspace.test.state';s.lock=threading.RLock();s.sql=MemorySql();s.publication=lambda:{'update':'complete-1','rows':rows()};s.completed=lambda:'complete-1';return s
class DatabricksReviewTests(unittest.TestCase):
 def test_projection_current_history_and_money(self):
  with tempfile.TemporaryDirectory() as tmp:
   path=Path(tmp)/'test.sqlite';project(rows()+rows(2,'case-two'),path);data=dataset(path,True,None)
   self.assertEqual(len(data['tickets']),1);self.assertEqual(len(data['archived']),1);self.assertEqual(data['tickets'][0]['expected'],10);self.assertEqual(data['tickets'][0]['caseId'],'case-two')
 def test_conflicting_revision_fails(self):
  with tempfile.TemporaryDirectory() as tmp:
   with self.assertRaises(Unavailable):project(rows()+rows(1,'different'),Path(tmp)/'test.sqlite')
 def test_persistent_actor_idempotency_and_stale_previous(self):
  s=store();a=action();a['reviewer']='spoofed';e=s.save(a,'signed-in@example.com')
  self.assertEqual(e['reviewer'],'signed-in@example.com');self.assertEqual(e['status'],'CLOSED');self.assertEqual(s.save(a,'signed-in@example.com')['id'],e['id']);self.assertEqual(s.sql.version,1)
  with self.assertRaises(ValueError):s.save(action(),'signed-in@example.com')
 def test_reopen_retains_audit(self):
  s=store();e=s.save(action(),'reviewer');a=action(e['id']);a.update(action='REOPEN',reason=None);s.save(a,'reviewer')
  self.assertEqual(len(s.sql.events),2);self.assertEqual(s.sql.events[0]['status'],'CLOSED');self.assertEqual(s.sql.events[1]['status'],'PENDING')
 def test_cas_conflict_never_claims_saved(self):
  s=store();s.sql.race=True
  with self.assertRaises(ValueError):s.save(action(),'reviewer')
  self.assertEqual(s.sql.events,[])
 def test_incomplete_pipeline_rejected(self):
  s=store();s.pipeline='test';s.client=SimpleNamespace(pipelines=SimpleNamespace(get=lambda _:SimpleNamespace(state=SimpleNamespace(value='RUNNING'),latest_updates=[])))
  with self.assertRaises(Unavailable):Store.completed(s)
 def test_identifier_rejects_injection(self):
  with self.assertRaises(ValueError):identifier('workspace.test;drop',2)

class DatabricksHttpTests(unittest.TestCase):
 def setUp(self):
  import importlib.util,os
  from unittest.mock import patch,MagicMock
  self.fake=MagicMock();self.fake.data.return_value={'mode':'databricks','tickets':[]}
  with patch.dict(os.environ,{'APP_ORIGIN':'https://review.example'}),patch('review_app.databricks_store.Store',return_value=self.fake):
   spec=importlib.util.spec_from_file_location('review_cloud_test',ROOT/'deploy/databricks_app/app.py');self.module=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.module)
  self.client=self.module.app.test_client();self.headers={'X-Forwarded-User':'user-id','X-Forwarded-Preferred-Username':'person@example.com'}
 def test_unauthenticated_denied_health_allowed(self):
  self.assertEqual(self.client.get('/api/data').status_code,401);self.assertEqual(self.client.get('/health').status_code,200)
 def test_identity_from_proxy_and_no_csrf_write(self):
  response=self.client.get('/api/data',headers=self.headers);self.assertEqual(response.json['session']['name'],'person@example.com')
  self.assertEqual(self.client.post('/api/workflow',headers=self.headers,json={}).status_code,403);self.fake.save.assert_not_called()
 def test_cross_origin_denied(self):
  headers={**self.headers,'Origin':'https://evil.example','X-Review-Token':self.module.csrf}
  self.assertEqual(self.client.post('/api/workflow',headers=headers,json={}).status_code,403)
 def test_write_uses_server_actor(self):
  self.fake.save.return_value={'id':'saved'}
  headers={**self.headers,'Origin':'https://review.example','X-Review-Token':self.module.csrf}
  self.assertEqual(self.client.post('/api/workflow',headers=headers,json={'reviewer':'spoofed'}).status_code,200)
  self.assertEqual(self.fake.save.call_args.args[1],'person@example.com')

if __name__=='__main__':unittest.main()
