"""Select by predeclared development loss, export and prove inference parity."""
import json,pickle,hashlib,time,sys,platform
import numpy as np,pandas as pd,sklearn
from pathlib import Path
from search_models import HERE,predict
from export_trees import export_tree_model
from scoring.portable import predict as portable_predict

def main():
 report=json.loads((HERE/'evaluation.json').read_text());chosen={}
 for task in ['severity','occurrence']:
  rows=[r for r in report['results'] if r['task']==task and r['development_score'] is not None]
  chosen[task]=min(rows,key=lambda r:r['development_score'])
 with (HERE/'private_fitted_models.pkl').open('rb') as f:models=pickle.load(f)
 artifact={'feature_version':'expanded-retrospective-v1','model_label':'Random forest magnitude + gradient boosting occurrence','train_end':report['train_end'],'calibration_end':report['calibration_end'],'cutoff':chosen['severity']['cutoff'],'selection':'Minimum temporal-development loss by task; no final-period winner switching.','source_data':'5% deterministic eligible sample from original ticket census; retrospective closed tickets only.','families':{t:r['family'] for t,r in chosen.items()}}
 df=pd.read_pickle(HERE/'private_features.pkl');df=df[df.discount_ratio<=1];evidence={};start=time.monotonic()
 for task,r in chosen.items():
  family=r['family'];model=models[family+'_'+task];artifact[task]=export_tree_model(model,family,task)
  expected=predict(model,family,task,df);actual=np.array([portable_predict(artifact[task],row) for row in df.to_dict('records')]);error=float(np.max(np.abs(expected-actual)))
  if error>1e-10:raise ValueError(f'Portable inference mismatch: {task} {error}')
  evidence[task]={'family':family,'rows':len(df),'max_absolute_error':error,'features':r['features'],'tree_count':len(artifact[task]['trees'])}
 artifact['model_version']=hashlib.sha256(json.dumps(artifact,sort_keys=True,allow_nan=False).encode()).hexdigest()
 folder=HERE.parents[1]/'runtime/selected_model_20261206';folder.mkdir(exist_ok=True)
 (folder/'model.json').write_text(json.dumps(artifact,allow_nan=False,separators=(',',':'))+'\n')
 (HERE/'selected_model.json').write_text(json.dumps({'selection':chosen,'artifact':str(folder.relative_to(HERE.parents[1]))+'/model.json','model_version':artifact['model_version'],'parity':evidence,'seconds':time.monotonic()-start,'python':platform.python_version(),'sklearn':sklearn.__version__},indent=2)+'\n')
 print(json.dumps({'model_version':artifact['model_version'],'parity':evidence,'seconds':time.monotonic()-start}),flush=True)
if __name__=='__main__':main()
