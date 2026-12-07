import unittest,uuid,copy,sqlite3
from concurrent.futures import ThreadPoolExecutor
from datetime import date,timedelta
import test_review_web
from review_app.workflow import record_action,read_events
from review_app.web import dataset
from incremental.replay import replay

class CaseWorkflowTests(unittest.TestCase):
 setUp=test_review_web.WebAdapterTests.setUp
 tearDown=test_review_web.WebAdapterTests.tearDown
 def action(self,action='START',previous=None,**changes):
  t=next(t for t in dataset(self.db)['tickets'] if t['flagged'])
  return dict(id=str(uuid.uuid4()),key=t['key'],caseId=t['caseId'],action=action,reviewer='Local tester',owner='Review team',note='Synthetic evidence and next step',due=(date.today()+timedelta(days=7)).isoformat(),reason='VERIFIED_RECEIPT',previous=previous,**changes)
 def test_full_followup_persists_and_reopens(self):
  last=None
  for action,status in [('START','PENDING'),('REQUEST_INFO','FOLLOW_UP'),('ESCALATE','FOLLOW_UP'),('RESUME','PENDING'),('CLOSE','CLOSED'),('REOPEN','PENDING')]:
   event=record_action(self.db,self.action(action,last));self.assertEqual(event['status'],status);last=event['id']
  self.assertEqual(len(read_events(self.db)),6)
  self.assertEqual(read_events(self.db)[-1]['owner'],'Review team')
 def test_stale_window_and_duplicate_request(self):
  b=self.action();saved=record_action(self.db,b)
  self.assertEqual(record_action(self.db,b),saved);self.assertEqual(len(read_events(self.db)),1)
  with self.assertRaisesRegex(ValueError,'another window'):record_action(self.db,self.action('ESCALATE'))
  with self.assertRaisesRegex(ValueError,'different content'):record_action(self.db,{**b,'note':'Changed content'})
 def test_required_fields_and_transitions(self):
  for changes in [{'owner':''},{'note':'x'},{'due':None},{'due':'2000-01-01'}]:
   b=self.action('REQUEST_INFO');b.update(changes)
   with self.assertRaises(ValueError):record_action(self.db,b)
  with self.assertRaises(ValueError):record_action(self.db,self.action('RESUME'))
  b=self.action('CLOSE');b['reason']='made-up'
  with self.assertRaises(ValueError):record_action(self.db,b)
 def test_changed_evidence_preserves_owner_and_reopens_closed(self):
  old=self.action('CLOSE');first=record_action(self.db,old)
  changed=copy.deepcopy(self.t);changed['TrafficCount']=8
  replay([changed],2,self.root,self.model,{'9001':'In-Store'},self.policy)
  self.assertEqual(len(read_events(self.db)),1)
  with self.assertRaisesRegex(ValueError,'Superseded'):record_action(self.db,{**old,'id':str(uuid.uuid4()),'action':'REOPEN','previous':first['id']})
  new=self.action('START',first['id']);next_event=record_action(self.db,new)
  self.assertEqual(next_event['key'],first['key']);self.assertNotEqual(next_event['caseId'],first['caseId']);self.assertEqual(next_event['status'],'PENDING')
 def test_replay_unchanged_does_not_duplicate_tracking(self):
  first=record_action(self.db,self.action())
  replay([self.t],2,self.root,self.model,{'9001':'In-Store'},self.policy)
  self.assertEqual([e['id'] for e in read_events(self.db)],[first['id']])
 def test_missing_receipt_prevents_justified_close(self):
  with sqlite3.connect(self.db) as db:db.execute('DELETE FROM case_receipts')
  with self.assertRaisesRegex(ValueError,'receipt'):record_action(self.db,self.action('CLOSE'))
 def test_two_writers_do_not_overwrite_each_other(self):
  def write(b):
   try:return record_action(self.db,b)['id']
   except ValueError:return None
  with ThreadPoolExecutor(2) as pool:results=list(pool.map(write,[self.action(),self.action()]))
  self.assertEqual(sum(r is not None for r in results),1);self.assertEqual(len(read_events(self.db)),1)
 def test_demo_is_separate_and_persistent(self):
  path=self.root/'demo.sqlite';b=self.action();b.update(key='demo-10400',caseId='demo-10400')
  saved=record_action(path,b,demo=True);self.assertEqual(read_events(path)[0],saved);self.assertEqual(read_events(self.db),[])
  bad={**b,'id':str(uuid.uuid4()),'key':'demo-11000','caseId':'demo-11000'}
  with self.assertRaises(ValueError):record_action(path,bad,demo=True)

 def test_session_identity_cannot_be_spoofed_and_routes_escalation(self):
  b=self.action('ESCALATE');b.update(reviewer='Spoof',owner='Spoof owner')
  saved=record_action(self.db,b,actor='Local reviewer',escalation_team='Review lead')
  self.assertEqual(saved['reviewer'],'Local reviewer');self.assertEqual(saved['owner'],'Review lead')
  self.assertEqual(record_action(self.db,b,actor='Local reviewer',escalation_team='Review lead'),saved)
  resumed=record_action(self.db,self.action('RESUME',saved['id']),actor='Local reviewer')
  self.assertEqual(resumed['owner'],'Local reviewer')
  with self.assertRaises(ValueError):record_action(self.db,self.action('ASSIGN',resumed['id']),actor='Local reviewer')

 def test_three_state_lifecycle_with_required_followup(self):
  b=self.action('FOLLOW_UP');b['reason']='INFORMATION_NEEDED'
  first=record_action(self.db,b,actor='Tester');self.assertEqual(first['status'],'FOLLOW_UP')
  b2=self.action('FOLLOW_UP',first['id']);b2['reason']='ADDITIONAL_REVIEW'
  second=record_action(self.db,b2,actor='Tester');self.assertEqual(second['status'],'FOLLOW_UP')
  closed=record_action(self.db,self.action('CLOSE',second['id']),actor='Tester');self.assertEqual(closed['status'],'CLOSED')
  reopened=record_action(self.db,self.action('REOPEN',closed['id']),actor='Tester');self.assertEqual(reopened['status'],'PENDING')
  self.assertIsNone(reopened['due']);self.assertEqual(len(read_events(self.db)),4)
  b=self.action('FOLLOW_UP',reopened['id']);b['reason']=None
  with self.assertRaisesRegex(ValueError,'follow-up reason'):record_action(self.db,b,actor='Tester')
 def test_legacy_event_is_preserved_verbatim_and_can_continue(self):
  b=self.action('ESCALATE');old={**b,'status':'ESCALATED','at':'2026-12-03T12:00:00Z','requestHash':'legacy'}
  from review_app.workflow import SCHEMA
  import json
  encoded=json.dumps(old)
  with sqlite3.connect(self.db) as db:
   db.executescript(SCHEMA);db.execute('INSERT INTO workflow_events VALUES(?,?,?)',(old['id'],old['key'],encoded))
  resumed=record_action(self.db,self.action('RESUME',old['id']),actor='Tester');self.assertEqual(resumed['status'],'PENDING')
  with sqlite3.connect(self.db) as db:self.assertEqual(db.execute('SELECT body FROM workflow_events WHERE id=?',(old['id'],)).fetchone()[0],encoded)
