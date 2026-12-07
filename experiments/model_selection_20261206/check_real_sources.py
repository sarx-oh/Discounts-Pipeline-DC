import sys,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE.parents[1]/'src'))
from databricks.sdk import WorkspaceClient
from review_app.databricks_store import Sql
s=Sql(WorkspaceClient(profile='applebees'),'1e882596e2d90b44');results={}
for schema in ['applebees_bronze','applebees_test_0eef22876f8b_bronze']:
 name='workspace.'+schema+'.checks_raw'
 try:
  version=int(s.run(f'DESCRIBE HISTORY {name} LIMIT 1')[0]['version'])
  counts=s.run(f'SELECT count(*) tickets, count(DISTINCT struct(Id,LocationId,BusinessDate)) distinct_tickets, min(BusinessDate) first_date,max(BusinessDate) last_date FROM {name} VERSION AS OF {version}')
  results[name]={'version':version,'counts':counts};print(name,counts,flush=True)
 except Exception as e:results[name]={'error':str(e)}
(HERE/'real_sources.json').write_text(json.dumps(results,indent=2))
