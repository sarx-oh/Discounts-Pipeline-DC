"""Field-wise numerical equivalence; never relaxes identities, classifications or reasons."""
def candidate_differences(actual_json,expected_json):
 import json,math
 if actual_json is None or expected_json is None:return ['missing actual or expected ticket']
 actual=json.loads(actual_json);expected=json.loads(expected_json);errors=[]
 def compare(a,b,path):
  if len(errors)>=5:return
  if isinstance(a,dict) and isinstance(b,dict):
   if set(a)!=set(b):errors.append(path+': different field names');return
   for key in sorted(a):compare(a[key],b[key],path+'.'+key)
  elif isinstance(a,list) and isinstance(b,list):
   if len(a)!=len(b):errors.append(path+': different list lengths');return
   for index,(left,right) in enumerate(zip(a,b)):compare(left,right,path+'['+str(index)+']')
  elif isinstance(a,(int,float)) and not isinstance(a,bool) and isinstance(b,(int,float)) and not isinstance(b,bool):
   if not math.isfinite(a) or not math.isfinite(b) or not math.isclose(a,b,rel_tol=0,abs_tol=1e-12):errors.append(path+': actual='+repr(a)+' expected='+repr(b))
  elif type(a)!=type(b) or a!=b:errors.append(path+': actual='+repr(a)+' expected='+repr(b))
 compare(actual,expected,'candidate')
 return errors
