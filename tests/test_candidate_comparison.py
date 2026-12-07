import json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from scoring.comparison import candidate_differences
class ComparisonTests(unittest.TestCase):
 def test_only_numeric_roundoff_is_tolerated(self):
  self.assertEqual(candidate_differences('{"x":0.2,"kind":"A"}','{"kind":"A","x":0.20000000000000004}'),[])
  self.assertTrue(candidate_differences('{"x":0.2}','{"x":0.20001}'))
 def test_classes_types_and_missing_data_are_not_relaxed(self):
  for a,b in [('{"kind":"A"}','{"kind":"B"}'),('{"x":true}','{"x":1}'),('{}','{"x":0}'),(None,'{}')]:self.assertTrue(candidate_differences(a,b))
if __name__=='__main__':unittest.main()
