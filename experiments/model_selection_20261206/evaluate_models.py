"""Final retrospective evaluation; selection uses development scores, not this table."""
import os
os.environ.setdefault('OMP_NUM_THREADS','2');os.environ.setdefault('OPENBLAS_NUM_THREADS','2')
import json,sys,time,pickle,hashlib
from pathlib import Path
import numpy as np,pandas as pd
from sklearn.metrics import mean_squared_error,mean_absolute_error,log_loss,brier_score_loss
from threadpoolctl import threadpool_limits
from search_models import fit_model,predict,SEED
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[1];sys.path.insert(0,str(REPO/'src'))
from scoring.portable import predict as base_predict

def main():
 df=pd.read_pickle(HERE/'private_features.pkl');df=df[df.discount_ratio<=1]
 train=df[df.BusinessDate<='2026-06-30'];cal=df[(df.BusinessDate>'2026-06-30')&(df.BusinessDate<='2026-07-25')];test=df[df.BusinessDate>'2026-07-25'];pos=test.discount_ratio>0
 baseline=json.loads((REPO/'runtime/frozen_baseline_20261202/model.json').read_text())
 base={task:np.array([base_predict(baseline[task],r) for r in test.to_dict('records')]) for task in ['severity','occurrence']}
 basecal=np.array([base_predict(baseline['severity'],r) for r in cal.to_dict('records')]);results=[];predictions=test[['ticket_key','BusinessDate','LocationId','discount_ratio','has_discount','gross']].copy();saved={}
 for task in ['severity','occurrence']:
  for family in ['baseline','logit','elasticnet','hgb','forest','extra_trees','tan']:
   start=time.monotonic()
   if family=='baseline':p=base[task];cp=basecal;spec=None
   else:
    file=HERE/(family+'_'+task+'.json')
    if not file.exists():raise ValueError('Incomplete study '+file.name)
    study=json.loads(file.read_text());spec=study['best'];tr=train[train.discount_ratio>0] if task=='severity' else train
    with threadpool_limits(limits=2):model=fit_model(family,task,spec['params'],spec['features'],tr);p=predict(model,family,task,test);cp=predict(model,family,task,cal)
    saved[family+'_'+task]=model
   result={'family':family,'task':task,'development_score':spec['score'] if spec else None,'features':spec['features'] if spec else baseline[task]['numeric']+baseline[task]['categorical'],'seconds_fit_predict':time.monotonic()-start}
   predictions[family+'_'+task]=p
   if task=='severity':
    y=test.loc[pos,'discount_ratio'].to_numpy();r=y-p[pos];result.update(mae=float(mean_absolute_error(y,p[pos])),rmse=float(mean_squared_error(y,p[pos])**.5),mean_error=float(r.mean()))
    residual=cal.loc[cal.discount_ratio>0,'discount_ratio'].to_numpy()-cp[cal.discount_ratio>0];cutoff=float(np.quantile(residual,.95));flags=pos.to_numpy()&(test.discount_ratio.to_numpy()-p>cutoff);predictions[family+'_flag']=flags
    baseline_flags=pos.to_numpy()&(test.discount_ratio.to_numpy()-base['severity']>baseline['cutoff'])
    def top(mask,expected):
     ix=np.flatnonzero(mask);return set(test.iloc[sorted(ix,key=lambda i:(-float(test.iloc[i].gross*max(test.iloc[i].discount_ratio-expected[i],0)),str(test.iloc[i].ticket_key)))[:50]].ticket_key)
    result.update(cutoff=cutoff,flagged=int(flags.sum()),top50_overlap_baseline=len(top(flags,p)&top(baseline_flags,base['severity'])))
    days=test.loc[pos,'BusinessDate'].to_numpy();gains=pd.DataFrame({'day':days,'gain':(y-base['severity'][pos])**2-(y-p[pos])**2}).groupby('day').gain.agg(['sum','count']);rng=np.random.default_rng(SEED);ix=rng.integers(0,len(gains),(1500,len(gains)));draws=gains['sum'].to_numpy()[ix].sum(1)/gains['count'].to_numpy()[ix].sum(1);result['mse_gain_interval95_by_day']=np.quantile(draws,[.025,.975]).tolist()
    result['locations']=[{'location':str(k),'n':int(len(g)),'rmse':float(np.mean((g.y-g.p)**2)**.5)} for k,g in pd.DataFrame({'location':test.loc[pos,'LocationId'].values,'y':y,'p':p[pos]}).groupby('location') if len(g)>=20]
   else:result.update(log_loss=float(log_loss(test.has_discount,np.clip(p,1e-8,1-1e-8))),brier=float(brier_score_loss(test.has_discount,p)),mean_probability=float(p.mean()),observed_rate=float(test.has_discount.mean()))
   results.append(result);print({k:v for k,v in result.items() if k not in ['locations','features']},flush=True)
 predictions.to_pickle(HERE/'private_evaluation_predictions.pkl')
 with (HERE/'private_fitted_models.pkl').open('wb') as f:pickle.dump(saved,f)
 report={'scope':'Retrospective previously explored final period; tuning and calibration share development window. No fraud labels.','train_end':'2026-06-30','calibration_end':'2026-07-25','evaluation_end':'2026-08-20','n':len(test),'positive':int(pos.sum()),'results':results,'selection_rule':'Development score first; confirm stability and final metrics without selecting another candidate on test.'}
 (HERE/'evaluation.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
if __name__=='__main__':main()
