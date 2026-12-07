import sys,unittest
from pathlib import Path
import numpy as np,pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'experiments/model_selection_20261206'))
from search_models import SelectedTAN,fit_model,predict
class SelectionTests(unittest.TestCase):
 def test_tan_constant_conditional_variables_keep_connected_graph(self):
  d=pd.DataFrame({'a':[1]*20,'b':[2]*20,'has_discount':[1]*20,'discount_ratio':[.1]*10+[.2]*10})
  m=SelectedTAN(10,['a','b'],[]).fit(d)
  self.assertEqual(sum(p>=0 for p in m.parents),1)
  self.assertTrue(np.allclose(m.predict_proba(d).sum(1),1))
 def test_fractional_uses_target_weights(self):
  d=pd.DataFrame({'log_gross':[1.]*20,'has_discount':[1]*20,'discount_ratio':[.2]*20})
  m=fit_model('logit','severity',{'C':.1},['log_gross'],d)
  self.assertTrue(np.allclose(predict(m,'logit','severity',d),.2,atol=.001))
if __name__=='__main__':unittest.main()
