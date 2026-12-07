import unittest,tempfile,json,hashlib,sys,uuid,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from incremental.replay import replay
from review_app.web import dataset,record_review
from fixtures import ticket
class WebAdapterTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
  m={'numeric':['log_gross'],'categorical':[],'medians':[0.],'missing_indicators':[],'means':[0.],'scales':[1.],'categories':[],'coefficients':[0.],'intercept':0.}
  self.model={'severity':m,'occurrence':m,'cutoff':.2};self.model['model_version']=hashlib.sha256(json.dumps(self.model,sort_keys=True,allow_nan=False).encode()).hexdigest()
  self.policy={'policy_ids':[520],'version':'test','policy_mapping_confirmed':False,'policy_scope_confirmed':False}
  self.t=ticket(1);self.t['Discounts'][0]['DiscountId']=520;other=ticket(2)
  replay([self.t,other],1,self.root,self.model,{'9001':'In-Store'},self.policy);self.db=self.root/'review.sqlite'
 def tearDown(self):self.tmp.cleanup()
 def test_current_population_includes_unflagged_and_does_not_invent_currency(self):
  before=hashlib.sha256(self.db.read_bytes()).hexdigest();d=dataset(self.db)
  self.assertEqual(len(d['tickets']),2);self.assertIsNone(d['currency']);self.assertFalse(d['writable']);self.assertEqual(d['reviews'],[])
  self.assertEqual(before,hashlib.sha256(self.db.read_bytes()).hexdigest())
 def event(self):
  t=next(t for t in dataset(self.db)['tickets'] if t['flagged'])
  return {'id':str(uuid.uuid4()),'caseId':t['caseId'],'at':'2026-12-03T12:00:00+00:00','reviewer':'Synthetic tester','decision':'JUSTIFIED','note':'Synthetic evidence reviewed','minutes':2}
 def test_decision_roundtrips_and_cannot_confirm_unmapped_policy(self):
  e=self.event();record_review(self.db,e);self.assertEqual(dataset(self.db)['reviews'][0]['note'],e['note'])
  e.update(id=str(uuid.uuid4()),decision='CONFIRMED_POLICY_BREACH',previous=e['id'],at='2026-12-03T12:01:00+00:00')
  with self.assertRaises(ValueError):record_review(self.db,e)
 def test_stale_evidence_cannot_be_reviewed(self):
  event=self.event();record_review(self.db,event);changed=copy.deepcopy(self.t);changed['TrafficCount']=8
  replay([changed],2,self.root,self.model,{'9001':'In-Store'},self.policy)
  d=dataset(self.db);self.assertTrue(any(t['caseId']==event['caseId'] and not t['current'] for t in d['archived']));self.assertEqual(len(d['reviews']),1)
  event['id']=str(uuid.uuid4())
  with self.assertRaisesRegex(ValueError,'Superseded'):record_review(self.db,event)
 def test_missing_database_is_not_created(self):
  path=self.root/'missing.sqlite'
  with self.assertRaises(ValueError):dataset(path)
  self.assertFalse(path.exists())
if __name__=='__main__':unittest.main()
