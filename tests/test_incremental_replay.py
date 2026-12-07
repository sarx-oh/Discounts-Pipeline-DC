import unittest,tempfile,json,sys,hashlib,copy
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from incremental.replay import replay
from incremental.events import TicketOutbox
from review_app.service import ReviewService
from fixtures import ticket
class ReplayTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)
  m={'numeric':['log_gross'],'categorical':[],'medians':[0.],'missing_indicators':[],'means':[0.],'scales':[1.],'categories':[],'coefficients':[0.],'intercept':0.}
  self.model={'severity':m,'occurrence':m,'cutoff':.2};self.model['model_version']=hashlib.sha256(json.dumps(self.model,sort_keys=True,allow_nan=False).encode()).hexdigest()
  self.channels={'9001':'In-Store'};self.policy={'policy_ids':[520],'version':'test','policy_mapping_confirmed':False,'policy_scope_confirmed':False}
  self.t=ticket(1);self.t['Discounts'][0]['DiscountId']=520
 def tearDown(self):self.tmp.cleanup()
 def run_batch(self,rows,revision=1):return replay(rows,revision,self.path,self.model,self.channels,self.policy)
 def test_end_to_end_and_one_ticket_correction(self):
  self.assertEqual(self.run_batch([self.t])['scored_tickets'],1)
  service=ReviewService(self.path/'review.sqlite');a=service.current_queue()[0];self.assertEqual(a['receipt_status'],'AVAILABLE');self.assertEqual(a['receipt']['Id'],1)
  self.assertEqual(self.run_batch([self.t])['scored_tickets'],0)
  correction=copy.deepcopy(self.t);correction['Discounts'][0]['DiscountId']=9001
  self.assertEqual(self.run_batch([correction],2)['scored_tickets'],1);self.assertEqual(service.current_queue(),[])
  self.assertFalse(service.case(a['evidence']['case_id'])['is_current'])
 def test_failure_before_publish_retains_old_queue_and_retries(self):
  with patch('incremental.replay.score_ticket',side_effect=RuntimeError('simulated processing failure')):
   with self.assertRaises(RuntimeError):self.run_batch([self.t])
  self.assertEqual(ReviewService(self.path/'review.sqlite').current_queue(),[])
  self.assertEqual(self.run_batch([self.t])['scored_tickets'],1)
 def test_crash_after_publication_before_consumption_is_idempotent(self):
  self.run_batch([self.t]);out=TicketOutbox(self.path/'outbox.sqlite')
  with out.connect() as db:db.execute('DELETE FROM consumed_events')
  retry=self.run_batch([self.t]);self.assertFalse(retry['publication_result']['published']);self.assertEqual(len(ReviewService(self.path/'review.sqlite').current_queue()),1)
 def test_dimension_change_requires_explicit_rescore(self):
  self.run_batch([self.t]);self.channels['9001']='Renamed'
  with self.assertRaises(ValueError):self.run_batch([self.t],2)
if __name__=='__main__':unittest.main()
