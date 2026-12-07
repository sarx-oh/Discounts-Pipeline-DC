"""Permutation sensitivity on development validation only, not causal attribution."""
import json,pickle
import pandas as pd,numpy as np
from sklearn.inspection import permutation_importance
from threadpoolctl import threadpool_limits
from search_models import HERE,SEED

def main():
 selection=json.loads((HERE/'selected_model.json').read_text())['selection']
 with (HERE/'private_fitted_models.pkl').open('rb') as f:models=pickle.load(f)
 df=pd.read_pickle(HERE/'private_features.pkl');va=df[(df.BusinessDate>'2026-06-30')&(df.BusinessDate<='2026-07-25')&(df.discount_ratio<=1)];out={}
 for task,r in selection.items():
  d=va[va.discount_ratio>0] if task=='severity' else va;features=r['features'];y=d.discount_ratio if task=='severity' else d.has_discount
  with threadpool_limits(limits=2):p=permutation_importance(models[r['family']+'_'+task],d[features],y,scoring='neg_root_mean_squared_error' if task=='severity' else 'neg_log_loss',n_repeats=3,random_state=SEED,n_jobs=1)
  out[task]=sorted([{'feature':c,'loss_increase_mean':float(a),'std':float(b)} for c,a,b in zip(features,p.importances_mean,p.importances_std)],key=lambda r:-r['loss_increase_mean'])
 (HERE/'permutation_importance.json').write_text(json.dumps({'scope':'July development validation, three seeded permutations. Correlated variables can share or mask importance; no causal interpretation.','results':out},indent=2)+'\n');print('PASS',flush=True)
if __name__=='__main__':main()
