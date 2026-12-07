import unittest,tempfile,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from review_app.service import ReviewService
class FlowTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.db=self.root/'test.sqlite';self.service=ReviewService(self.db)
  self.case={'case_id':'synthetic-case','ticket_key':'synthetic-ticket','evidence_snapshot':'synthetic-snapshot','policy_version':'test','policy_confirmed':False}
  member={'case_id':self.case['case_id'],'ticket_key':self.case['ticket_key'],'is_alert':True,'arms':['B_POLICY_PLUS_CONTEXT'],'alert_type':'STATISTICAL_ONLY'}
  for name,data in [('cases',[self.case]),('pilot',{'snapshot':'synthetic-snapshot','selected':[member]}),('manifest',{'snapshot':'synthetic-snapshot','sources':{'test.items':1}})]:
   (self.root/(name+'.json')).write_text(json.dumps(data))
  self.service.import_run(self.root)
 def tearDown(self):self.tmp.cleanup()
 def event(self,**kw):
  e={'review_event_id':'synthetic-event','case_id':'synthetic-case','reviewed_at':'2026-12-02T12:00:00-06:00','reviewer_id':'SYNTHETIC_TEST_ONLY','decision':'INSUFFICIENT_EVIDENCE','reason_code':'TEST','justification':'Synthetic fixture, not a business review','policy_version':'test','evidence_snapshot':'synthetic-snapshot','review_minutes':1,'previous_review_event_id':None};e.update(kw);return e
 def test_reimport_preserves_decisions(self):
  self.service.record(self.event());self.assertFalse(self.service.import_run(self.root)['imported']);self.assertEqual(len(ReviewService(self.db).case('synthetic-case')['reviews']),1)
 def test_conflicting_snapshot_rejected(self):
  (self.root/'cases.json').write_text(json.dumps([{**self.case,'policy_confirmed':True}]))
  with self.assertRaises(ValueError):self.service.import_run(self.root)
 def test_no_confirmed_breach_without_confirmed_policy(self):
  with self.assertRaises(ValueError):self.service.record(self.event(decision='CONFIRMED_POLICY_BREACH'))
 def test_wrong_evidence_rejected(self):
  with self.assertRaises(ValueError):self.service.record(self.event(evidence_snapshot='other'))
 def test_stale_correction_and_duplicate_rejected(self):
  self.service.record(self.event())
  with self.assertRaises(ValueError):self.service.record(self.event())
  with self.assertRaises(ValueError):self.service.record(self.event(review_event_id='new'))
  self.service.record(self.event(review_event_id='new',previous_review_event_id='synthetic-event',reviewed_at='2026-12-02T12:01:00-06:00'))
  self.assertEqual(len(self.service.case('synthetic-case')['reviews']),2)
 def test_unknown_and_budget_rejected(self):
  with self.assertRaises(ValueError):self.service.case('absent')
  with self.assertRaises(ValueError):self.service.queue('synthetic-snapshot',0)
  self.assertEqual(len(self.service.queue('synthetic-snapshot',1)),1)
 def test_receipt_lineage_and_missing_evidence(self):
  self.assertEqual(self.service.case('synthetic-case')['receipt_status'],'MISSING')
  p=self.root/'receipt.json';bundle={'snapshot':'receipt-snapshot','sources':{'test.items':2},'records':{'synthetic-ticket':{'ticket_key':'synthetic-ticket'}}}
  p.write_text(json.dumps(bundle))
  with self.assertRaises(ValueError):self.service.attach_receipts('synthetic-snapshot',p)
  bundle['sources']['test.items']=1;p.write_text(json.dumps(bundle))
  self.service.attach_receipts('synthetic-snapshot',p)
  self.assertEqual(ReviewService(self.db).case('synthetic-case')['receipt_snapshot'],'receipt-snapshot')
  bundle['records']['synthetic-ticket']['changed']=True;p.write_text(json.dumps(bundle))
  with self.assertRaises(ValueError):self.service.attach_receipts('synthetic-snapshot',p)
if __name__=='__main__':unittest.main()
