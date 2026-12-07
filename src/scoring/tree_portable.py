"""Pure-Python inference for explicitly exported sklearn trees. No pickle loading."""
import math, struct

def tree_vector(model,row):
 numeric=[]
 for name,median in zip(model['numeric'],model['medians']):
  value=row.get(name)
  try:value=float(value)
  except (TypeError,ValueError):value=float('nan')
  numeric.append(median if not math.isfinite(value) else value)
 categorical=[]
 for name,values in zip(model['categorical'],model['categories']):
  value=row.get(name);value='UNKNOWN' if value is None else str(value)
  categorical.append(values.index(value) if value in values else -1)
 if model['kind']=='hgb':return [float('nan') if v<0 else v for v in categorical]+numeric
 return [struct.unpack("f",struct.pack("f",v))[0] for v in numeric+categorical]

def portable_tree_predict(model,row):
 x=tree_vector(model,row);total=model.get('baseline',0.)
 for tree in model['trees']:
  node=0
  while True:
   n=tree['nodes'][node]
   # [feature,threshold,left,right,value,is_leaf,missing_left,bitset_index]
   if n[5]:total+=n[4];break
   value=x[n[0]]
   if not math.isfinite(value):left=n[6]
   elif n[7]>=0:
    bits=tree['bitsets'][n[7]];v=int(value);left=v>=0 and v//32<len(bits) and bool(bits[v//32] & (1 << (v%32)))
   else:left=value<=n[1]
   node=n[2] if left else n[3]
 if model['kind']=='forest':return total/len(model['trees'])
 if model['task']=='occurrence':
  return 1/(1+math.exp(-total)) if total>=0 else math.exp(total)/(1+math.exp(total))
 return max(0.,min(1.,total))
