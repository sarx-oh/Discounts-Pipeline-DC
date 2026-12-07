"""Publish a local immutable batch of complete new/corrected tickets. No cloud calls."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from incremental.events import TicketOutbox

def main():
 p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--revision',type=int,required=True);p.add_argument('--db',type=Path,required=True);p.add_argument('--events',type=Path,required=True);a=p.parse_args()
 tickets=json.loads(a.input.read_text())
 if not isinstance(tickets,list):raise ValueError('Expected a JSON array of complete tickets')
 outbox=TicketOutbox(a.db);result=outbox.accept(tickets,a.revision);result['published']=outbox.publish(a.events)
 print(json.dumps(result,indent=2))
if __name__=='__main__':main()
