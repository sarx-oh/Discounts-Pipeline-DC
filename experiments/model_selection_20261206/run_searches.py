import subprocess,sys,json,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
results=[]
for task in ['severity','occurrence']:
 for family in ['logit','hgb','elasticnet','forest','extra_trees','tan']:
  name=family+'_'+task;start=time.monotonic()
  with (HERE/(name+'.log')).open('a') as log:
   p=subprocess.run([sys.executable,str(HERE/'search_models.py'),'--family',family,'--task',task,'--trials','25'],stdout=log,stderr=subprocess.STDOUT)
  results.append({'study':name,'exit_code':p.returncode,'seconds':time.monotonic()-start})
  (HERE/'search_progress.json').write_text(json.dumps(results,indent=2));print(json.dumps(results[-1]),flush=True)
if any(r['exit_code'] for r in results):raise SystemExit(1)
