"""Secondary alternatives with distinct objectives; not ranked as fraud detectors."""
import json,time
import numpy as np,pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor,IsolationForest
from sklearn.metrics import mean_pinball_loss
from threadpoolctl import threadpool_limits
from search_models import HERE,fit_model,SEED

def main():
 df=pd.read_pickle(HERE/'private_features.pkl');df=df[df.discount_ratio<=1];tr=df[df.BusinessDate<='2026-06-30'];cal=df[(df.BusinessDate>'2026-06-30')&(df.BusinessDate<='2026-07-25')];test=df[df.BusinessDate>'2026-07-25']
 study=json.loads((HERE/'hgb_severity.json').read_text());spec=study['best'];out=[]
 with threadpool_limits(limits=2):
  template=fit_model('hgb','severity',spec['params'],spec['features'],tr[tr.discount_ratio>0]);pre=template[0];xt=pre.transform(tr[tr.discount_ratio>0]);xv=pre.transform(test[test.discount_ratio>0]);xall=pre.transform(test)
  for q in [.90,.95,.99]:
   est=HistGradientBoostingRegressor(loss='quantile',quantile=q,max_iter=120,max_leaf_nodes=15,min_samples_leaf=40,early_stopping=False,categorical_features=template[-1].categorical_features,random_state=SEED).fit(xt,tr.loc[tr.discount_ratio>0,'discount_ratio'])
   pred=np.clip(est.predict(xv),0,1);y=test.loc[test.discount_ratio>0,'discount_ratio'].to_numpy();out.append({'family':'quantile','quantile':q,'n':len(y),'pinball_loss':float(mean_pinball_loss(y,pred,alpha=q)),'upper_bound_coverage':float(np.mean(y<=pred)),'flagged':int(np.sum(y>pred))})
  # Unsupervised contextual rarity: no target, discount amount or residual in inputs.
  pre.fit(tr);a=pre.transform(tr);b=pre.transform(cal);c=pre.transform(test)
  iso=IsolationForest(n_estimators=150,max_samples=512,random_state=SEED,n_jobs=2).fit(a);cutoff=float(np.quantile(-iso.score_samples(b),.95));score=-iso.score_samples(c);flags=score>cutoff
  out.append({'family':'isolation_forest','n':len(test),'cutoff_calibration_p95':cutoff,'flagged':int(flags.sum()),'flagged_with_discount':int(np.sum(flags&(test.has_discount.to_numpy()==1))),'objective':'Unusual ticket context, not excessive discount. No precision/recall without labels.'})
 (HERE/'diagnostic_alternatives.json').write_text(json.dumps({'scope':'Secondary descriptive checks; fixed parameters, no claim of exhaustive tuning. Feature set inherited from development HGB search. Final period previously explored.','results':out},indent=2)+'\n');print(json.dumps(out),flush=True)
if __name__=='__main__':main()
