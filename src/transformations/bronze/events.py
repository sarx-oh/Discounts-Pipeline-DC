# Bridge remains available for equivalence testing. Event mode consumes immutable full-ticket revisions.
FIXED_PRECISION=spark.conf.get('applebees.fixed_precision','false')=='true'
MODE=spark.conf.get('applebees.ingestion_mode','bridge')
if MODE not in ['bridge','events']:raise ValueError('Unknown ingestion mode')
if MODE=='events':
 EVENTS_PATH=spark.conf.get('applebees.events_path')
 if not EVENTS_PATH.startswith('/Volumes/'):raise ValueError('An isolated UC Volume event path is required')
 # Metadata lookup only; source data is not collected to the driver.
 TICKET_SCHEMA=spark.read.table(SOURCE+'.checks_raw').schema
 @dp.table(name='ticket_events',table_properties=PROPERTIES)
 @dp.expect_all_or_fail({'event_identity':'event_id IS NOT NULL AND revision IS NOT NULL AND revision >= 0',
                         'payload_integrity':'sha2(ticket_json,256) = payload_sha256'})
 def ticket_events():
  return (spark.readStream.format('cloudFiles').option('cloudFiles.format','json')
   .option('cloudFiles.allowOverwrites','false').option('pathGlobFilter','*.json')
   .schema('event_id STRING, ticket_key STRING, revision LONG, payload_sha256 STRING, ticket_json STRING')
   .load(EVENTS_PATH).select('*',F.col('_metadata.file_path').alias('_event_source_path'),F.col('_metadata.file_modification_time').alias('_event_file_time')))
 STREAM_CHECKS={'valid_key':'Id IS NOT NULL AND LocationId IS NOT NULL AND try_cast(BusinessDate AS DATE) IS NOT NULL',
                'matching_identity':"ticket_key = to_json(array(cast(Id AS STRING),cast(LocationId AS STRING),BusinessDate))"}
 for array,fields in [('ItemsSold',['GrossPrice','SoldPrice']),('Payments',['Amount','Gratuity']),('Tax',['Amount']),('Voids',['Amount']),('Discounts',['Amount'])]:
  valid=' AND '.join(f'(x.`{field}` IS NULL OR try_cast(x.`{field}` AS DECIMAL(20,4)) IS NOT NULL)' for field in fields)
  STREAM_CHECKS['valid_money_'+array]=f'coalesce(forall(`{array}`, x -> {valid}), true)'
 if FIXED_PRECISION:
  STREAM_CHECKS['service_charge_precision']='ServiceCharge IS NULL OR (try_cast(ServiceCharge AS DECIMAL(20,4)) IS NOT NULL AND cast(try_cast(ServiceCharge AS DECIMAL(20,4)) AS DOUBLE)=ServiceCharge)'
  for a in ['ItemsSold','Voids']:STREAM_CHECKS['quantity_precision_'+a]=f'coalesce(forall({a}, x -> x.Quantity IS NULL OR (try_cast(x.Quantity AS DECIMAL(28,8)) IS NOT NULL AND cast(try_cast(x.Quantity AS DECIMAL(28,8)) AS DOUBLE)=x.Quantity)),true)'
 STREAM_CHECKS['valid_item_discounts']='coalesce(forall(ItemsSold, x -> coalesce(forall(x.Discounts, d -> d.Amount IS NULL OR try_cast(d.Amount AS DECIMAL(20,4)) IS NOT NULL), true)), true)'
 @dp.temporary_view(name='parsed_ticket_events')
 @dp.expect_all_or_fail(STREAM_CHECKS)
 def parsed_ticket_events():
  parsed=(spark.readStream.table('ticket_events').withColumn('_ticket',F.from_json('ticket_json',TICKET_SCHEMA,{'mode':'FAILFAST'}))
    .select('_ticket.*','revision','event_id','ticket_key','ticket_json','_event_source_path','_event_file_time'))
  return (parsed.withColumn('source_file',F.concat(F.lit('immutable-events/dt='),F.col('BusinessDate'),F.lit('/'),F.col('event_id'),F.lit('.json')))
    .withColumn('ingested_at',F.col('_event_file_time')))
 dp.create_streaming_table(name='bronze_checks',table_properties=PROPERTIES)
 dp.create_auto_cdc_flow(target='bronze_checks',source='parsed_ticket_events',keys=['Id','LocationId','BusinessDate'],
   sequence_by='revision',stored_as_scd_type=1,ignore_null_updates=False,
   except_column_list=['revision','event_id','ticket_key','ticket_json','_event_source_path','_event_file_time'])
else:
 register('bronze_checks',lambda:spark.read.table(SOURCE+'.checks_raw'),private=True)

for dimension in ['locations','items','revenue_centers','employees']:
 def source_table(dimension=dimension):return spark.read.table(SOURCE+'.'+dimension+'_raw')
 register('bronze_'+dimension,source_table,private=True)

