import sys,unittest,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from review_app.real_store import filters,row_ticket,RealStore
from review_app.databricks_store import Unavailable
class RealStoreTests(unittest.TestCase):
 def test_filters_are_bound_and_dates_validated(self):
  clause,values=filters({'location':"x' OR true --",'start':'2026-07-01','period':'last3'},['2026-07-01','2026-07-03','2026-07-08','2026-07-12'])
  self.assertNotIn(values['location'],clause);self.assertEqual(values['last3'],'2026-07-03')
  with self.assertRaises(ValueError):filters({'start':'not-a-date'},[])
 def test_missing_model_remains_unestimated(self):
  c={'ticket_key':'a','case_id':'b','BusinessDate':'2026-07-01','LocationId':1,'policy_confirmed':False,'evidence_snapshot':'s','policy_version':'p'}
  row={'candidate_json':json.dumps({'case':c,'classification':'POLICY_ONLY','is_candidate':True}),'ticket_id':'123','model_version':'version'}
  t=row_ticket(row);self.assertIsNone(t['observed']);self.assertIsNone(t['expected']);self.assertTrue(t['flagged'])
  result=json.loads(row['candidate_json']);result['features']={'discount_amount':14.,'gross':50.};row['candidate_json']=json.dumps(result);t=row_ticket(row);self.assertEqual(t['observed'],14.);self.assertIsNone(t['expected'])
 def test_write_conflict_has_actionable_retry_message(self):
  class FailedSql:
   def run(self,*args,**kwargs):raise Unavailable('DELTA_CONCURRENT_APPEND.ROW_LEVEL_CHANGES')
  store=RealStore.__new__(RealStore);store.sql=FailedSql()
  with self.assertRaisesRegex(ValueError,'Another reviewer'):store.write_action('UPDATE')
 def test_queue_is_paged_and_summary_is_full_population(self):
  class Sql:
   def __init__(self):self.calls=[]
   def run(self,q,**params):
    self.calls.append((q,params))
    if q.startswith('DESCRIBE HISTORY'):return [{'version':'4'}]
    if ' AS key,' in q:return []
    if 'GROUP BY location,date_trunc' in q:return []
    if 'count(*) total' in q:return [{'total':'2000000','flagged':'100000','scorable':'90000','excess':'200000'}]
    if 'SELECT count(*) n' in q:return [{'n':'51'}]
    if 'SELECT * FROM q' in q:return []
    raise AssertionError(q)
  s=RealStore.__new__(RealStore);s.sql=Sql();s.publication=lambda:{'update':'u','versions':{},'table':'pinned_table','days':['2026-07-01'],'locations':['1']};s.table='workflow_table';s.completed=lambda:'u'
  r=s.data({'page':'999','status':'CLOSED','search':"x'"})
  self.assertEqual(r['page'],{'index':2,'size':25,'total':51});self.assertEqual(r['summary']['total'],2000000)
  paged=[(q,p) for q,p in s.sql.calls if 'SELECT * FROM q' in q][0];self.assertIn('LIMIT 25 OFFSET 50',paged[0]);self.assertEqual(paged[1]['search'],"x'");self.assertNotIn("x'",paged[0])
  with self.assertRaises(ValueError):s.data({'status':'made-up'})
  s.completed=lambda:'changed-update'
  with self.assertRaises(Unavailable):s.data({})
if __name__=='__main__':unittest.main()
