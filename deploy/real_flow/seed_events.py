# Databricks notebook source
"""One-time initial copy from pinned original Bronze into a NEW event volume.
Never writes original schemas. Future changes require revisioned full tickets.
"""
import json
from pyspark.sql import functions as F
SOURCE='workspace.applebees_bronze.checks_raw'
VERSION=1
DEST='/Volumes/workspace/applebees_phase4_real_20261206/events/input/initial_v2'
EXPECTED=2142846
cols=['Id','LocationId','BusinessDate','TableName','OpenTime','CloseTime','TrafficCount','ServiceCharge','LoyaltyId','RevenueCenterId','Tax','Discounts','Payments','ItemsSold','Voids']
tickets=spark.read.option('versionAsOf',VERSION).table(SOURCE).select(*cols)
quality=tickets.agg(F.count('*').alias('n'),F.countDistinct(F.struct('Id','LocationId','BusinessDate')).alias('keys')).first().asDict()
assert quality['n']==EXPECTED and quality['keys']==EXPECTED,quality
payload=tickets.select(F.to_json(F.array(F.col('Id').cast('string'),F.col('LocationId').cast('string'),F.col('BusinessDate').cast('string'))).alias('ticket_key'),F.to_json(F.struct(*[F.col(c) for c in cols]),{'ignoreNullFields':'false'}).alias('ticket_json'))
events=payload.withColumn('revision',F.lit(1).cast('long')).withColumn('payload_sha256',F.sha2('ticket_json',256)).withColumn('event_id',F.sha2(F.concat_ws(':','ticket_key',F.col('revision').cast('string'),'payload_sha256'),256))
# Serverless does not support errorifexists. The versioned destination must be
# absent; retries inspect a completed copy instead of overwriting it.
try:
 existing=dbutils.fs.ls(DEST)
except Exception as error:
 if not any(token in str(error) for token in ['FileNotFoundException','PATH_NOT_FOUND','does not exist']):raise
 existing=[]
if not existing:
 events.repartition(32).write.mode('overwrite').json(DEST)
verify=spark.read.json(DEST).agg(F.count('*').alias('n'),F.countDistinct('event_id').alias('ids')).first().asDict()
assert verify['n']==EXPECTED and verify['ids']==EXPECTED,verify
dbutils.notebook.exit(json.dumps({'status':'PASS','source':SOURCE,'source_version':VERSION,'tickets':EXPECTED,'destination':DEST,'revision':1}))
