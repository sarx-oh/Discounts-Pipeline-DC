# Replaced by the deployment bundler only when an explicitly frozen artifact is supplied.
FROZEN_MODEL = None
FROZEN_POLICY = None
# SCORING_BUNDLE_HELPERS
_MODEL_CACHE = None
def score_payload(payload,channel):
 global _MODEL_CACHE
 if _MODEL_CACHE is None:_MODEL_CACHE=json.loads(lzma.decompress(FROZEN_MODEL_PACKED))
 return json.dumps(score_ticket(payload,channel,_MODEL_CACHE,FROZEN_POLICY),allow_nan=False)

if MODE=='events' and FROZEN_MODEL is not None:
 score_udf=F.udf(score_payload,'string')
 @dp.table(name='ticket_score_events',table_properties=PROPERTIES)
 def ticket_score_events():
  channels=spark.read.table('bronze_revenue_centers').select(F.col('Id').alias('_channel_id'),F.col('Name').alias('_channel_name'))
  stream=spark.readStream.table('parsed_ticket_events')
  # Stream-static lookup: dimension changes require an explicit rescore/backfill.
  joined=stream.join(channels,stream.RevenueCenterId==channels._channel_id,'left')
  return joined.select('Id','LocationId','BusinessDate','revision','event_id',score_udf('ticket_json','_channel_name').alias('candidate_json'),F.lit(FROZEN_MODEL['model_version']).alias('model_version'))
 dp.create_streaming_table(name='ticket_candidates_current',table_properties=PROPERTIES)
 dp.create_auto_cdc_flow(target='ticket_candidates_current',source='ticket_score_events',keys=['Id','LocationId','BusinessDate'],
   sequence_by='revision',stored_as_scd_type=1,ignore_null_updates=False,except_column_list=['revision'])

