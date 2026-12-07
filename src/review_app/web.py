"""Loopback UI adapter. Private SQLite data never enters the hosted synthetic demo."""
import json,sqlite3,uuid,math
from pathlib import Path

def finite(value):
 try:
  n=float(value)
  return n if math.isfinite(n) else None
 except (TypeError,ValueError):return None

def dataset(path,allow_reviews=False,currency=None):
 path=Path(path).resolve()
 if not path.is_file():raise ValueError('Review database does not exist')
 db=sqlite3.connect(path.as_uri()+'?mode=ro',uri=True);db.row_factory=sqlite3.Row
 try:
  db.execute('BEGIN')
  heads=db.execute('SELECT h.*,c.body FROM incremental_heads h JOIN cases c ON h.case_id=c.case_id LIMIT 50001').fetchall()
  if len(heads)>50000:raise ValueError('This local preview supports up to 50,000 current tickets. Use a server-side aggregate and paginated queue for larger populations.')
  receipts={r['case_id']:json.loads(r['body']) for r in db.execute('SELECT case_id,body FROM case_receipts')}
  reviews=[]
  for r in db.execute('SELECT body FROM events ORDER BY rowid'):
   e=json.loads(r['body']);reviews.append({'id':e['review_event_id'],'caseId':e['case_id'],'at':e['reviewed_at'],'decision':e['decision'],'reviewer':e['reviewer_id'],'note':e['justification'],'minutes':e['review_minutes'],'previous':e.get('previous_review_event_id')})
  tickets=[];archived=[]
  old=db.execute("SELECT c.body,c.case_id FROM cases c JOIN incremental_heads h ON json_extract(c.body,'$.ticket_key')=h.ticket_key WHERE c.case_id!=h.case_id LIMIT 50001").fetchall()
  if len(old)>50000:raise ValueError('Local archived history is too large; use a paginated history adapter.')
  current_ids={h['case_id'] for h in heads}
  for h in [*heads,*[{'body':x['body'],'case_id':x['case_id'],'classification':'NOT_FLAGGED','is_candidate':False,'revision':None} for x in old]]:
   c=json.loads(h['body']);m=c.get('model_evidence',{});receipt=receipts.get(h['case_id']);gross=finite(m.get('gross'));ratio=finite(m.get('expected_ratio'));expected=gross*ratio if gross is not None and ratio is not None else None
   kind={'POLICY_ONLY':'Rules','STATISTICAL_ONLY':'Model','OVERLAP':'Both','NOT_FLAGGED':'None'}[h['classification']]
   if h['case_id'] not in current_ids:
    reasons=set(c.get('reasons',[]));kind='Both' if len(reasons)==2 else 'Rules' if 'POLICY_COMBINATION_CANDIDATE' in reasons else 'Model' if 'HIGH_CONDITIONAL_DISCOUNT' in reasons else 'None'
   reason={'Rules':'Discount combination matches a policy-review rule.','Model':'The discount is above the model’s contextual estimate.','Both':'A policy-review rule and an unusual discount coincide.','None':'No review signal in the current evidence.'}[kind]
   target=tickets if h['case_id'] in current_ids else archived
   target.append({'current':h['case_id'] in current_ids,'id':str(receipt['Id']) if receipt else c['ticket_key'][:10],'key':c['ticket_key'],'caseId':c['case_id'],'date':c['BusinessDate'],'location':str(c['LocationId']),'flagged':bool(h['is_candidate']),'signal':kind,'observed':finite(m.get('discount_amount')),'expected':expected,'policyConfirmed':bool(c.get('policy_confirmed')),'receipt':receipt is not None,'model':'Baseline · frozen regressors','reason':reason,'gross':gross,'snapshot':c['evidence_snapshot'],'policyVersion':c['policy_version'],'revision':h['revision']})
  return {'mode':'local','label':'Local incremental publication','currency':currency,'tickets':tickets,'archived':archived,'reviews':reviews,'writable':allow_reviews,'coverage':'Current tickets from the selected local replay database only. Not a live Databricks feed or the full restaurant population. History preserves superseded evidence; only current evidence can receive a new decision.'}
 finally:db.close()

def record_review(path,body):
 from review_app.service import ReviewService
 service=ReviewService(path);case=service.case(body['caseId'])['evidence']
 event={'review_event_id':body['id'],'case_id':body['caseId'],'reviewed_at':body['at'],'reviewer_id':body['reviewer'],'decision':body['decision'],'reason_code':'UI_REVIEW','justification':body['note'],'policy_version':case['policy_version'],'evidence_snapshot':case['evidence_snapshot'],'review_minutes':body['minutes']}
 uuid.UUID(event['review_event_id'])
 if len(event['justification'])>2000 or len(event['reviewer_id'])>100:raise ValueError('Review text too long')
 if body.get('previous'):event['previous_review_event_id']=body['previous']
 service.record(event)
 return body
