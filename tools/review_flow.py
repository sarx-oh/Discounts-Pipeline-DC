"""CLI adapter for the local review service; explicit source run and private database."""
import sys,json,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from review_app.service import ReviewService

def main():
 p=argparse.ArgumentParser();p.add_argument('--db',type=Path,required=True);s=p.add_subparsers(dest='action',required=True)
 a=s.add_parser('import');a.add_argument('run',type=Path)
 a=s.add_parser('queue');a.add_argument('snapshot');a.add_argument('--budget',type=int,default=50);a.add_argument('--include-controls',action='store_true')
 a=s.add_parser('case');a.add_argument('case_id')
 a=s.add_parser('record');a.add_argument('event',type=Path)
 a=s.add_parser('summary');a.add_argument('snapshot')
 a=s.add_parser('import-current');a.add_argument('file',type=Path)
 a=s.add_parser('current-queue');a.add_argument('--budget',type=int,default=50);a.add_argument('--location');a.add_argument('--include-reviewed',action='store_true')
 a=s.add_parser('receipts');a.add_argument('snapshot');a.add_argument('file',type=Path)
 a=p.parse_args();service=ReviewService(a.db)
 if a.action=='import':result=service.import_run(a.run)
 elif a.action=='queue':result=service.queue(a.snapshot,a.budget,a.include_controls)
 elif a.action=='case':result=service.case(a.case_id)
 elif a.action=='record':result=service.record(json.loads(a.event.read_text()))
 elif a.action=='import-current':result=service.import_current(json.loads(a.file.read_text()))
 elif a.action=='current-queue':result=service.current_queue(a.budget,a.location,a.include_reviewed)
 elif a.action=='receipts':result=service.attach_receipts(a.snapshot,a.file)
 else:result=service.summary(a.snapshot)
 print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
if __name__=='__main__':main()
