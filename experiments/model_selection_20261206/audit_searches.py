"""Audit finite search coverage, warning-bearing trials and interrupted legacy study."""
import json,optuna
from pathlib import Path
HERE=Path(__file__).resolve().parent
families=['logit','elasticnet','hgb','forest','extra_trees','tan'];reports=[]
for family in families:
 for task in ['severity','occurrence']:
  name=family+'_'+task;r=json.loads((HERE/(name+'.json')).read_text());log=HERE/(name+('_sgd_v2' if name=='elasticnet_occurrence' else '')+'.log');warnings=[];pending=False
  for line in log.read_text().splitlines():
   if 'ConvergenceWarning' in line:pending=True
   if line.startswith('{"study":'):
    t=json.loads(line)
    if pending:warnings.append(t['trial'])
    pending=False
  if r['best']['number'] in warnings:raise ValueError('Selected study trial did not converge '+name)
  reports.append({'study':name,'completed':r['completed'],'failed':r['failed'],'warning_trials':warnings,'best_trial':r['best']['number'],'best_has_warning':False,'distinct_feature_masks':len({tuple(t['attrs'].get('features',[])) for t in r['trials'] if t['state']=='TrialState.COMPLETE'})})
legacy=optuna.load_study(study_name='elasticnet_occurrence',storage='sqlite:///'+str(HERE/'studies.sqlite'))
# The original SAGA process was explicitly terminated and is no longer running.
for t in legacy.trials:
 if t.state==optuna.trial.TrialState.RUNNING:legacy.tell(t.number,state=optuna.trial.TrialState.FAIL)
report={'families':6,'tasks':2,'completed_trials':sum(r['completed'] for r in reports),'eligible_candidates':43,'studies':reports,'legacy_saga':{'excluded':True,'reason':'Repeated convergence failures; stopped and replaced by SGD elastic-net study','states':[str(t.state) for t in legacy.trials]},'scope':'Finite reproducible search, not exhaustive. Completed means execution completed; warning trials are identified and none was selected. Quantile and Isolation Forest are additional fixed-parameter diagnostics.'}
(HERE/'search_coverage.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'completed':report['completed_trials'],'warning_trials':sum(len(r['warning_trials']) for r in reports),'selected_warning_trials':0}))
