# Opt-in real-data serving projection. Existing trial pipelines keep their contract.
if MODE=='events' and FROZEN_MODEL is not None and spark.conf.get('applebees.review_serving','false')=='true':
 @dp.materialized_view(name='gold_review_tickets',table_properties=PROPERTIES,refresh_policy='incremental_strict')
 def gold_review_tickets():
  current=spark.read.table('ticket_candidates_current')
  def field(path):return F.get_json_object('candidate_json',path)
  return current.select(F.col('Id').cast('string').alias('ticket_id'),F.col('LocationId').cast('string').alias('location'),F.col('BusinessDate').cast('string').alias('business_date'),
   'event_id','model_version','candidate_json',field('$.case.ticket_key').alias('ticket_key'),field('$.case.case_id').alias('case_id'),field('$.classification').alias('classification'),
   field('$.is_candidate').cast('boolean').alias('flagged'),field('$.scoring_status').alias('scoring_status'),
   field('$.case.model_evidence.discount_amount').cast('double').alias('observed'),
   (field('$.case.model_evidence.gross').cast('double')*field('$.case.model_evidence.expected_ratio').cast('double')).alias('expected'),
   F.when((field('$.is_candidate')=='true') & field('$.case.model_evidence.excess_amount').isNotNull(),F.greatest(F.lit(0.),field('$.case.model_evidence.excess_amount').cast('double'))).alias('excess'))
