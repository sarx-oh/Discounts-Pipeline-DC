"""Synthetic behavioral checks, not estimates of fraud detection accuracy."""
import sys,json,copy,math
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT/'tests')]
from fixtures import ticket,item,discount,payment
from scoring.ticket import score_ticket
m=json.loads((ROOT/'runtime/selected_model_20261206/model.json').read_text());policy=json.loads((ROOT/'configs/detection_prototype.json').read_text());counts={'monotonic_discount_contexts':0,'discount_levels_scored':0,'ineligible_missing_payments':0,'missing_tip_finite_prediction':0,'idempotent_replay':0};details=[]
def score(t):return score_ticket(json.dumps(t),'In-Store',m,policy)
for i in range(30):
 gross=20.+i*10;t=ticket(900000+i);t['ItemsSold']=[item(1,gross,gross,[])];t['Tax'][0]['Amount']=1.;t['Voids']=[];t['TrafficCount']=1+i%5;t['CloseTime']='2099-01-01T'+('12:30:00' if i%2 else '13:15:00');results=[]
 for ratio in [.05,.20,.40,.60,.80]:
  observed=round(gross*ratio,2);t['Discounts']=[discount(observed)];t['Payments']=[payment(gross-observed+3,-2)]
  r=score(t);assert r['scoring_status']=='SCORED';e=r['case']['model_evidence'];assert math.isfinite(e['expected_ratio']);results.append((e['expected_ratio'],e['residual'],e['statistical_candidate']));counts['discount_levels_scored']+=1
 assert max(x[0] for x in results)-min(x[0] for x in results)<1e-12
 assert all(a[1]<b[1] and int(a[2])<=int(b[2]) for a,b in zip(results,results[1:]));counts['monotonic_discount_contexts']+=1
 assert score(t)==score(copy.deepcopy(t));counts['idempotent_replay']+=1
 missing=copy.deepcopy(t);missing['Payments']=[];assert score(missing)['scoring_status']=='INELIGIBLE';counts['ineligible_missing_payments']+=1
 # Missing void amounts and units retain accounting eligibility and use trained imputation.
 unknown=copy.deepcopy(t);unknown['Voids']=[{'Amount':None,'Quantity':None,'VoidCategoryName':'UNSEEN'}];r=score(unknown);assert math.isfinite(r['case']['model_evidence']['expected_ratio'])
 details.append({'context':i,'low_discount_flag':results[0][2],'high_discount_flag':results[-1][2]})
counts.pop('missing_tip_finite_prediction');counts['missing_void_finite_prediction']=30
report={'status':'PASS','model_version':m['model_version'],'checks':counts,'scope':'30 synthetic contexts, five discount levels each. Accounting-preserving perturbations; no claim of real false-positive rate or precision.','context_results':details};(HERE/'controlled_validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(counts))
