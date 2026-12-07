"""Read the authoritative layer sources in explicit assembly order; no Spark or remote calls.

Python fragments share the generated pipeline namespace. They are not independent
entry points. SQL text exists only in its layer file; the manifest stores names,
kinds and order, never another copy of the query.
"""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def manifest(root=ROOT):return json.loads((root/'src/transformations/manifest.json').read_text())
def source_path(root,name):
 p=(root/name).resolve()
 if not p.is_relative_to(root.resolve()) or not p.is_file():raise ValueError('Invalid pipeline source: '+name)
 return p

def pipeline_source(root=ROOT):
 m=manifest(root);parts=m['assembly_parts']
 if len(parts)!=len(set(parts)):raise ValueError('Duplicate assembly part')
 return ''.join(source_path(root,n).read_text() for n in parts)

def query_document(root=ROOT):
 m=manifest(root);queries={}
 for item in m['queries']:
  name=item['name']
  if name in queries:raise ValueError('Duplicate query name: '+name)
  queries[name]={'kind':item['kind'],'query':source_path(root,item['path']).read_text().strip()}
 return {**m['query_metadata'],'queries':queries}
