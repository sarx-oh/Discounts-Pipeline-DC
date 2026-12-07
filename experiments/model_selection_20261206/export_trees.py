"""Export fitted bounded models with explicit preprocessing and tree structure."""
import math

def export_tree_model(model,family,task):
 pre,est=model[0],model[-1]
 nums=list(pre.transformers_[0][2]);cats=list(pre.transformers_[1][2])
 result={'kind':'hgb' if family=='hgb' else 'forest','task':task,'numeric':nums,'categorical':cats,'medians':pre.named_transformers_['num'].statistics_.tolist(),'categories':[[str(v) for v in a] for a in pre.named_transformers_['cat'].categories_],'trees':[]}
 if family=='hgb':
  result['baseline']=float(est._baseline_prediction.ravel()[0])
  # sklearn's internal preprocessing puts categorical features first, and
  # its native bitsets use their contiguous ordinal codes.
  for got,expected in zip(est._preprocessor.named_transformers_['encoder'].categories_,result['categories']):
   assert list(got)==list(range(len(expected))), 'Unexpected internal category remapping'
  for iteration in est._predictors:
   assert len(iteration)==1
   p=iteration[0];nodes=[]
   for n in p.nodes:
    threshold=float(n['num_threshold']);nodes.append([int(n['feature_idx']),threshold if math.isfinite(threshold) else 0.,int(n['left']),int(n['right']),float(n['value']),bool(n['is_leaf']),bool(n['missing_go_to_left']),int(n['bitset_idx']) if n['is_categorical'] else -1])
   result['trees'].append({'nodes':nodes,'bitsets':p.raw_left_cat_bitsets.tolist()})
 elif family in ('forest','extra_trees'):
  for e in est.estimators_:
   t=e.tree_;nodes=[]
   for i in range(t.node_count):
    values=t.value[i].ravel();value=float(values[1]/sum(values)) if task=='occurrence' else float(values[0])
    nodes.append([int(t.feature[i]),float(t.threshold[i]),int(t.children_left[i]),int(t.children_right[i]),value,int(t.children_left[i])<0,bool(t.missing_go_to_left[i]) if hasattr(t,'missing_go_to_left') else False,-1])
   result['trees'].append({'nodes':nodes,'bitsets':[]})
 else:raise ValueError('Unsupported tree family '+family)
 return result
