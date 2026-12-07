"""Local compatibility entry point; deploy the generated self-contained bundle instead."""
import sys
from pathlib import Path
_root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(_root/'tools'))
from bundle_ldp import bundle
exec(compile(bundle(),'<assembled_pipeline>','exec'),globals())
