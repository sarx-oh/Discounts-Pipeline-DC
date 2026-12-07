"""Single-ticket candidate generation using versioned models and reference policy rules."""
import hashlib,json
from scoring.features import extract
from scoring.expanded_features import derive
from scoring.portable import score
from detection.core import policy_cases,stable_id

def score_ticket(ticket_json,channel_name,artifact,policy):
 ticket=json.loads(ticket_json)
 feature_version=artifact.get("feature_version","baseline")
 if feature_version not in ("baseline","expanded-retrospective-v1"):raise ValueError("Unsupported feature version")
 features=derive(ticket,channel_name) if feature_version=="expanded-retrospective-v1" else extract(ticket,channel_name)
 fingerprint=json.dumps({'ticket':ticket,'channel':channel_name,'model':artifact['model_version'],'policy':policy},sort_keys=True,separators=(',',':'),allow_nan=False)
 snapshot=hashlib.sha256(fingerprint.encode()).hexdigest();events=[]
 for position,d in enumerate(ticket.get('Discounts') or []):events.append({**d,'discount_scope':'ticket','item_pos':None,'discount_pos':position})
 for item_pos,item in enumerate(ticket.get('ItemsSold') or []):
  for position,d in enumerate(item.get('Discounts') or []):events.append({**d,'discount_scope':'item','item_pos':item_pos,'discount_pos':position})
 for event in events:event.update({'ticket_key':features['ticket_key'],'LocationId':ticket['LocationId'],'BusinessDate':ticket['BusinessDate']})
 rule=policy_cases(events,policy,snapshot);statistical=None
 status='INELIGIBLE'
 if features['eligible']:
  if features['discount_ratio']<=1:
   statistical=score(artifact,features);status='SCORED'
  else:status='UNSUPPORTED_RATIO_ABOVE_ONE'
 flagged=bool(statistical and statistical['statistical_candidate']);policy_flag=bool(rule)
 kind='OVERLAP' if flagged and policy_flag else 'POLICY_ONLY' if policy_flag else 'STATISTICAL_ONLY' if flagged else 'NOT_FLAGGED'
 reasons=(['POLICY_COMBINATION_CANDIDATE'] if policy_flag else [])+(['HIGH_CONDITIONAL_DISCOUNT'] if flagged else [])
 case={'case_id':stable_id('ticket',features['ticket_key'],snapshot),'ticket_key':features['ticket_key'],'evidence_snapshot':snapshot,
       'BusinessDate':ticket['BusinessDate'],'LocationId':str(ticket['LocationId']),'policy_version':policy['version'],
       'policy_confirmed':bool(policy['policy_mapping_confirmed'] and policy['policy_scope_confirmed']),
       'detector_version':artifact['model_version'],'reasons':reasons,'status':'UNREVIEWED'}
 if rule:case.update({k:rule[0][k] for k in ['policy_scope_relation','policy_evidence']})
 if statistical:case['model_evidence']={**statistical,'gross':features['gross'],'discount_amount':features['discount_amount'],'discount_ratio':features['discount_ratio'],'excess_amount':features['gross']*statistical['residual']}
 return {'classification':kind,'scoring_status':status,'is_candidate':policy_flag or flagged,'case':case,'features':features}
