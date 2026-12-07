import unittest,sys
from pathlib import Path
import numpy as np,pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT/'experiments/model_selection_20261206')]
from search_models import fit_model,predict
from export_trees import export_tree_model
from scoring.tree_portable import portable_tree_predict
class PortableTreesTests(unittest.TestCase):
 def test_export_matches_numeric_categorical_and_unknown(self):
  rng=np.random.default_rng(42);d=pd.DataFrame({'log_gross':rng.normal(size=300),'channel_name':['A','B','C']*100,'has_discount':[0,1,1]*100,'discount_ratio':[.1,.3,.6]*100})
  for family in ['hgb','forest','extra_trees']:
   for task in ['severity','occurrence']:
    p={'iterations':80,'leaves':7,'min_leaf':10,'learning_rate':.08,'l2':1} if family=='hgb' else {'trees':20,'depth':6,'min_leaf':3,'max_features':1.}
    m=fit_model(family,task,p,['log_gross','channel_name'],d);f=export_tree_model(m,family,task);e=d.head(20).copy();e.loc[0,'channel_name']='UNKNOWN';e.loc[1,'log_gross']=np.nan
    a=predict(m,family,task,e);b=[portable_tree_predict(f,r) for r in e.to_dict('records')];self.assertTrue(np.allclose(a,b,rtol=0,atol=1e-12),(family,task,np.max(np.abs(a-b))))
if __name__=='__main__':unittest.main()
