"""Exercise revision sequencing and identical-code replay locally before spending remote updates."""
import contextlib,hashlib,importlib.util,io,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
spec=importlib.util.spec_from_file_location('trial_preparation',ROOT/'tools/prepare_event_trial.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
class TrialPreparationTests(unittest.TestCase):
 def test_quality_trial_after_previous_corrections_and_replays(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp)
   for relative in ['configs/detection_prototype.json','src/scoring/comparison.py']:
    dest=root/relative;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text((ROOT/relative).read_text())
   model={'numeric':['log_gross'],'categorical':[],'medians':[0.],'missing_indicators':[],'means':[0.],'scales':[1.],'categories':[],'coefficients':[0.],'intercept':0.}
   artifact={'severity':model,'occurrence':model,'cutoff':.2}
   artifact['model_version']=hashlib.sha256(json.dumps(artifact,sort_keys=True,allow_nan=False).encode()).hexdigest()
   path=root/'runtime/frozen_baseline_20261202/model.json';path.parent.mkdir(parents=True);path.write_text(json.dumps(artifact))
   stages=[('initial',41),('new',1),('correction',1),('repeat',0),('optimize',0),('correction_after_optimize',1),('repeat',0),('quality_optimize',0),('quality_bootstrap',0),('quality_strict',0),('quality_correction',1),('repeat',0),('late_revision',0),('repeat',0),('final_new',1),('repeat',0)]
   with patch.object(module,'ROOT',root):
    expected_tickets=41
    for stage,changed in stages:
     if stage in ('new','final_new'):expected_tickets+=1
     with contextlib.redirect_stdout(io.StringIO()):module.prepare(stage)
     directory=root/'runtime/event_trial_full';report=json.loads((directory/('prepared_'+stage+'.json')).read_text())
     self.assertEqual(report['input_changes']['changed'],changed,stage)
     self.assertEqual(report['expected_tickets'],expected_tickets)
     # Simulate the deployment record only; no Databricks calls are made.
     (directory/'remote.json').write_text(json.dumps({'bundle_sha256':report['source_sha256']}))
   self.assertEqual(len(list((directory/'events').glob('*.json'))),47)
   self.assertEqual(report['expected_child_counts']['silver_items_sold'],79)
   self.assertEqual(report['expected_child_counts']['silver_discounts'],74)
   self.assertIn("QUALITY_REFRESH_POLICY = 'incremental_strict'",(directory/'pipeline.py').read_text())
if __name__=='__main__':unittest.main()
