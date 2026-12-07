"""Serve the UI on loopback. Defaults to synthetic demo; private data requires --db."""
import argparse,json,sys,secrets,sqlite3,getpass
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from urllib.parse import urlparse,parse_qs
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from review_app.web import dataset,record_review
from review_app.workflow import read_events,record_action

def main():
 p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=4173);p.add_argument('--db',type=Path);p.add_argument('--allow-reviews',action='store_true');p.add_argument('--currency',choices=['USD','MXN']);p.add_argument('--demo-workflow-db',type=Path,default=ROOT/'runtime/ui_demo/workflow.sqlite');p.add_argument('--reviewer',default=getpass.getuser());p.add_argument('--escalation-team',default='Review lead');a=p.parse_args()
 if a.db and not a.db.is_file():p.error('--db must be an existing review database')
 if a.allow_reviews and not a.db:p.error('--allow-reviews requires --db')
 if not a.reviewer.strip() or not a.escalation_team.strip():p.error('Local reviewer and escalation team must not be empty')
 workflow_db=a.db or a.demo_workflow_db
 token=secrets.token_urlsafe(32);origin=f'http://127.0.0.1:{a.port}'
 class Handler(SimpleHTTPRequestHandler):
  def __init__(self,*args,**kwargs):super().__init__(*args,directory=str(ROOT/'ui/review-hub/dist'),**kwargs)
  def log_message(self,fmt,*args):pass
  def end_headers(self):
   self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; script-src 'self'; connect-src 'self'; frame-ancestors 'none'");super().end_headers()
  def valid_host(self):return self.headers.get('Host') in [f'127.0.0.1:{a.port}',f'localhost:{a.port}']
  def reply(self,value,status=200):
   b=json.dumps(value,allow_nan=False).encode();self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
  def do_GET(self):
   if not self.valid_host():return self.reply({'error':'Invalid host'},403)
   parts=urlparse(self.path)
   if parts.path=='/api/data':
    try:return self.reply({**(dataset(a.db,a.allow_reviews,a.currency) if a.db else {'mode':'demo'}),'csrf':token,'workflow':read_events(workflow_db),'workflowAvailable':True,'session':{'name':a.reviewer,'kind':'local','escalationTeam':a.escalation_team}})
    except (ValueError,sqlite3.Error) as e:return self.reply({'error':str(e)},400)
   if parts.path=='/api/case':
    if not a.db:return self.reply({'error':'No local database selected'},404)
    try:
     case_id=parse_qs(parts.query).get('id',[''])[0]
     # Read-only detail lookup; no schema writes just to display a receipt.
     db=sqlite3.connect(a.db.resolve().as_uri()+'?mode=ro',uri=True)
     try:row=db.execute('SELECT body FROM case_receipts WHERE case_id=?',(case_id,)).fetchone()
     finally:db.close()
     return self.reply({'receipt':json.loads(row[0]) if row else None})
    except Exception:return self.reply({'error':'Receipt unavailable'},400)
   if parts.path.startswith('/api/'):return self.reply({'error':'Unknown endpoint'},404)
   return super().do_GET()
  def do_POST(self):
   if not self.valid_host() or self.headers.get('Origin') not in [origin,f'http://localhost:{a.port}'] or self.headers.get('X-Review-Token')!=token:return self.reply({'error':'Invalid request origin or session'},403)
   if self.path not in ['/api/reviews','/api/workflow']:return self.reply({'error':'Unknown endpoint'},404)
   if (a.db and not a.allow_reviews) or (not a.db and self.path=='/api/reviews'):return self.reply({'error':'This local session is read-only'},403)
   try:
    size=int(self.headers.get('Content-Length',0))
    if not 0<size<=12000:raise ValueError('Invalid request size')
    body=json.loads(self.rfile.read(size))
    if self.path=='/api/workflow':return self.reply({'event':record_action(workflow_db,body,demo=not bool(a.db),actor=a.reviewer,escalation_team=a.escalation_team)})
    return self.reply({'review':record_review(a.db,body)})
   except Exception as e:return self.reply({'error':str(e) if isinstance(e,(ValueError,KeyError,TypeError)) else 'Could not save review'},400)
 server=ThreadingHTTPServer(('127.0.0.1',a.port),Handler);print(f'Review Hub: {origin} — '+('local data' if a.db else 'synthetic demo'),flush=True)
 try:server.serve_forever()
 except KeyboardInterrupt:pass
 finally:server.server_close()
if __name__=='__main__':main()
