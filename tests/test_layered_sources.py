"""Layer assembly must retain ordering, one SQL source and path boundaries."""
import json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from pipeline_sources import manifest,query_document,pipeline_source,source_path
class LayerSourcesTests(unittest.TestCase):
 def test_all_sources_are_layered_and_unique(self):
  m=manifest();paths=[q['path'] for q in m['queries']]
  self.assertEqual(len(paths),len(set(paths)))
  self.assertTrue(all(p.startswith(('src/transformations/silver/','src/transformations/gold/')) for p in paths))
  self.assertTrue(all('query' not in q for q in m['queries']))
  self.assertFalse((ROOT/'src/declarative/queries.json').exists())
 def test_reference_loader_is_replaced_in_bundle(self):
  from bundle_ldp import bundle,MARKER
  self.assertEqual(pipeline_source().count(MARKER),1)
  self.assertNotIn(MARKER,bundle());self.assertNotIn('__file__',bundle())
 def test_reject_source_outside_repository(self):
  with tempfile.TemporaryDirectory() as d:
   with self.assertRaises(ValueError):source_path(Path(d),'../outside.py')
 def test_sql_edit_is_read_from_single_source(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);(root/'src/transformations/silver').mkdir(parents=True)
   m={'query_metadata':{},'queries':[{'name':'test','kind':'temporary_view','path':'src/transformations/silver/test.sql'}]}
   (root/'src/transformations/manifest.json').write_text(json.dumps(m));p=root/'src/transformations/silver/test.sql';p.write_text('SELECT 1\n')
   self.assertEqual(query_document(root)['queries']['test']['query'],'SELECT 1')
   p.write_text('SELECT 2\n');self.assertEqual(query_document(root)['queries']['test']['query'],'SELECT 2')
