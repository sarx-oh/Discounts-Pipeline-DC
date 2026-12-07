"""HTTP identity, origin, paging and detail contract without remote calls."""
import os,sys,unittest,importlib.util
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
class RealAppHttpTests(unittest.TestCase):
 def setUp(self):
  class Fake:
   def data(self,args):return {'mode':'databricks','pageRequested':args.get('page'),'serverPaged':True}
   def detail(self,cid):return {'receipt':{'Id':cid},'workflow':[{'id':'history'}]}
   def save(self,body,actor):return {'actor':actor,'action':body['action']}
  with patch.dict(os.environ,{'REAL_DATA':'true','APP_ORIGIN':'https://app.example'}),patch('review_app.real_store.RealStore',Fake):
   spec=importlib.util.spec_from_file_location('http_test_app',ROOT/'deploy/databricks_app/app.py');self.module=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.module)
  self.client=self.module.app.test_client();self.headers={'X-Forwarded-User':'authenticated-id','X-Forwarded-Preferred-Username':'authenticated-user'}
 def test_real_read_contract_and_auth(self):
  self.assertEqual(self.client.get('/api/data').status_code,401)
  with patch.dict(os.environ,{'REAL_DATA':'true'}):
   r=self.client.get('/api/data?page=2',headers=self.headers);self.assertEqual(r.status_code,200);self.assertEqual(r.json['pageRequested'],'2')
   detail=self.client.get('/api/case?id=123',headers=self.headers).json;self.assertEqual(detail['receipt']['Id'],'123');self.assertEqual(detail['workflow'][0]['id'],'history')
 def test_write_actor_is_session_identity(self):
  h={**self.headers,'Origin':'https://app.example','X-Review-Token':self.module.csrf}
  r=self.client.post('/api/workflow',headers=h,json={'action':'FOLLOW_UP','reviewer':'spoofed'});self.assertEqual(r.status_code,200);self.assertEqual(r.json['event']['actor'],'authenticated-user')
  h['Origin']='https://other.example';self.assertEqual(self.client.post('/api/workflow',headers=h,json={'action':'FOLLOW_UP'}).status_code,403)
if __name__=='__main__':unittest.main()
