import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from review_app.insights import build_insights


def row(location,kind,total,flagged,**kw):
 return dict(location=location,classification=kind,total=total,flagged=flagged,week='2026-05-04',excess=flagged*10,estimated=flagged,closed=0,follow_up=0,active_days=3,first_date='2026-05-04',last_date='2026-05-10',**kw)

class InsightTests(unittest.TestCase):
 def test_denominator_peers_and_no_double_count(self):
  rows=[row('1','NOT_FLAGGED',900,0),row('1','OVERLAP',100,100),row('2','NOT_FLAGGED',990,0),row('2','STATISTICAL_ONLY',10,10)]
  a=build_insights(rows)
  self.assertEqual(a['totalFlagged'],110);self.assertEqual(a['totalTickets'],2000)
  self.assertEqual(sum(g['flagged'] for g in a['groups']),110)
  g=a['groups'][0];self.assertEqual(g['population'],1000);self.assertEqual(g['rate'],.1)
  l=a['locations'][0];self.assertEqual(l['ratio'],10);self.assertTrue(l['elevated']);self.assertEqual(l['peerTotal'],1000)
 def test_small_samples_and_zero_peer_rate_not_claimed(self):
  for rows in ([row('1','OVERLAP',10,10),row('2','NOT_FLAGGED',1000,0)], [row('1','OVERLAP',1000,1000)]):
   a=build_insights(rows);self.assertIsNone(a['locations'][0]['ratio']);self.assertFalse(a['locations'][0]['elevated'])
 def test_history_progress_preserved_without_mutation(self):
  r=row('1','OVERLAP',10,10);r.update(closed=3,follow_up=2,estimated=8)
  before=dict(r);g=build_insights([r])['groups'][0]
  self.assertEqual((g['pending'],g['open'],g['unestimated']),(5,7,2));self.assertEqual(r,before)
 def test_weeks_consolidate_into_one_investigation(self):
  a=row('1','OVERLAP',10,10);b=row('1','OVERLAP',20,20);b['week']='2026-05-11';b['last_date']='2026-05-17'
  g=build_insights([a,b])['groups']
  self.assertEqual(len(g),1);self.assertEqual(g[0]['weeks'],2);self.assertEqual(g[0]['flagged'],30);self.assertEqual(g[0]['total'],30)
 def test_empty(self):
  self.assertEqual(build_insights([])['groups'],[])
