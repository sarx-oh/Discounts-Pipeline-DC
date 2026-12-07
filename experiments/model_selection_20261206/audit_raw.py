import os
"""Full local raw JSON census: no sampling, no personal example values in report."""
import json,hashlib,time,math
from pathlib import Path
from collections import Counter,defaultdict
ROOT=Path(os.environ.get("APPLEBEES_PROJECT_ROOT",str(Path(__file__).resolve().parents[4])));OUT=Path(__file__).resolve().parent

def main():
 fields={};containers=Counter();files=[];started=time.monotonic()
 def walk(v,path):
  if isinstance(v,dict):
   containers[path]+=1
   for k,x in v.items():walk(x,path+'.'+k)
   return
  if path not in fields:fields[path]={'present':0,'null':0,'types':Counter(),'zero':0,'negative':0,'numeric_min':None,'numeric_max':None,'distinct':set(),'distinct_capped':False,'array_elements':0,'empty_arrays':0}
  s=fields[path];s['present']+=1;s['types'][type(v).__name__]+=1
  if v is None:s['null']+=1;return
  if isinstance(v,list):
   s['array_elements']+=len(v);s['empty_arrays']+=not bool(v)
   for x in v:walk(x,path+'[]')
   return
  if not s['distinct_capped']:
   s['distinct'].add((type(v).__name__,str(v)))
   if len(s['distinct'])>1000:s['distinct_capped']=True
  if isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v):
   s['zero']+=v==0;s['negative']+=v<0;s['numeric_min']=v if s['numeric_min'] is None else min(s['numeric_min'],v);s['numeric_max']=v if s['numeric_max'] is None else max(s['numeric_max'],v)
 paths=sorted((ROOT/'DB').rglob('*.json'))
 for i,p in enumerate(paths):
  raw=p.read_bytes();rows=json.loads(raw);source='checks' if '/facts/checks/' in str(p) else p.parent.name
  if not isinstance(rows,list):raise ValueError('Unexpected non-list source '+str(p))
  for row in rows:walk(row,source)
  files.append({'path':str(p.relative_to(ROOT)),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'records':len(rows),'source':source})
  if i%5==0 or i==len(paths)-1:
   progress={'files_done':i+1,'files_total':len(paths),'root_records':sum(x['records'] for x in files),'seconds':round(time.monotonic()-started)}
   (OUT/'audit_progress.json').write_text(json.dumps(progress));print(json.dumps(progress),flush=True)
 result=[]
 for path,s in sorted(fields.items()):
  parent=path.rsplit('.',1)[0];denom=fields[path[:-2]]['array_elements'] if path.endswith('[]') else containers.get(parent)
  result.append({'field':path,**{k:v for k,v in s.items() if k!='distinct'},'distinct_up_to_1001':len(s['distinct']),'parent_objects':denom,'missing':denom-s['present'] if denom is not None else None})
 report={'status':'PASS','scope':'All local DB JSON records and nested fields; remote comparison separate','files':files,'containers':dict(containers),'fields':result,'runtime_seconds':time.monotonic()-started}
 (OUT/'raw_audit.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n');print('COMPLETE',len(result),'fields',flush=True)
if __name__=='__main__':main()
