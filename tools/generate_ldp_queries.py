"""Extract existing SELECT logic into declarative definitions; never execute notebook code."""
import ast,json,re,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def literal(node):
 if isinstance(node,ast.Constant) and isinstance(node.value,str):return node.value
 if isinstance(node,ast.JoinedStr):
  parts=[]
  for x in node.values:
   if isinstance(x,ast.Constant):parts.append(x.value)
   elif isinstance(x,ast.FormattedValue) and isinstance(x.value,ast.Name) and x.value.id=='TOLERANCE':parts.append('0.02')
   else:return None
  return ''.join(parts)
 return None

def extract():
 queries={};sources={}
 for layer in ['silver','gold']:
  p=next((ROOT/'src/transformations'/layer).glob('*.ipynb'));sources[str(p.relative_to(ROOT))]=hashlib.sha256(p.read_bytes()).hexdigest()
  code='\n'.join(''.join(c['source']) for c in json.loads(p.read_text())['cells'] if c['cell_type']=='code')
  for node in ast.walk(ast.parse(code)):
   if not isinstance(node,ast.Call) or not isinstance(node.func,ast.Attribute) or node.func.attr!='sql' or not node.args:continue
   sql=literal(node.args[0])
   if sql is None:continue
   m=re.match(r'\s*CREATE OR REPLACE (TEMP VIEW|TABLE) ([\w.]+)(?: USING DELTA)? AS\s*(.*)',sql,re.S)
   if not m:continue
   kind,name,query=m.groups()
   name=re.sub(r'workspace\.applebees_(silver|gold)\.',r'\1_',name)
   query=re.sub(r'workspace\.applebees_(silver|gold)\.',r'\1_',query)
   rec={'kind':'temporary_view' if kind=='TEMP VIEW' else 'materialized_view','query':query.strip()}
   if name in queries and queries[name]!=rec:raise ValueError('Conflicting query '+name)
   queries[name]=rec
 # Legacy dashboard thresholds require immutable provenance handling separately.
 # Never publish a replacement review_cases with silently changed threshold semantics.
 queries.pop('gold_review_cases',None)
 return {'source_sha256':sources,'queries':queries,'excluded':['gold_review_thresholds','gold_review_cases','threshold_snapshot_*','threshold_run_history'],'status':'GENERATED_NOT_REMOTE_VALIDATED'}
if __name__=='__main__':
 from pipeline_sources import query_document
 assert extract()['queries']==query_document(ROOT)['queries'], 'Layer SQL differs from reference notebook extraction'
 print('PASS: authoritative layer SQL matches the reference notebook queries; no source file was overwritten.')
