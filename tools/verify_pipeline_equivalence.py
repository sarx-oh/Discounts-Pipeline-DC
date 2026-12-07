"""Offline reproduction of the exact source hash captured from the deployed pipeline."""
import hashlib,json
from pathlib import Path
from bundle_ldp import bundle
ROOT=Path(__file__).resolve().parents[1]
def verify():
 ref=json.loads((ROOT/'evidence/final/pipeline_equivalence.json').read_text())
 model=ROOT/'models/selected/model.json'
 if not model.exists():model=ROOT/'runtime/selected_model_20261206/model.json'
 text=bundle(model,**ref['build_options'])
 digest=hashlib.sha256(text.encode()).hexdigest()
 if digest!=ref['remote_source_sha256']:raise ValueError('Generated source differs from the recorded deployed source; revalidate intentionally before release.')
 print(json.dumps({'status':'PASS','generated_sha256':digest,'exact_match_to_recorded_remote_source':True,'remote_calls':0},indent=2))
if __name__=='__main__':verify()
