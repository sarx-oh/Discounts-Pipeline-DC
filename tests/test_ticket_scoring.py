import sys,unittest,json,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from scoring.ticket import score_ticket
from fixtures import ticket
class TicketScoringTests(unittest.TestCase):
 def setUp(self):
  m={'numeric':['log_gross'],'categorical':[],'medians':[0.],'missing_indicators':[],'means':[0.],'scales':[1.],'categories':[],'coefficients':[0.],'intercept':0.}
  self.model={'model_version':'synthetic-test-only','severity':m,'occurrence':m,'cutoff':.2}
  self.policy={'policy_ids':[518,520,523],'version':'test','policy_mapping_confirmed':False,'policy_scope_confirmed':False}
 def score(self,t):return score_ticket(json.dumps(t),'In-Store',self.model,self.policy)
 def test_not_flagged_is_not_a_control_or_a_human_decision(self):
  x=self.score(ticket(1));self.assertEqual(x['classification'],'NOT_FLAGGED');self.assertEqual(x['case']['status'],'UNREVIEWED');self.assertFalse(x['is_candidate'])
 def test_policy_and_correction_provenance(self):
  t=ticket(1);t['Discounts'][0]['DiscountId']=520
  a=self.score(t);self.assertEqual(a['classification'],'POLICY_ONLY');self.assertFalse(a['case']['policy_confirmed'])
  t['Discounts'][0]['DiscountId']=9001;b=self.score(t)
  self.assertFalse(b['is_candidate']);self.assertNotEqual(a['case']['case_id'],b['case']['case_id'])
 def test_ineligible_correction_replaces_statistical_flag(self):
  t=ticket(1);self.model['cutoff']=-1
  a=self.score(t);self.assertTrue(a['is_candidate'])
  t['Payments']=[];b=self.score(t);self.assertFalse(b['is_candidate']);self.assertEqual(b['scoring_status'],'INELIGIBLE')
if __name__=='__main__':unittest.main()
