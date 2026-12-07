import hashlib,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from scoring.incremental import IncrementalScorer
from scoring.portable import predict
class ScoringTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'scores.sqlite'
  m={'numeric':['x'],'categorical':['cat'],'medians':[2.],'missing_indicators':[],'means':[1.],'scales':[2.],'categories':[['known']],'coefficients':[2.,1.],'intercept':0.}
  self.artifact={'format':1,'severity':m,'occurrence':m,'cutoff':.2};self.artifact['model_version']=hashlib.sha256(json.dumps(self.artifact,sort_keys=True,allow_nan=False).encode()).hexdigest();self.scorer=IncrementalScorer(self.path,self.artifact)
 def tearDown(self):self.tmp.cleanup()
 def row(self,key='one',revision=1,x=1):return {'ticket_key':key,'revision':revision,'features':{'x':x,'cat':'known','discount_ratio':.9,'has_discount':1}}
 def test_new_ticket_only_scores_new_one(self):
  self.assertEqual(self.scorer.score_batch([self.row()])['scored'],1)
  result=self.scorer.score_batch([self.row(),self.row('two')]);self.assertEqual(result['scored'],1);self.assertEqual(result['reused'],1)
 def test_restart_reuses_without_inference(self):
  self.scorer.score_batch([self.row()]);s=IncrementalScorer(self.path,self.artifact)
  with patch('scoring.incremental.score',side_effect=AssertionError('Should not infer again')):self.assertEqual(s.score_batch([self.row()])['reused'],1)
 def test_corrected_and_stale(self):
  self.scorer.score_batch([self.row()]);self.assertEqual(self.scorer.score_batch([self.row(revision=2,x=2)])['scored'],1)
  self.assertEqual(self.scorer.score_batch([self.row()])['stale'],1)
  with self.assertRaises(ValueError):self.scorer.score_batch([self.row(revision=2,x=3)])
 def test_missing_and_unknown(self):
  model=self.artifact['severity'];self.assertAlmostEqual(predict(model,{'x':None,'cat':'unseen'}),predict(model,{'x':2.,'cat':'unseen'}))
 def test_artifact_tampering_rejected(self):
  self.artifact['cutoff']=.8
  with self.assertRaises(ValueError):IncrementalScorer(self.path,self.artifact)
if __name__=='__main__':unittest.main()
