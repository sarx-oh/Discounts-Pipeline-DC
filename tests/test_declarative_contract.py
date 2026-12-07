"""Local declaration/lineage checks, not substitutes for Spark execution or benchmarks."""
import unittest,sys,json,re,types,runpy,importlib.util,hashlib
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from pipeline_sources import pipeline_source,query_document
class DeclarativeTests(unittest.TestCase):
 def test_query_extraction_is_reproducible(self):
  spec=importlib.util.spec_from_file_location('generator',ROOT/'tools/generate_ldp_queries.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
  self.assertEqual(m.extract()['queries'],query_document(ROOT)['queries'])
 def declarations(self,bundled=False,mode='bridge',quality_policy='auto',materialize=False):
  flows=[]
  registered={}
  def decorator(**kw):
   def register(fn):
    self.assertNotIn(kw['name'],registered);registered[kw['name']]=fn;fn._declaration=kw;return fn
   return register
  dp=types.ModuleType('pyspark.pipelines');dp.materialized_view=decorator;dp.temporary_view=decorator;dp.expect_all_or_fail=lambda checks:lambda fn:fn
  dp.table=decorator
  dp.create_streaming_table=lambda **kw:decorator(**kw)(lambda:None)
  dp.create_auto_cdc_flow=lambda **kw:flows.append(kw)
  pyspark=types.ModuleType('pyspark');pyspark.pipelines=dp;sql=types.ModuleType('pyspark.sql');sql.functions=types.ModuleType('pyspark.sql.functions')
  class Conf:
   def get(self,key,default=None):return {'applebees.source_bronze':'workspace.applebees_test_f1e4901c804c_bronze','applebees.reference_prefix':'workspace.applebees_test_f1e4901c804c','applebees.ingestion_mode':mode,'applebees.events_path':'/Volumes/workspace/isolated/events'}.get(key,default)
  with patch.dict(sys.modules,{'pyspark':pyspark,'pyspark.pipelines':dp,'pyspark.sql':sql,'pyspark.sql.functions':sql.functions}):
   if bundled:
    spec=importlib.util.spec_from_file_location('bundler',ROOT/'tools/bundle_ldp.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    exec(compile(m.bundle(quality_refresh_policy=quality_policy,materialize_ticket_features=materialize),'pipeline.py','exec'),{'spark':types.SimpleNamespace(conf=Conf(),read=types.SimpleNamespace(table=lambda name:types.SimpleNamespace(schema='test-schema')))})
   else:
    runpy.run_path(str(ROOT/'src/declarative/pipeline.py'),init_globals={'spark':types.SimpleNamespace(conf=Conf(),read=types.SimpleNamespace(table=lambda name:types.SimpleNamespace(schema='test-schema')))})
  if mode=='events':
   self.assertEqual(len(flows),1);self.assertEqual(flows[0]['sequence_by'],'revision');self.assertFalse(flows[0]['ignore_null_updates'])
   self.assertNotIn('apply_as_deletes',flows[0])
  return registered
 def test_every_generated_dependency_declared(self):
  declared=self.declarations();q=query_document(ROOT)['queries']
  for entry in q.values():
   for name in re.findall(r'\b(?:silver_|gold_|eda_)\w+',entry['query']):self.assertIn(name,declared)
  self.assertIn('phase4_equivalence',declared)
  self.assertNotIn('gold_review_cases',declared)
 def test_deployment_without_file_global(self):
  self.assertEqual(set(self.declarations()),set(self.declarations(bundled=True)))
 def test_event_mode_declares_sequenced_upserts(self):
  declared=self.declarations(bundled=True,mode='events')
  self.assertIn('ticket_events',declared);self.assertIn('parsed_ticket_events',declared);self.assertIn('bronze_checks',declared)
 def test_internal_projections_are_views(self):
  # Regression: independently persisted private copies resolved to empty snapshots remotely.
  text=pipeline_source(ROOT)
  self.assertIn("if private:return dp.temporary_view(name=name)(fn)",text)
  self.assertNotIn('private=private',text)
 def test_bundled_scoring_matches_source_including_policy(self):
  import tempfile
  from fixtures import ticket
  from scoring.ticket import score_ticket
  m={'numeric':['log_gross'],'categorical':[],'medians':[0.],'missing_indicators':[],'means':[0.],'scales':[1.],'categories':[],'coefficients':[0.],'intercept':0.}
  artifact={'severity':m,'occurrence':m,'cutoff':.2}
  artifact['model_version']=hashlib.sha256(json.dumps(artifact,sort_keys=True,allow_nan=False).encode()).hexdigest()
  spec=importlib.util.spec_from_file_location('bundler_scoring',ROOT/'tools/bundle_ldp.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  with tempfile.TemporaryDirectory() as tmp:
   path=Path(tmp)/'model.json';path.write_text(json.dumps(artifact));text=module.bundle(path)
   path.write_text(json.dumps({**artifact,'cutoff':999.}))
   with self.assertRaisesRegex(ValueError,'fingerprint mismatch'):module.bundle(path)
  helpers=text[text.index('import hashlib, math, json'):text.index("if MODE=='events' and FROZEN_MODEL is not None:")]
  namespace={};exec(helpers,namespace)
  policy=json.loads((ROOT/'configs/detection_prototype.json').read_text());raw=ticket(1);raw['Discounts'][0]['DiscountId']=policy['policy_ids'][0]
  self.assertEqual(namespace['score_ticket'](json.dumps(raw),'In-Store',artifact,policy),score_ticket(json.dumps(raw),'In-Store',artifact,policy))
 def test_expanded_tree_bundle_matches_source(self):
  import tempfile
  from fixtures import ticket
  from scoring.ticket import score_ticket
  model={'kind':'forest','task':'severity','numeric':['tip_gross_ratio'],'categorical':[],'medians':[0.],'categories':[], 'trees':[{'nodes':[[0,.1,1,2,0.,False,False,-1],[-1,0,0,0,.1,True,False,-1],[-1,0,0,0,.3,True,False,-1]],'bitsets':[]}]}
  artifact={'feature_version':'expanded-retrospective-v1','severity':model,'occurrence':{**model,'task':'occurrence'},'cutoff':.2}
  artifact['model_version']=hashlib.sha256(json.dumps(artifact,sort_keys=True,allow_nan=False).encode()).hexdigest()
  spec=importlib.util.spec_from_file_location('bundler_expanded',ROOT/'tools/bundle_ldp.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  with tempfile.TemporaryDirectory() as tmp:
   path=Path(tmp)/'model.json';path.write_text(json.dumps(artifact));text=module.bundle(path)
  helpers=text[text.index('import hashlib, math, json'):text.index("if MODE=='events' and FROZEN_MODEL is not None:")];namespace={};exec(helpers,namespace)
  policy=json.loads((ROOT/'configs/detection_prototype.json').read_text());raw=ticket(1)
  actual=namespace['score_ticket'](json.dumps(raw),'In-Store',artifact,policy)
  self.assertEqual(actual,score_ticket(json.dumps(raw),'In-Store',artifact,policy))
  self.assertAlmostEqual(actual['case']['model_evidence']['expected_ratio'],.3)
  artifact['feature_version']='unknown'
  with self.assertRaisesRegex(ValueError,'Unsupported feature version'):score_ticket(json.dumps(raw),'In-Store',artifact,policy)
 def test_quality_policy_is_explicit_and_does_not_change_dimensions(self):
  declared=self.declarations(bundled=True,quality_policy='incremental_strict')
  for name in ['silver_item_quality','silver_ticket_quality','silver_reference_quality']:self.assertEqual(declared[name]._declaration['refresh_policy'],'incremental_strict')
  self.assertEqual(declared['silver_dim_items']._declaration['refresh_policy'],'auto')
  self.assertEqual(self.declarations(bundled=True)['silver_item_quality']._declaration['refresh_policy'],'auto')
 def test_shared_ticket_features_are_materialized_without_changing_sql(self):
  import ast
  spec=importlib.util.spec_from_file_location('bundler_shared',ROOT/'tools/bundle_ldp.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  def queries(text):
   return next(ast.literal_eval(node.value) for node in ast.parse(text).body if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='QUERIES' for t in node.targets))
  before=queries(module.bundle(inline_parameters=True))
  after=queries(module.bundle(inline_parameters=True,materialize_ticket_features=True))
  for name in before:self.assertEqual(before[name]['query'],after[name]['query'])
  self.assertEqual(after['eda_tickets']['kind'],'materialized_view')
  declared=self.declarations(bundled=True,materialize=True)
  self.assertIn('table_properties',declared['eda_tickets']._declaration)
 def test_no_imperative_writes_or_driver_actions(self):
  text=pipeline_source(ROOT)
  for token in ['.saveAsTable(','.collect(','.toPandas(','.write.','CREATE OR REPLACE TABLE','ALTER TABLE']:self.assertNotIn(token,text)
if __name__=='__main__':unittest.main()
