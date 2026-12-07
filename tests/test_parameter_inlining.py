"""SQL algebra regression on synthetic rows; SQLite checks do not validate Spark refresh plans."""
import importlib.util,json,random,sqlite3,unittest,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from pipeline_sources import pipeline_source,query_document
spec=importlib.util.spec_from_file_location('inline_proposal',ROOT/'tools/preview_parameter_inlining.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
class ParameterInliningTests(unittest.TestCase):
 def test_preserves_columns_nulls_boundaries_and_results(self):
  queries=query_document(ROOT)['queries'];proposed=module.inline_parameters(queries)
  self.assertIn('CROSS JOIN',queries['eda_tickets']['query'])
  db=sqlite3.connect(':memory:');db.create_function('TRY_DIVIDE',2,lambda x,y:None if x is None or y in (0,None) else x/y)
  db.execute('CREATE TABLE inputs (case_id INTEGER,payment_count INTEGER,item_line_count INTEGER,payment_amount_raw REAL,gratuity_raw REAL,soldprice_sum_unvalidated REAL,assessable INTEGER,reconciliation_error REAL,account_candidate REAL,grossprice_sum_unvalidated REAL,discount_total_raw REAL,positive_tip_records INTEGER,payment_family TEXT)')
  rng=random.Random(1)
  for i in range(200):
   row=[i,rng.choice([0,1]),rng.choice([0,1]),rng.choice([None,0.,10.]),rng.choice([None,-1.,0.,1.]),rng.choice([None,0.,10.]),rng.choice([0,1]),rng.choice([None,-.02,.02,.021,0.]),rng.choice([None,0.,-1.,10.]),rng.choice([None,0.,10.]),rng.choice([None,-1.,0.,10.,10.02,11.]),rng.choice([0,1]),rng.choice(['SOLO_TARJETA','SOLO_EFECTIVO'])]
   db.execute('INSERT INTO inputs VALUES('+','.join('?' for _ in row)+')',row)
  db.execute('CREATE VIEW eda_parameters AS '+queries['eda_parameters']['query'])
  def evaluate(query):
   tail=query.split('classified AS (',1)[1]
   cursor=db.execute('WITH reconciled AS (SELECT * FROM inputs), classified AS ('+tail+' ORDER BY case_id')
   return [x[0] for x in cursor.description],cursor.fetchall()
  self.assertEqual(evaluate(queries['eda_tickets']['query']),evaluate(proposed['eda_tickets']['query']));db.close()
 def test_rejects_nonconstant_parameter_source(self):
  q=query_document(ROOT)['queries'];q['eda_parameters']['query']='SELECT * FROM changing_settings'
  with self.assertRaises(ValueError):module.inline_parameters(q)
if __name__=='__main__':unittest.main()
