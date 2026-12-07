import unittest,tempfile,json,sys,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from review_app.service import ReviewService
from scoring.ticket import score_ticket
from fixtures import ticket
class ReviewIntegrationTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.service=ReviewService(Path(self.temp.name)/'test.sqlite')
  m={'numeric':['log_gross'],'categorical':[],'medians':[0.],'missing_indicators':[],'means':[0.],'scales':[1.],'categories':[],'coefficients':[0.],'intercept':0.}
  self.model={'model_version':'test-frozen','severity':m,'occurrence':m,'cutoff':.2};self.policy={'policy_ids':[520],'version':'test','policy_mapping_confirmed':False,'policy_scope_confirmed':False}
 def tearDown(self):self.temp.cleanup()
 def candidate(self,flag=True,number=1):
  t=ticket(number)
  if flag:t['Discounts'][0]['DiscountId']=520
  return score_ticket(json.dumps(t),'In-Store',self.model,self.policy)
 def publication(self,id,result,revision=1):return {'publication_id':id,'source_mode':'LOCAL_REPLAY','status':'COMPLETED','quality_status':'PASS','model_version':'test-frozen','rows':[{'revision':revision,'candidate':result}]}
 def decision(self,case,id='test-event'):
  return {'review_event_id':id,'case_id':case['case_id'],'reviewed_at':'2026-12-02T12:00:00-06:00','reviewer_id':'SYNTHETIC_TEST_ONLY','decision':'INSUFFICIENT_EVIDENCE','reason_code':'TEST','justification':'Synthetic review fixture only','policy_version':case['policy_version'],'evidence_snapshot':case['evidence_snapshot'],'review_minutes':1,'previous_review_event_id':None}
 def test_correction_retracts_alert_and_preserves_review(self):
  a=self.candidate();self.service.import_current(self.publication('first',a));self.assertEqual(len(self.service.current_queue()),1)
  self.service.record(self.decision(a['case']));self.assertEqual(self.service.current_queue(),[])
  b=self.candidate(False);self.service.import_current(self.publication('corrected',b,2));self.assertEqual(self.service.current_queue(include_reviewed=True),[])
  previous=self.service.case(a['case']['case_id']);self.assertFalse(previous['is_current']);self.assertEqual(len(previous['reviews']),1)
  with self.assertRaises(ValueError):self.service.record(self.decision(a['case'],'late-review'))
  self.assertEqual(self.service.case(b['case']['case_id'])['reviews'],[])
 def test_new_evidence_requires_new_review(self):
  a=self.candidate();self.service.import_current(self.publication('first',a));self.service.record(self.decision(a['case']))
  t=ticket(1);t['Discounts'][0]['DiscountId']=520;t['TrafficCount']=2;b=score_ticket(json.dumps(t),'In-Store',self.model,self.policy)
  self.service.import_current(self.publication('changed-context',b,2));queue=self.service.current_queue();self.assertEqual(len(queue),1);self.assertEqual(queue[0]['reviews'],[])
 def test_failed_or_unverified_cloud_update_rejected(self):
  for field,value in [('status','FAILED'),('quality_status','FAIL'),('source_mode','DATABRICKS')]:
   p=self.publication('bad',self.candidate());p[field]=value
   with self.assertRaises(ValueError):self.service.import_current(p)
  self.assertEqual(self.service.current_queue(),[])
 def test_atomic_batch_and_identity_conflicts(self):
  a=self.candidate();p=self.publication('mixed',a);bad=self.candidate(number=2);bad['case']['status']='JUSTIFIED';p['rows'].append({'revision':1,'candidate':bad})
  with self.assertRaises(ValueError):self.service.import_current(p)
  self.assertEqual(self.service.current_queue(),[])
  p=self.publication('ok',a);self.service.import_current(p);self.assertFalse(self.service.import_current(p)['published'])
  p['rows'][0]['revision']=2
  with self.assertRaises(ValueError):self.service.import_current(p)
 def test_stale_revision_does_not_restore_old_alert(self):
  self.service.import_current(self.publication('new',self.candidate(False),2));self.service.import_current(self.publication('late',self.candidate(),1));self.assertEqual(self.service.current_queue(),[])
 def test_model_changes_cannot_mix_queues(self):
  self.service.import_current(self.publication('initial',self.candidate()))
  b=self.candidate(number=2);b['case']['detector_version']='different';p=self.publication('other',b);p['model_version']='different'
  with self.assertRaises(ValueError):self.service.import_current(p)
if __name__=='__main__':unittest.main()
