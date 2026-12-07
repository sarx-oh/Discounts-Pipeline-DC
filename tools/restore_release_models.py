"""Restore packaged inference models to ignored runtime paths; local only."""
import shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for source,dest in [('selected','selected_model_20261206'),('baseline','frozen_baseline_20261202')]:
 p=ROOT/'runtime'/dest/'model.json';p.parent.mkdir(parents=True,exist_ok=True)
 origin=ROOT/'models'/source/'model.json'
 if p.exists() and p.read_bytes()!=origin.read_bytes():raise SystemExit('Refusing to replace a different model: '+str(p))
 shutil.copyfile(origin,p)
print('Packaged model artifacts restored locally; no remote resources changed.')
