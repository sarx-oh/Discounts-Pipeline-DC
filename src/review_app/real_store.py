"""Pinned real-publication aggregates and a bounded, server-paginated review queue.
Workflow uses per-ticket Delta compare-and-swap rows with append-only event arrays.
"""
import json,sqlite3,tempfile,threading
from pathlib import Path
from datetime import date
from review_app.databricks_store import Store,Unavailable,project
from review_app.web import dataset
from review_app.workflow import record_action
from review_app.insights import build_insights


def filters(params,days):
 params=dict(params or {});where=[];values={}
 for key,col in [('start','business_date'),('end','business_date'),('day','business_date')]:
  if params.get(key):
   value=date.fromisoformat(params[key]).isoformat();values[key]=value
   where.append(f'{col} '+('>=' if key=='start' else '<=' if key=='end' else '=')+f' :{key}')
 if params.get('period')=='last3' and days:
  where.append('business_date >= :last3');values['last3']=days[max(0,len(days)-3)]
 if params.get('location','all')!='all':where.append('location=:location');values['location']=str(params['location'])
 if params.get('week'):
  values['week']=date.fromisoformat(params['week']).isoformat()
  where.append("cast(date_trunc('week',cast(business_date as date)) as date)=cast(:week as date)")
 if params.get('classification'):
  if params['classification'] not in ('POLICY_ONLY','STATISTICAL_ONLY','OVERLAP'):raise ValueError('Invalid signal group')
  values['classification']=params['classification'];where.append('classification=:classification')
 return (' AND '.join(where) or 'true'),values


def row_ticket(row):
 result=json.loads(row['candidate_json']);c=result['case'];m=c.get('model_evidence',{});kind={'POLICY_ONLY':'Rules','STATISTICAL_ONLY':'Model','OVERLAP':'Both','NOT_FLAGGED':'None'}[result['classification']]
 return {'current':True,'id':row['ticket_id'],'key':c['ticket_key'],'caseId':c['case_id'],'date':c['BusinessDate'],'location':str(c['LocationId']),'flagged':result['is_candidate'],'signal':kind,'observed':m.get('discount_amount',result.get('features',{}).get('discount_amount')),'expected':m['gross']*m['expected_ratio'] if m else None,'gross':m.get('gross',result.get('features',{}).get('gross')),'receipt':True,'policyConfirmed':bool(c.get('policy_confirmed')),'model':row['model_version'],'reason':{'Rules':'Discount combination matches a policy-review rule.','Model':'The discount is above its contextual estimate.','Both':'A policy-review rule and an unusual discount coincide.','None':'No review signal in current evidence.'}[kind],'snapshot':c['evidence_snapshot'],'policyVersion':c['policy_version'],'revision':None}


class RealStore(Store):
 def publication(self):
  with self.lock:
   update=self.completed()
   if self.cache and self.cache['update']==update:return self.cache
   versions={t:int(self.sql.run(f'DESCRIBE HISTORY {self.source}.{t} LIMIT 1')[0]['version']) for t in ['ticket_score_events','ticket_events']}
   table=f"{self.source}.gold_review_tickets"
   # Managed materialized views have no DESCRIBE HISTORY/time travel. The
   # completed-update guard before and after each response prevents mixed refreshes.
   days=[r['business_date'] for r in self.sql.run(f'SELECT DISTINCT business_date FROM {table} ORDER BY business_date')]
   locations=[r['location'] for r in self.sql.run(f'SELECT DISTINCT location FROM {table} ORDER BY location')]
   if self.completed()!=update:raise Unavailable('Publication changed while loading')
   self.cache={'update':update,'versions':versions,'table':table,'days':days,'locations':locations};return self.cache
 def state(self,key):
  rows=self.sql.run(f'SELECT version,events FROM {self.table} WHERE ticket_key=:key',key=key)
  if len(rows)>1:raise Unavailable('Ambiguous workflow state; administrator must repair it')
  return (int(rows[0]['version']),json.loads(rows[0]['events'])) if rows else (0,[])
 def joined(self,pub,version):
  return f"""WITH q AS (SELECT t.*,w.ticket_key AS workflow_key,
 CASE WHEN w.status='CLOSED' AND w.case_id=t.case_id THEN 'CLOSED'
 WHEN w.status IN ('FOLLOW_UP','AWAITING_INFO','ESCALATED') THEN 'FOLLOW_UP' ELSE 'PENDING' END AS review_status,
 CASE WHEN w.status IN ('FOLLOW_UP','AWAITING_INFO','ESCALATED') THEN w.due END AS due
 FROM {pub['table']} t LEFT JOIN {self.table} VERSION AS OF {int(version)} w ON t.ticket_key=w.ticket_key AND w.version>0)"""
 def data(self,params=None):
  params=dict(params or {});pub=self.publication();version=int(self.sql.run(f'DESCRIBE HISTORY {self.table} LIMIT 1')[0]['version']);base,values=filters({k:v for k,v in params.items() if k not in ('day','week','classification')},pub['days'])
  aggregate="count(*) total,sum(cast(flagged as BIGINT)) flagged,count(excess) scorable,coalesce(sum(round(excess,2)),0) excess"
  def normalized(r):
   out={k:(int(r[k] or 0) if k in ('total','flagged','scorable') else float(r[k] or 0) if k=='excess' else r[k]) for k in r};out['rate']=out['flagged']/out['total'] if out['total'] else 0.;return out
  cache_key=(pub['update'],base,json.dumps(values,sort_keys=True))
  if not hasattr(self,'summary_cache'):self.summary_cache={}
  if cache_key in self.summary_cache:summary=dict(self.summary_cache[cache_key])
  else:
   summary=normalized(self.sql.run(f"SELECT {aggregate} FROM {pub['table']} WHERE {base}",**values)[0])
   for column,label,ordering in [('business_date','daily','key'),('location','locations','excess DESC,key')]:
    summary[label]=[normalized(r) for r in self.sql.run(f"SELECT {column} AS key,{aggregate} FROM {pub['table']} WHERE {base} GROUP BY {column} ORDER BY {ordering}",**values)]
   if len(self.summary_cache)>=64:self.summary_cache.clear()
   self.summary_cache[cache_key]=dict(summary)
  where,query_values=filters(params,pub['days']);where+=' AND (flagged OR workflow_key IS NOT NULL)';status=params.get('status','open')
  if status not in ('all','open','PENDING','FOLLOW_UP','CLOSED'):raise ValueError('Invalid review status')
  if status=='open':where+=" AND review_status!='CLOSED'"
  elif status!='all':where+=' AND review_status=:status';query_values['status']=status
  search=params.get('search','').strip()
  if len(search)>100:raise ValueError('Search is too long')
  if search:where+=" AND contains(lower(concat(ticket_id,' ',location)),lower(:search))";query_values['search']=search
  cte=self.joined(pub,version)
  count=int(self.sql.run(cte+f' SELECT count(*) n FROM q WHERE {where}',**query_values)[0]['n'])
  page=max(0,int(params.get('page',0)));page=min(page,max(0,(count-1)//25))
  rows=self.sql.run(cte+f''' SELECT * FROM q WHERE {where} ORDER BY coalesce(due,'9999'),
 CASE WHEN classification IN ('POLICY_ONLY','OVERLAP') THEN 0 ELSE 1 END,coalesce(excess,0) DESC,ticket_key LIMIT 25 OFFSET {page*25}''',**query_values)
  open_values=values
  summary['pending']=int(self.sql.run(cte+f" SELECT count(*) n FROM q WHERE {base} AND (flagged OR workflow_key IS NOT NULL) AND review_status!='CLOSED'",**open_values)[0]['n'])
  insight_key=(cache_key,version)
  if not hasattr(self,'insight_cache'):self.insight_cache={}
  if insight_key not in self.insight_cache:
   grouped=self.sql.run(cte+f""" SELECT location,cast(cast(date_trunc('week',cast(business_date as date)) as date) as string) week,
 classification,count(*) total,sum(cast(flagged as BIGINT)) flagged,
 sum(CASE WHEN NOT flagged AND workflow_key IS NOT NULL AND review_status!='CLOSED' THEN 1 ELSE 0 END) tracked_unflagged,
 coalesce(sum(round(excess,2)),0) excess,count(excess) estimated,
 sum(CASE WHEN flagged AND review_status='CLOSED' THEN 1 ELSE 0 END) closed,
 sum(CASE WHEN flagged AND review_status='FOLLOW_UP' THEN 1 ELSE 0 END) follow_up,
 count(DISTINCT CASE WHEN flagged THEN business_date END) active_days,
 min(business_date) first_date,max(business_date) last_date
 FROM q WHERE {base} GROUP BY location,date_trunc('week',cast(business_date as date)),classification""",**values)
   if len(self.insight_cache)>=16:self.insight_cache.clear()
   self.insight_cache[insight_key]=build_insights(grouped)
  investigations=self.insight_cache[insight_key]
  keys=[row['ticket_key'] for row in rows]
  histories=self.sql.run(f"SELECT events FROM {self.table} VERSION AS OF {version} WHERE array_contains(from_json(:keys,'array<string>'),ticket_key)",keys=json.dumps(keys)) if keys else []
  events=[json.loads(row['events'])[-1] for row in histories if json.loads(row['events'])]
  if self.completed()!=pub['update']:raise Unavailable('Publication changed; reload')
  return {'mode':'databricks','serverPaged':True,'label':'Real tickets','currency':None,'coverage':'Real tickets from the parallel pipeline. Statistical candidates require review; excess discounts are not confirmed losses.','publication':pub['update'],'tableVersions':pub['versions'],'workflowVersion':version,'summary':summary,'investigations':investigations,'options':{'days':pub['days'],'locations':pub['locations']},'page':{'index':page,'size':25,'total':count},'tickets':[row_ticket(r) for r in rows],'archived':[],'reviews':[],'workflow':events,'workflowAvailable':True,'writable':True}
 def case_rows(self,pub,case_id):
  cache_key=(pub['update'],case_id)
  if not hasattr(self,'evidence_cache'):self.evidence_cache={}
  if cache_key in self.evidence_cache:return self.evidence_cache[cache_key]
  current=self.sql.run(f"SELECT event_id FROM {pub['table']} WHERE case_id=:case_id LIMIT 2",case_id=case_id)
  if len(current)>1:raise Unavailable('Ambiguous current evidence')
  predicate='s.event_id=:event_id' if current else "get_json_object(s.candidate_json,'$.case.case_id')=:case_id"
  parameters={'event_id':current[0]['event_id']} if current else {'case_id':case_id}
  rows=self.sql.run(f"""SELECT s.candidate_json,s.revision,e.ticket_json FROM {self.source}.ticket_score_events VERSION AS OF {pub['versions']['ticket_score_events']} s
 JOIN {self.source}.ticket_events VERSION AS OF {pub['versions']['ticket_events']} e ON s.event_id=e.event_id
 WHERE {predicate} LIMIT 2""",**parameters)
  if len(self.evidence_cache)>=128:self.evidence_cache.clear()
  self.evidence_cache[cache_key]=rows
  return rows
 def receipt(self,case_id):
  rows=self.case_rows(self.publication(),case_id)
  if len(rows)>1:raise Unavailable('Ambiguous ticket evidence')
  return json.loads(rows[0]['ticket_json']) if rows else None
 def detail(self,case_id):
  pub=self.publication();rows=self.case_rows(pub,case_id)
  if len(rows)!=1:return {'receipt':None,'workflow':[]}
  key=json.loads(rows[0]['candidate_json'])['case']['ticket_key'];_,events=self.state(key)
  if self.completed()!=pub['update']:raise Unavailable('Publication changed while opening evidence')
  return {'receipt':json.loads(rows[0]['ticket_json']),'workflow':events}
 def write_action(self,statement,**params):
  try:return self.sql.run(statement,**params)
  except Unavailable as error:
   if 'CONCURRENT' in str(error).upper():raise ValueError('Another reviewer saved an action. Reload before saving.') from error
   raise
 def save(self,body,actor):
  if not isinstance(body,dict):raise ValueError('Invalid action')
  pub=self.publication();version,events=self.state(body.get('key',''))
  current=self.sql.run(f"SELECT case_id FROM {pub['table']} WHERE ticket_key=:key",key=body.get('key',''))
  if len(current)!=1 or current[0]['case_id']!=body.get('caseId'):raise ValueError('Superseded evidence: reload current ticket')
  rows=self.case_rows(pub,body['caseId'])
  if len(rows)!=1:raise Unavailable('Ticket evidence is missing or ambiguous')
  with tempfile.TemporaryDirectory() as tmp:
   path=Path(tmp)/'validate.sqlite';project(rows,path);db=sqlite3.connect(path)
   try:
    with db:db.executemany('INSERT INTO workflow_events VALUES(?,?,?)',[(e['id'],e['key'],json.dumps(e)) for e in events])
   finally:db.close()
   event=record_action(path,body,actor=actor)
  if any(e['id']==event['id'] for e in events):return event
  event['publication']=pub['update'];new=json.dumps([*events,event],allow_nan=False)
  if len(new.encode())>2_000_000:raise Unavailable('This ticket has reached its audit capacity; archive its history before further actions')
  if self.completed()!=pub['update']:raise ValueError('Pipeline changed. Reload before saving')
  if version==0:
   self.write_action(f"MERGE INTO {self.table} t USING (SELECT :key ticket_key) s ON t.ticket_key=s.ticket_key WHEN NOT MATCHED THEN INSERT(ticket_key,version,events) VALUES(s.ticket_key,0,'[]')",key=body['key'])
  self.write_action(f"UPDATE {self.table} SET version=version+1,events=:events,case_id=:case,status=:status,due=nullif(:due,'') WHERE ticket_key=:key AND version=cast(:version AS BIGINT)",events=new,version=version,key=body['key'],case=event['caseId'],status=event['status'],due=event.get('due') or '')
  _,saved=self.state(body['key']);found=next((e for e in saved if e['id']==event['id']),None)
  if found is None:raise ValueError('Another reviewer saved an action. Reload before saving')
  if found['requestHash']!=event['requestHash']:raise ValueError('Action ID already used with different content')
  return found
