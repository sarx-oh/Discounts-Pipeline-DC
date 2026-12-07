"""Read-only metadata census of Applebees schemas and preservation snapshot."""
import sys,json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src'));OUT=Path(__file__).resolve().parent
from databricks.sdk import WorkspaceClient
w=WorkspaceClient(profile='applebees')
result={'scope':'Schemas named applebees* in workspace catalog; metadata only','schemas':[]}
for schema in w.schemas.list('workspace'):
 if not schema.name.startswith('applebees'):continue
 tables=[]
 for t in w.tables.list('workspace',schema.name):
  tables.append({'name':t.full_name,'type':str(t.table_type),'columns':[{'name':c.name,'type':c.type_text,'nullable':c.nullable,'comment':c.comment} for c in (t.columns or [])]})
 result['schemas'].append({'name':schema.full_name,'tables':tables});print(schema.name,len(tables),flush=True)
job=w.jobs.get(372187525837578).as_dict();(OUT/'original_reference_job_before.json').write_text(json.dumps(job,indent=2))
result['original_job_settings_sha256']=hashlib.sha256(json.dumps(job['settings'],sort_keys=True).encode()).hexdigest()
result['app']=w.apps.get('applebees-review-hub').as_dict();(OUT/'remote_inventory.json').write_text(json.dumps(result,indent=2)+'\n')
print('COMPLETE',len(result['schemas']),'schemas')
