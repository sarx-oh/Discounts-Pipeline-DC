"""Build a self-contained pipeline file for runtimes that do not define __file__."""
import ast,json,argparse,importlib.util,hashlib,base64,zlib,lzma
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pipeline_sources import pipeline_source,query_document
ROOT=Path(__file__).resolve().parents[1]
MARKER="QUERIES=json.loads((Path(__file__).parent/'queries.json').read_text())['queries']"
def bundle(model_path=None,inline_parameters=False,refresh_policy='auto',quality_refresh_policy='auto',materialize_ticket_features=False):
 if refresh_policy not in ('auto','incremental','incremental_strict','full') or quality_refresh_policy not in ('auto','incremental','incremental_strict','full'):raise ValueError('Invalid refresh policy')
 source=pipeline_source(ROOT)
 if source.count(MARKER)!=1:raise ValueError('Expected exactly one query loader')
 queries=query_document(ROOT)['queries']
 if inline_parameters:
  spec=importlib.util.spec_from_file_location('parameter_inliner',ROOT/'tools/preview_parameter_inlining.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);queries=module.inline_parameters(queries)
 if materialize_ticket_features:
  queries['eda_tickets']['kind']='materialized_view'
  source=source.replace("CORE_REFRESH_TABLES={","CORE_REFRESH_TABLES={'eda_tickets',")
 result=source.replace(MARKER,'QUERIES = '+repr(queries))
 result=result.replace("\nREFRESH_POLICY = 'auto'\n",'\nREFRESH_POLICY = '+repr(refresh_policy)+'\n')
 result=result.replace("QUALITY_REFRESH_POLICY = 'auto'",'QUALITY_REFRESH_POLICY = '+repr(quality_refresh_policy))
 if model_path is not None:
  artifact=json.loads(Path(model_path).read_text())
  unsigned={k:v for k,v in artifact.items() if k!='model_version'}
  expected=hashlib.sha256(json.dumps(unsigned,sort_keys=True,allow_nan=False).encode()).hexdigest()
  if artifact.get('model_version')!=expected:raise ValueError('Model artifact fingerprint mismatch before deployment')
  policy=json.loads((ROOT/'configs/detection_prototype.json').read_text())
  packed=lzma.compress(json.dumps(artifact,allow_nan=False,separators=(',',':')).encode(),preset=9)
  result=result.replace('import json,re','import json,re,lzma',1)
  result=result.replace('FROZEN_MODEL = None','FROZEN_MODEL_PACKED = '+repr(packed)+'\nFROZEN_MODEL = json.loads(lzma.decompress(FROZEN_MODEL_PACKED))').replace('FROZEN_POLICY = None','FROZEN_POLICY = '+repr(policy))
  helpers='import hashlib, math, json, struct\nfrom datetime import date, datetime\nfrom decimal import Decimal, ROUND_HALF_UP, InvalidOperation\nfrom collections import defaultdict, Counter\n'
  for relative,names in [('src/incremental/events.py',{'canonical','identity'}),('src/detection/core.py',{'stable_id','line_overlap','policy_cases'}),('src/scoring/features.py',None),('src/scoring/expanded_features.py',None),('src/scoring/tree_portable.py',None),('src/scoring/portable.py',None),('src/scoring/ticket.py',None)]:
   text=(ROOT/relative).read_text()
   for node in ast.parse(text).body:
    if isinstance(node,ast.FunctionDef) and (names is None or node.name in names):helpers+=ast.get_source_segment(text,node)+'\n\n'
  result=result.replace('# SCORING_BUNDLE_HELPERS',helpers)
 if '__file__' in result:raise ValueError('Deployment bundle must not depend on __file__')
 tree=ast.parse(result)
 names=[node.name for node in tree.body if isinstance(node,(ast.FunctionDef,ast.ClassDef))]
 if len(names)!=len(set(names)):raise ValueError('Deployment helper name collision')
 return result
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--model',type=Path)
 parser.add_argument('--inline-parameters',action='store_true')
 parser.add_argument('--refresh-policy',choices=['auto','incremental','incremental_strict','full'],default='auto')
 parser.add_argument('--quality-refresh-policy',choices=['auto','incremental','incremental_strict','full'],default='auto')
 parser.add_argument('--materialize-ticket-features',action='store_true')
 args=parser.parse_args()
 folder='deploy_optimized' if args.inline_parameters or args.refresh_policy!='auto' or args.quality_refresh_policy!='auto' else 'deploy_events' if args.model else 'deploy'
 path=ROOT/'runtime'/folder/'pipeline.py';path.parent.mkdir(parents=True,exist_ok=True)
 path.write_text(bundle(args.model,inline_parameters=args.inline_parameters,refresh_policy=args.refresh_policy,quality_refresh_policy=args.quality_refresh_policy,materialize_ticket_features=args.materialize_ticket_features));print(path)
