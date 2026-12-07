"""Fixed-hyperparameter feature ablations, restricted to temporal development folds."""
import json,time
import numpy as np,pandas as pd
from threadpoolctl import threadpool_limits
from sklearn.metrics import log_loss,mean_squared_error
from search_models import HERE,FOLDS,fit_model,predict,BASE_NUM,BASE_CAT

def main():
 df=pd.read_pickle(HERE/'private_features.pkl');df=df[(df.BusinessDate<='2026-07-25')&(df.discount_ratio<=1)]
 results=[]
 for task in ['severity','occurrence']:
  studies=[json.loads(p.read_text()) for p in HERE.glob('*_'+task+'.json') if p.name.split('_')[0] in ['logit','elasticnet','hgb','forest','extra','tan']]
  if len(studies)!=6:raise ValueError('All six searches must finish before selecting ablations')
  best=min(studies,key=lambda s:s['best']['score']);family=best['family'];selected=best['best']['features'];all_features=best['candidate_features']
  groups={'selected':selected,'original_features':[c for c in BASE_NUM+BASE_CAT if c in all_features],'all_eligible':all_features,'selected_without_tips':[c for c in selected if 'tip' not in c],'selected_without_voids':[c for c in selected if 'void' not in c],'selected_without_post_payment_context':[c for c in selected if not any(k in c for k in ['tip','void','duration','payment','card','cash'])]}
  for label,features in groups.items():
   losses=[];start=time.monotonic()
   for end,stop in FOLDS:
    tr=df[df.BusinessDate<=end];va=df[(df.BusinessDate>end)&(df.BusinessDate<=stop)]
    if task=='severity':tr=tr[tr.discount_ratio>0];va=va[va.discount_ratio>0]
    with threadpool_limits(limits=2):m=fit_model(family,task,best['best']['params'],features,tr);p=predict(m,family,task,va)
    y=va.has_discount if task=='occurrence' else va.discount_ratio
    losses.append(float(log_loss(y,np.clip(p,1e-8,1-1e-8))) if task=='occurrence' else float(mean_squared_error(y,p)**.5))
   r={'task':task,'family':family,'group':label,'features':features,'fold_losses':losses,'mean_loss':float(np.mean(losses)),'seconds':time.monotonic()-start};results.append(r);print(json.dumps(r),flush=True)
   (HERE/'feature_ablations.json').write_text(json.dumps({'complete':False,'results':results},indent=2))
 (HERE/'feature_ablations.json').write_text(json.dumps({'complete':True,'scope':'Development folds only. Fixed selected hyperparameters; not an additional model selection on final test.','results':results},indent=2))
if __name__=='__main__':main()
