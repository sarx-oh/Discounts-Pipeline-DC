"""Prepare tiny synthetic event trial and acceptance gate locally; no remote calls."""
import json,sys,hashlib
from pathlib import Path
from bundle_ldp import bundle
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT/'tests')]
from fixtures import initial,changed,ticket
from incremental.events import TicketOutbox
from scoring.ticket import score_ticket

def prepare(stage):
 if stage not in ('initial','repeat','new','correction','new_and_correction','optimize','bootstrap_optimize','correction_after_optimize','quality_optimize','quality_correction','late_revision','quality_bootstrap','quality_strict','final_new'):raise ValueError(stage)
 dest=ROOT/'runtime/event_trial_full';dest.mkdir(parents=True,exist_ok=True)
 updated,incomplete=changed();rows=updated+[initial()[1]]+incomplete
 if stage in ('new','correction','new_and_correction'):rows.append(ticket(9050))
 if stage in ('correction','new_and_correction'):
  corrected=changed()[0][0];corrected['Id']=9003
  rows=[corrected if row['Id']==9003 else row for row in rows]
 outbox=TicketOutbox(dest/'outbox.sqlite')
 incoming=[next(row for row in rows if row['Id']==9003)] if stage=='correction' else [rows[-1]] if stage=='new' else rows
 if stage=='new_and_correction':incoming=[row for row in rows if row['Id'] in (9003,9050)]
 if stage in ('optimize','bootstrap_optimize','quality_optimize','quality_bootstrap','quality_strict'):incoming=[]
 if stage=='correction_after_optimize':
  corrected=changed()[0][0];corrected['Id']=9004;incoming=[corrected]
 if stage=='final_new':incoming=[ticket(9051)]
 if stage=='quality_correction':
  corrected=changed()[0][0];corrected['Id']=9005;incoming=[corrected]
 if stage in ('repeat','late_revision'):
  with outbox.connect() as db:incoming=[json.loads(row[0]) for row in db.execute('SELECT body FROM tickets ORDER BY key')]
 revision=5 if stage=='final_new' else 4 if stage=='quality_correction' else 3 if stage=='correction_after_optimize' else 2 if stage in ('correction','new_and_correction','repeat') else 1
 if stage in ('repeat','late_revision'):
  with outbox.connect() as db:revision=db.execute('SELECT coalesce(max(revision),1) FROM tickets').fetchone()[0]
 counts=outbox.accept(incoming,revision);outbox.publish(dest/'events')
 if stage=='late_revision':
  # Simulate a valid historical revision delayed in transport, not a new correction.
  # Same key/revision/payload already accepted by the publisher before revision 4.
  from incremental.events import canonical,identity
  old=next(row for row in initial() if row['Id']==9005)
  key=identity(old);body=canonical(old);digest=hashlib.sha256(body.encode()).hexdigest()
  with outbox.connect() as db:
   known=db.execute('SELECT hash FROM revisions WHERE key=? AND revision=2',(key,)).fetchone()
   head=db.execute('SELECT revision FROM tickets WHERE key=?',(key,)).fetchone()
  if not known or known[0]!=digest or head[0]<=2:raise ValueError('Historical revision must be known and older than current')
  event_id=hashlib.sha256(canonical([key,2,digest]).encode()).hexdigest()
  event={'event_id':event_id,'ticket_key':key,'revision':2,'payload_sha256':digest,'ticket_json':body}
  target=dest/'events'/(event_id+'.json');content=canonical(event)+'\n'
  if target.exists() and target.read_text()!=content:raise ValueError('Immutable historical event conflict')
  target.write_text(content)

 with outbox.connect() as db:rows=[json.loads(row[0]) for row in db.execute('SELECT body FROM tickets ORDER BY key')]
 artifact=json.loads((ROOT/'runtime/frozen_baseline_20261202/model.json').read_text());policy=json.loads((ROOT/'configs/detection_prototype.json').read_text())
 expected=[]
 for row in rows:
  result=score_ticket(json.dumps(row),'SYNTHETIC_CHANNEL_B' if row['RevenueCenterId']==9002 else 'SYNTHETIC_CHANNEL_A',artifact,policy)
  expected.append((row['Id'],row['LocationId'],row['BusinessDate'],json.dumps(result,allow_nan=False)))
 options_path=dest/'build_options.json'
 if stage=='bootstrap_optimize':options_path.write_text(json.dumps({'inline_parameters':True,'refresh_policy':'incremental'}))
 if stage in ('optimize','correction_after_optimize'):options_path.write_text(json.dumps({'inline_parameters':True,'refresh_policy':'incremental_strict'}))
 if stage=='quality_optimize':options_path.write_text(json.dumps({'inline_parameters':True,'refresh_policy':'incremental_strict','quality_refresh_policy':'incremental_strict'}))
 if stage in ('quality_bootstrap','quality_strict'):
  mode='incremental' if stage=='quality_bootstrap' else 'incremental_strict'
  options_path.write_text(json.dumps({'inline_parameters':True,'refresh_policy':mode,'quality_refresh_policy':mode,'materialize_ticket_features':True}))
 options=json.loads(options_path.read_text()) if options_path.exists() else {}
 code=bundle(ROOT/'runtime/frozen_baseline_20261202/model.json',**options)
 code=code.replace("REFERENCE=spark.conf.get('applebees.reference_prefix','')","REFERENCE="+repr('workspace.applebees_test_f1e4901c804c' if stage=='initial' else ''))
 # Synthetic-only gate validates complete current keyset and exact frozen scoring output.
 code+='\n'+(ROOT/'src/scoring/comparison.py').read_text()+'\n'
 code+='\nTRIAL_EXPECTED = '+repr(expected)+'\n'
 code+='''
compare_candidates_udf=F.udf(candidate_differences,'array<string>')
@dp.materialized_view(name='phase4_event_acceptance')
@dp.expect_all_or_fail({'equivalent_current_candidates':'different_rows = 0 AND compared_rows = '+str(len(TRIAL_EXPECTED))})
def phase4_event_acceptance():
 expected=spark.createDataFrame(TRIAL_EXPECTED,'Id LONG, LocationId LONG, BusinessDate STRING, expected_json STRING')
 actual=spark.read.table('ticket_candidates_current').select(F.col('Id').cast('long'),F.col('LocationId').cast('long'),F.col('BusinessDate').cast('string'),'candidate_json')
 compared=actual.join(expected,['Id','LocationId','BusinessDate'],'full_outer').withColumn('differences',compare_candidates_udf('candidate_json','expected_json'))
 bad=F.size('differences')>0
 return compared.agg(F.sum(F.when(bad,1).otherwise(0)).alias('different_rows'),F.count('*').alias('compared_rows'),F.first(F.when(bad,F.to_json(F.struct('Id','differences'))),ignorenulls=True).alias('example_difference'))
'''
 # Child tables must replace the complete corrected ticket and retain omitted tickets.
 counts_expected={name:sum(len(row[field]) for row in rows) for name,field in [('silver_items_sold','ItemsSold'),('silver_payments','Payments'),('silver_taxes','Tax'),('silver_voids','Voids')]}
 counts_expected['silver_checks']=len(rows)
 counts_expected['silver_discounts']=sum(len(row['Discounts'])+sum(len(i['Discounts']) for i in row['ItemsSold']) for row in rows)
 code+='\nTRIAL_COUNTS = '+repr(counts_expected)+'\n'
 code+='''
@dp.materialized_view(name='phase4_child_acceptance')
@dp.expect_all_or_fail({'exact_child_counts':'actual_count = expected_count'})
def phase4_child_acceptance():
 frames=[spark.read.table(name).agg(F.count('*').alias('actual_count')).withColumn('expected_count',F.lit(count)).withColumn('table_name',F.lit(name)) for name,count in TRIAL_COUNTS.items()]
 result=frames[0]
 for frame in frames[1:]:result=result.unionByName(frame)
 return result
'''
 expected_gold=[];net_total=0.;discount_total=0.
 for row in rows:
  result=score_ticket(json.dumps(row),'SYNTHETIC_CHANNEL_B' if row['RevenueCenterId']==9002 else 'SYNTHETIC_CHANNEL_A',artifact,policy)['features']
  net=sum(float(i['SoldPrice']) for i in row['ItemsSold'])-sum(float(d['Amount']) for d in row['Discounts']) if row['ItemsSold'] else None
  expected_gold.append((row['Id'],row['LocationId'],row['BusinessDate'],row['RevenueCenterId'],result['gross'],net,result['final_account'],result['discount_amount']))
  if result['reconciled']:net_total+=net;discount_total+=result['discount_amount']
 code+='\nTRIAL_GOLD = '+repr(expected_gold)+'\n'
 code+="""
@dp.materialized_view(name='phase4_amount_acceptance')
@dp.expect_all_or_fail({'exact_ticket_amounts':'different_rows = 0'})
def phase4_amount_acceptance():
 expected=spark.createDataFrame(TRIAL_GOLD,'CheckId LONG, LocationId LONG, BusinessDate STRING, RevenueCenterId LONG, gross DOUBLE, net DOUBLE, account DOUBLE, discount DOUBLE')
 actual=spark.read.table('gold_ticket_metrics').select(F.col('CheckId').cast('long'),F.col('LocationId').cast('long'),F.col('BusinessDate').cast('string'),F.col('RevenueCenterId').cast('long'),F.col('grossprice_sum_unvalidated').cast('double').alias('gross'),F.col('net_sales_candidate').cast('double').alias('net'),F.col('account_candidate').cast('double').alias('account'),F.col('discount_total_raw').cast('double').alias('discount'))
 return actual.exceptAll(expected).unionByName(expected.exceptAll(actual)).agg(F.count('*').alias('different_rows'))
"""
 code+='\nTRIAL_NET = '+repr(net_total)+'\nTRIAL_DISCOUNT = '+repr(discount_total)+'\n'
 code+="""
@dp.materialized_view(name='phase4_daily_acceptance')
@dp.expect_all_or_fail({'exact_daily_totals':'net = expected_net AND discount = expected_discount'})
def phase4_daily_acceptance():
 return spark.read.table('gold_daily_location_channel').agg(F.sum('net_sales_reconciled').alias('net'),F.sum('discounts_reconciled').alias('discount')).withColumn('expected_net',F.lit(TRIAL_NET)).withColumn('expected_discount',F.lit(TRIAL_DISCOUNT))
"""
 if stage in ('repeat','late_revision'):
  previous=json.loads((dest/'remote.json').read_text())['bundle_sha256']
  if hashlib.sha256(code.encode()).hexdigest()!=previous:raise ValueError('Repeat must use the identical deployed source; do not conflate migration with no-change replay')
 (dest/'pipeline.py').write_text(code)
 report={'stage':stage,'input_changes':counts,'expected_tickets':len(rows),'expected_child_counts':counts_expected,'source_sha256':hashlib.sha256(code.encode()).hexdigest()}
 (dest/('prepared_'+stage+'.json')).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':prepare(sys.argv[1])
