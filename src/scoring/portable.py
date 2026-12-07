"""Versioned logistic/fractional inference using the standard library only.
No training, sampling, global percentile recomputation, or pickle loading at scoring time.
"""
import math
from scoring.tree_portable import portable_tree_predict

def missing(value):
 if value is None:return True
 try:return math.isnan(float(value))
 except (TypeError,ValueError):return False

def predict(model,row):
 if model.get("kind") in ("forest","hgb"):return portable_tree_predict(model,row)
 numeric=[]
 for name,median in zip(model['numeric'],model['medians']):
  value=row.get(name);numeric.append(median if missing(value) else float(value))
 numeric += [float(missing(row.get(model['numeric'][i]))) for i in model['missing_indicators']]
 if any(not math.isfinite(v) for v in numeric):raise ValueError('Non-finite feature')
 total=model['intercept'];offset=0
 for value,mean,scale in zip(numeric,model['means'],model['scales']):
  total+=model['coefficients'][offset]*((value-mean)/scale);offset+=1
 for name,categories in zip(model['categorical'],model['categories']):
  value='UNKNOWN' if missing(row.get(name)) else str(row[name])
  if value in categories:total+=model['coefficients'][offset+categories.index(value)]
  offset+=len(categories)
 if offset!=len(model['coefficients']):raise ValueError('Model shape mismatch')
 if total>=0:return 1/(1+math.exp(-total))
 exponent=math.exp(total);return exponent/(1+exponent)

def score(artifact,row):
 observed=float(row['discount_ratio'])
 if not math.isfinite(observed) or not 0<=observed<=1:raise ValueError('Eligible ratio must be between zero and one')
 expected=predict(artifact['severity'],row);residual=observed-expected
 return {'model_version':artifact['model_version'],'expected_occurrence':predict(artifact['occurrence'],row),
         'expected_ratio':expected,'residual':residual,'cutoff':artifact['cutoff'],
         'statistical_candidate':bool(float(row['has_discount'])==1 and residual>artifact['cutoff'])}
