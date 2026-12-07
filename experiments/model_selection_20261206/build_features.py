import os
"""Enrich exactly the previously comparable sample from original receipts."""
import sys,json,hashlib,time
from pathlib import Path
import pandas as pd
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[1];ROOT=Path(os.environ.get("APPLEBEES_PROJECT_ROOT",str(REPO.parents[1])));sys.path.insert(0,str(REPO/'src'))
from scoring.expanded_features import derive,NUMERIC,CATEGORICAL,VERSION
keys=set();old={}
for p in (ROOT/'output/discount_deep_20261027').glob('enriched_*_data.json'):
 if any(x in p.name for x in ['train_early','train_late','validation','test']):
  for r in json.load(p.open())['rows']:keys.add(r['ticket_key']);old[r['ticket_key']]=r
channels={str(x['Id']):x['Name'] for x in json.load((ROOT/'DB/dimensions/revenue_centers/revenueCenters.json').open())}
rows=[];bad=[];start=time.monotonic();seen=set()
for i,p in enumerate(sorted((ROOT/'DB/facts/checks').rglob('*.json'))):
 for t in json.load(p.open()):
  key=hashlib.sha256(f"{t['Id']}:{t['LocationId']}:{t['BusinessDate']}".encode()).hexdigest()
  if key not in keys:continue
  if key in seen:raise ValueError('Duplicate raw ticket in model sample')
  seen.add(key);r=derive(t,channels.get(str(t['RevenueCenterId'])))
  if not r['eligible']:bad.append(key);continue
  expected=float(old[key]['discount_ratio']);assert abs(r['discount_ratio']-expected)<=1.1e-6,(key,r['discount_ratio'],expected)
  rows.append(r)
 if i%10==0:print(json.dumps({'files':i+1,'sample':len(rows),'seconds':round(time.monotonic()-start)}),flush=True)
df=pd.DataFrame(rows);df.to_pickle(HERE/'private_features.pkl')
report={'rows':len(rows),'requested':len(keys),'missing_keys':len(keys-seen),'ineligible':len(bad),'feature_version':VERSION,'numeric':NUMERIC,'categorical':CATEGORICAL,'quality':{c:{'null':int(df[c].isna().sum()),'distinct':int(df[c].nunique())} for c in NUMERIC+CATEGORICAL},'runtime_seconds':time.monotonic()-start}
(HERE/'feature_build.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='quality'}),flush=True)
assert not keys-seen and not bad
