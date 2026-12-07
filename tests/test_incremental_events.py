import unittest,tempfile,sys,json,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from incremental.events import TicketOutbox
from fixtures import initial,changed
class EventTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.out=TicketOutbox(self.root/'outbox.sqlite')
 def tearDown(self):self.tmp.cleanup()
 def test_one_new_ticket_emits_one_not_all(self):
  data=initial();self.assertEqual(self.out.accept(data,1)['changed'],40);self.out.publish(self.root/'events')
  new=copy.deepcopy(data[0]);new['Id']=10000
  self.assertEqual(self.out.accept([new],2)['changed'],1)
  self.assertEqual(self.out.publish(self.root/'events'),1);self.assertEqual(len(self.out.current()),41)
 def test_repetition_and_same_payload_do_not_emit(self):
  self.out.accept(initial(),1);self.out.publish(self.root/'events')
  self.assertEqual(self.out.accept(initial(),1)['duplicate'],40)
  self.assertEqual(self.out.accept(initial(),2)['unchanged'],40);self.assertEqual(self.out.publish(self.root/'events'),0)
 def test_correction_replaces_children_and_omission_keeps_other_ticket(self):
  self.out.accept(initial(),1);self.out.publish(self.root/'events');a,b=changed()
  result=self.out.accept(a+b,2)
  self.assertEqual(result['changed'],2);self.assertEqual(len(self.out.current()),41)
  byid={t['Id']:t for t in self.out.current()};self.assertIn(9002,byid)
  self.assertEqual(len(byid[9001]['ItemsSold']),1);self.assertEqual(byid[9001]['Discounts'],[]);self.assertEqual(byid[9001]['Voids'],[])
 def test_stale_and_conflicting_revisions(self):
  t=initial()[0];self.out.accept([t],2)
  older=copy.deepcopy(t);older['TrafficCount']=5
  self.assertEqual(self.out.accept([older],1)['stale'],1)
  with self.assertRaises(ValueError):self.out.accept([older],2)
  self.assertEqual(self.out.current()[0]['TrafficCount'],t['TrafficCount'])
 def test_invalid_batch_is_atomic(self):
  a=initial()[0];b=copy.deepcopy(a)
  with self.assertRaises(ValueError):self.out.accept([a,b],1)
  self.assertEqual(self.out.current(),[])
  del a['ItemsSold']
  with self.assertRaises(ValueError):self.out.accept([a],1)
 def test_publish_retry_after_file_before_commit(self):
  self.out.accept(initial()[:1],1);self.out.publish(self.root/'events')
  with self.out.connect() as db:db.execute('UPDATE outbox SET published=0')
  self.assertEqual(self.out.publish(self.root/'events'),1);self.assertEqual(len(list((self.root/'events').glob('*.json'))),1)
 def test_publisher_cannot_silently_change_destination(self):
  self.out.accept(initial()[:1],1);self.out.publish(self.root/'events')
  with self.assertRaises(ValueError):self.out.publish(self.root/'different')
if __name__=='__main__':unittest.main()
