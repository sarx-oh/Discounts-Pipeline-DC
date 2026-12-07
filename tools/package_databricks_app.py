"""Stage only application source. Never upload the repository or private datasets."""
import shutil,json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def package():
 target=ROOT/'runtime/databricks_app_bundle';target.mkdir(parents=True,exist_ok=True)
 files=[(ROOT/'deploy/databricks_app'/n,Path(n)) for n in ['app.py','app.yaml','requirements.txt']]
 files += [(ROOT/'src/review_app'/n,Path('src/review_app')/n) for n in ['databricks_store.py','real_store.py','insights.py','web.py','workflow.py']]
 files += [(ROOT/'ui/review-hub/dist'/n,Path('static')/n) for n in ['index.html','app.mjs','domain.mjs','style.css']]
 allowed={str(dst) for _,dst in files}
 for p in target.rglob('*'):
  if p.is_file() and str(p.relative_to(target)) not in allowed:raise ValueError('Unexpected file in deployment stage: '+str(p))
 hashes={}
 for src,dst in files:
  out=target/dst;out.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,out);hashes[str(dst)]=hashlib.sha256(out.read_bytes()).hexdigest()
 (ROOT/'evidence/databricks_app_source_manifest.json').write_text(json.dumps(hashes,indent=2)+'\n')
 print(target)
if __name__=='__main__':package()
