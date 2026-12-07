"""Offline integrity and source checks for the Phase 4 release (no remote operations)."""
import ast,hashlib,json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def verify(root=ROOT):
 manifest=json.loads((root/'SHA256.json').read_text());errors=[]
 required=['README.md','resources/jobs/incremental_job.json','resources/pipelines/lakeflow_pipeline.json','resources/pipelines/build_options.json','src/transformations/manifest.json','docs/SETUP.md','docs/MODELS.md','src/transformations/silver/02_silver_preparacion.ipynb','src/transformations/gold/03_gold_metricas.ipynb','src/declarative/pipeline.py','src/review_app/real_store.py','ui/review-hub/dist/app.mjs','models/selected/model.json','models/baseline/model.json','experiments/model_selection_20261206/selected_model.json']
 for name in required:
  if name not in manifest:errors.append('Missing required member: '+name)
 secret=re.compile(rb'dapi[a-f0-9]{32}\b|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{30,}')
 for name,digest in manifest.items():
  p=root/name
  if not p.is_file() or p.is_symlink():errors.append('Missing/linked: '+name);continue
  b=p.read_bytes()
  if hashlib.sha256(b).hexdigest()!=digest:errors.append('Hash mismatch: '+name)
  if secret.search(b):errors.append('Credential-pattern match: '+name)
  if any(x in p.relative_to(root).parts for x in ['runtime','.git','.venv','__pycache__']) or p.name.startswith('private_') or p.suffix in ['.pkl','.sqlite','.pyc']:errors.append('Excluded artifact: '+name)
  if p.suffix=='.py':ast.parse(b,filename=name)
  if p.suffix in ('.json','.ipynb'):
   obj=json.loads(b)
   if p.suffix=='.ipynb' and any(c.get('outputs') for c in obj['cells']):errors.append('Notebook outputs: '+name)
 for name in ['selected','baseline']:
  m=json.loads((root/f'models/{name}/model.json').read_text());unsigned={k:v for k,v in m.items() if k!='model_version'}
  if hashlib.sha256(json.dumps(unsigned,sort_keys=True,allow_nan=False).encode()).hexdigest()!=m['model_version']:errors.append('Model fingerprint: '+name)
 print(json.dumps({'status':'FAIL' if errors else 'PASS','manifest_files':len(manifest),'findings':errors},indent=2));return bool(errors)
if __name__=='__main__':sys.exit(verify())
