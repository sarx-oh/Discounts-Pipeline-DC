# Test-only acceptance gate. Never point this at changing production sources.
REFERENCE=spark.conf.get('applebees.reference_prefix','')
if REFERENCE:
 if not re.fullmatch(r'[A-Za-z_]\w*\.[A-Za-z_]\w*',REFERENCE):raise ValueError('Invalid comparison prefix')
 outputs=['silver_checks','silver_dim_locations','silver_dim_items','silver_dim_revenue_centers','silver_dim_employees','silver_items_sold','silver_payments','silver_discounts','silver_taxes','silver_voids']+[n for n,e in QUERIES.items() if e['kind']=='materialized_view' and n.startswith(('silver_','gold_'))]
 @dp.materialized_view(name='phase4_equivalence')
 @dp.expect_all_or_fail({'exact_rows':'different_rows = 0'})
 def equivalence():
  frames=[]
  for name in outputs:
   layer,table=name.split('_',1);ref=spark.read.table(REFERENCE+'_'+layer+'.'+table);actual=spark.read.table(name)
   # Explicit reference column order prevents positional EXCEPT mismatches.
   cols=[c for c in ref.columns if MODE!='events' or c not in ['ingested_at','source_file']]
   difference=actual.select(*cols).exceptAll(ref.select(*cols)).unionByName(ref.select(*cols).exceptAll(actual.select(*cols)))
   frames.append(difference.agg(F.count('*').alias('different_rows')).withColumn('table_name',F.lit(name)))
  result=frames[0]
  for frame in frames[1:]:result=result.unionByName(frame)
  return result

