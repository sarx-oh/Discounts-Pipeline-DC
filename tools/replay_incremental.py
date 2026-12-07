"""Local raw-ticket changes -> frozen scoring -> immutable evidence -> current review queue."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from incremental.replay import replay

def main():
 p=argparse.ArgumentParser();p.add_argument('--tickets',type=Path,required=True);p.add_argument('--revision',type=int,required=True);p.add_argument('--state',type=Path,required=True);p.add_argument('--model',type=Path,required=True);p.add_argument('--channels',type=Path,required=True);p.add_argument('--policy',type=Path,default=ROOT/'configs/detection_prototype.json');a=p.parse_args()
 channels={str(x['Id']):x['Name'] for x in json.loads(a.channels.read_text())}
 print(json.dumps(replay(json.loads(a.tickets.read_text()),a.revision,a.state,json.loads(a.model.read_text()),channels,json.loads(a.policy.read_text())),indent=2))
if __name__=='__main__':main()
