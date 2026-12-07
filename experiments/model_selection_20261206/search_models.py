"""Temporal feature/hyperparameter search. Never reads final-period outcomes to tune."""
import os
os.environ.setdefault('OMP_NUM_THREADS','2');os.environ.setdefault('OPENBLAS_NUM_THREADS','2')
import sys,json,time,argparse,warnings
from pathlib import Path
import numpy as np,pandas as pd,optuna
from sklearn.pipeline import make_pipeline
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder,OrdinalEncoder,StandardScaler
from sklearn.linear_model import LogisticRegression,ElasticNet,SGDClassifier
from sklearn.ensemble import HistGradientBoostingClassifier,HistGradientBoostingRegressor,RandomForestClassifier,RandomForestRegressor,ExtraTreesClassifier,ExtraTreesRegressor
from sklearn.metrics import log_loss,mean_squared_error,mean_absolute_error,brier_score_loss
from threadpoolctl import threadpool_limits
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[1];sys.path.insert(0,str(REPO/'src'))
from scoring.expanded_features import NUMERIC,CATEGORICAL,BASE_NUM,BASE_CAT
sys.path.insert(0,str(REPO/'experiments/solution_comparison_20261117'))
from models import TAN
import models as legacy_models
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import minimum_spanning_tree
def sparse_mst(weights):
 # Dense SciPy MST drops edges smaller than 1e-8; explicit sparse weights retain
 # the epsilon links required for independent/constant conditional variables.
 return minimum_spanning_tree(csr_matrix(weights))
legacy_models.minimum_spanning_tree=sparse_mst
SEED=20261206
FOLDS=[('2026-05-31','2026-06-30'),('2026-06-30','2026-07-25')]
class SelectedTAN(TAN):
 def __init__(self,strength,nums,cats):super().__init__(strength);self.nums=nums;self.cols=nums+cats
 def encode(self,df,fit=False):
  out=[]
  if fit:self.bins={};self.maps={};self.sizes=[]
  for col in self.cols:
   if col in self.nums:
    vals=pd.to_numeric(df[col],errors='coerce').to_numpy(dtype=float)
    if fit:self.bins[col]=np.unique(np.nanquantile(vals,[.2,.4,.6,.8])) if np.isfinite(vals).any() else np.array([])
    arr=np.searchsorted(self.bins[col],np.nan_to_num(vals,nan=-np.inf),side='right');arr[np.isnan(vals)]=len(self.bins[col])+1;size=len(self.bins[col])+2
   else:
    vals=df[col].fillna('UNKNOWN').astype(str)
    if fit:self.maps[col]={v:i for i,v in enumerate(sorted(vals.unique()))}
    mp=self.maps[col];arr=vals.map(mp).fillna(len(mp)).to_numpy(dtype=int);size=len(mp)+1
   out.append(arr.astype(int))
   if fit:self.sizes.append(size)
  return np.column_stack(out)

def fit_model(family,task,params,features,train):
 nums=[c for c in features if c in NUMERIC];cats=[c for c in features if c in CATEGORICAL];y=train.has_discount if task=='occurrence' else train.discount_ratio
 if family=='tan':return SelectedTAN(params['smoothing'],nums,cats).fit(train)
 tree=family in ('hgb','forest','extra_trees')
 pre=ColumnTransformer([('num',make_pipeline(SimpleImputer(strategy='median',keep_empty_features=True),StandardScaler()) if not tree else SimpleImputer(strategy='median',keep_empty_features=True),nums),('cat',OrdinalEncoder(handle_unknown='use_encoded_value',unknown_value=-1) if tree else OneHotEncoder(handle_unknown='ignore'),cats)])
 if family=='hgb':
  cls=HistGradientBoostingClassifier if task=='occurrence' else HistGradientBoostingRegressor
  est=cls(max_iter=params['iterations'],max_leaf_nodes=params['leaves'],min_samples_leaf=params['min_leaf'],learning_rate=params['learning_rate'],l2_regularization=params['l2'],early_stopping=False,categorical_features=[False]*len(nums)+[True]*len(cats),random_state=SEED)
 elif family in ('forest','extra_trees'):
  cls=(RandomForestClassifier if task=='occurrence' else RandomForestRegressor) if family=='forest' else (ExtraTreesClassifier if task=='occurrence' else ExtraTreesRegressor)
  est=cls(n_estimators=params['trees'],max_depth=params['depth'],min_samples_leaf=params['min_leaf'],max_features=params['max_features'],n_jobs=2,random_state=SEED)
 elif family=='elasticnet' and task=='occurrence':est=SGDClassifier(loss='log_loss',penalty='elasticnet',alpha=params['alpha'],l1_ratio=params['l1_ratio'],max_iter=1000,tol=1e-4,random_state=SEED)
 elif family=='elasticnet' and task=='severity':est=ElasticNet(alpha=params['alpha'],l1_ratio=params['l1_ratio'],max_iter=3000)
 else:est=LogisticRegression(C=params['C'],max_iter=2000,solver='saga' if family=='elasticnet' else 'lbfgs',**({'penalty':'elasticnet','l1_ratio':params['l1_ratio']} if family=='elasticnet' else {}),random_state=SEED)
 model=make_pipeline(pre,est)
 if task=='severity' and family=='logit':
  r=y.to_numpy();model.fit(pd.concat([train,train],ignore_index=True),np.r_[np.ones(len(r)),np.zeros(len(r))],logisticregression__sample_weight=np.r_[r,1-r])
 else:model.fit(train,y)
 return model

def predict(model,family,task,data):
 if family=='tan':return 1-model.predict_proba(data)[:,0] if task=='occurrence' else np.clip(model.predict(data),0,1)
 if task=='occurrence' or family=='logit':return model.predict_proba(data)[:,1]
 return np.clip(model.predict(data),0,1)

def parameters(trial,family,task):
 if family in ('logit','elasticnet'):
  p={'C':trial.suggest_float('C',.003,30,log=True)} if family=='logit' else {'alpha':trial.suggest_float('alpha',1e-5,.1,log=True)}
  if family=='elasticnet':p['l1_ratio']=trial.suggest_float('l1_ratio',.05,.95)
  return p
 if family=='hgb':return {'iterations':trial.suggest_int('iterations',80,240,step=40),'leaves':trial.suggest_categorical('leaves',[7,15,31]),'min_leaf':trial.suggest_int('min_leaf',30,150,step=30),'learning_rate':trial.suggest_float('learning_rate',.025,.15,log=True),'l2':trial.suggest_float('l2',.1,50,log=True)}
 if family in ('forest','extra_trees'):return {'trees':trial.suggest_categorical('trees',[80,140]),'depth':trial.suggest_categorical('depth',[6,10,16,None]),'min_leaf':trial.suggest_int('min_leaf',10,80,step=10),'max_features':trial.suggest_float('max_features',.4,1.)}
 return {'smoothing':trial.suggest_float('smoothing',1,200,log=True)}

def run(family,task,trials):
 df=pd.read_pickle(HERE/'private_features.pkl');dev=df[df.BusinessDate<='2026-07-25'].copy();dev=dev[dev.discount_ratio<=1]
 # Constants removed only from earliest training partition; held-out outcomes never inspected.
 initial=dev[dev.BusinessDate<='2026-05-31'];candidates=[c for c in NUMERIC+CATEGORICAL if initial[c].nunique(dropna=True)>1]
 if any(dev[c].nunique()>255 for c in CATEGORICAL):raise ValueError('Categorical vocabulary exceeds bounded tree representation')
 name=family+'_'+task;optuna.logging.set_verbosity(optuna.logging.WARNING)
 study=optuna.create_study(study_name=name+('_sgd_v2' if family=='elasticnet' and task=='occurrence' else ''),storage='sqlite:///'+str(HERE/'studies.sqlite'),load_if_exists=True,direction='minimize',sampler=optuna.samplers.TPESampler(seed=SEED,n_startup_trials=8))
 if not study.trials:
  for allowed in [set(BASE_NUM+BASE_CAT),set(candidates),{c for c in candidates if not any(x in c for x in ['tip','void','duration','employee'])}]:study.enqueue_trial({'use_'+c:c in allowed for c in candidates})
 def objective(trial):
  selected=[c for c in candidates if trial.suggest_categorical('use_'+c,[True,False])]
  if not selected:raise optuna.TrialPruned('No selected variables')
  p=parameters(trial,family,task);scores=[];details=[];start=time.monotonic()
  for end,stop in FOLDS:
   tr=dev[dev.BusinessDate<=end];va=dev[(dev.BusinessDate>end)&(dev.BusinessDate<=stop)]
   if task=='severity':tr=tr[tr.discount_ratio>0];va=va[va.discount_ratio>0]
   with threadpool_limits(limits=2):m=fit_model(family,task,p,selected,tr);pred=predict(m,family,task,va)
   y=va.has_discount if task=='occurrence' else va.discount_ratio
   loss=float(log_loss(y,np.clip(pred,1e-8,1-1e-8))) if task=='occurrence' else float(mean_squared_error(y,pred)**.5)
   scores.append(loss);details.append({'train_end':end,'validation_end':stop,'n':len(va),'loss':loss,'mae':float(mean_absolute_error(y,pred)),'brier_or_mse':float(mean_squared_error(y,pred))})
  trial.set_user_attr('features',selected);trial.set_user_attr('model_params',p);trial.set_user_attr('folds',details);trial.set_user_attr('seconds',time.monotonic()-start)
  print(json.dumps({'study':name,'trial':trial.number,'score':float(np.mean(scores)),'features':len(selected),'seconds':round(time.monotonic()-start,1)}),flush=True)
  return float(np.mean(scores))
 completed=sum(t.state==optuna.trial.TrialState.COMPLETE for t in study.trials)
 study.optimize(objective,n_trials=max(0,trials-completed),catch=(ValueError,),gc_after_trial=True)
 result={'study':name,'family':family,'task':task,'candidate_features':candidates,'excluded_constant_initial_train':[c for c in NUMERIC+CATEGORICAL if c not in candidates],'completed':sum(t.state==optuna.trial.TrialState.COMPLETE for t in study.trials),'failed':sum(t.state==optuna.trial.TrialState.FAIL for t in study.trials),'best':{'number':study.best_trial.number,'score':study.best_value,'params':study.best_trial.user_attrs['model_params'],'features':study.best_trial.user_attrs['features'],'folds':study.best_trial.user_attrs['folds']},'trials':[{'number':t.number,'state':str(t.state),'value':t.value,'params':t.params,'attrs':t.user_attrs} for t in study.trials]}
 (HERE/(name+'.json')).write_text(json.dumps(result,indent=2,allow_nan=False));return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--family',required=True,choices=['logit','elasticnet','hgb','forest','extra_trees','tan']);p.add_argument('--task',required=True,choices=['occurrence','severity']);p.add_argument('--trials',type=int,default=25);a=p.parse_args();run(a.family,a.task,a.trials)
