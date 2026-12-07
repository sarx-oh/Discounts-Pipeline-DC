"""Prepare an equivalent SQL proposal removing a one-row CROSS JOIN. No deployment."""
import copy,hashlib,json,re
from pathlib import Path
from pipeline_sources import query_document
ROOT=Path(__file__).resolve().parents[1]
def inline_parameters(queries):
 result=copy.deepcopy(queries)
 params=result['eda_parameters']['query']
 match=re.fullmatch(r'SELECT ([0-9.]+) AS tolerance,\s*([0-9]+) AS min_employee_tickets,\s*([0-9]+) AS min_peer_tickets',params)
 if not match:raise ValueError('Parameter definition changed; cannot assume a single constant row')
 values=dict(zip(['tolerance','min_employee_tickets','min_peer_tickets'],match.groups()))
 query=result['eda_tickets']['query'];marker='classified AS (\n SELECT *,\n'
 if query.count(marker)!=1 or query.count('FROM reconciled CROSS JOIN eda_parameters p')!=1:raise ValueError('Query structure changed')
 query=query.replace(marker,'classified AS (\n SELECT *, '+', '.join(value+' AS '+name for name,value in values.items())+',\n')
 for name,value in values.items():query=query.replace('p.'+name,value)
 query=query.replace('FROM reconciled CROSS JOIN eda_parameters p','FROM reconciled')
 if 'CROSS JOIN' in query or re.search(r'\bp\.',query.split('classified AS (',1)[1]):raise ValueError('Unresolved parameter reference')
 result['eda_tickets']['query']=query
 return result
if __name__=='__main__':
 original=query_document(ROOT)
 proposed=inline_parameters(original['queries']);out=ROOT/'runtime/optimization_proposal';out.mkdir(parents=True,exist_ok=True)
 (out/'queries.json').write_text(json.dumps({**original,'queries':proposed,'status':'LOCAL_PROPOSAL_NOT_DEPLOYED'},indent=2)+'\n')
 (out/'manifest.json').write_text(json.dumps({'reason':'Observed PLAN_NOT_INCREMENTALIZABLE: CROSS Join in gold_ticket_metrics','source_query_sha256':hashlib.sha256(original['queries']['eda_tickets']['query'].encode()).hexdigest(),'changed_query':'eda_tickets','parameters_are_exact_one_row_literals':True,'same_projected_parameter_names_and_literal_types':True,'remote_calls':0},indent=2)+'\n')
 print(out)
