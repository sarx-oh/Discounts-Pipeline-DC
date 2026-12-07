"""Phase 4 shadow Silver/Gold migration. Existing Bronze is a read-only boundary.

Run only inside a serverless Lakeflow pipeline in an isolated schema. This module
never creates schemas, writes to existing tables, or changes the original Job.
"""
import json,re
from pathlib import Path
from pyspark import pipelines as dp
from pyspark.sql import functions as F

SOURCE=spark.conf.get('applebees.source_bronze')
if not re.fullmatch(r'[A-Za-z_]\w*\.[A-Za-z_]\w*',SOURCE):raise ValueError('Invalid source catalog.schema')
KEY=['CheckId','LocationId','BusinessDate']
REFRESH_POLICY = 'auto'
QUALITY_REFRESH_POLICY = 'auto'
QUALITY_REFRESH_TABLES={'silver_item_quality','silver_ticket_quality','silver_reference_quality'}
CORE_REFRESH_TABLES={'silver_checks','silver_items_sold','silver_payments','silver_discounts','silver_taxes','silver_voids','gold_ticket_metrics','gold_daily_location_channel','gold_discount_type_daily','gold_employee_ticket_activity','gold_employee_activity_daily'}
PROPERTIES={'delta.enableRowTracking':'true','delta.enableChangeDataFeed':'true','delta.enableDeletionVectors':'true','delta.feature.timestampNtz':'supported'}

def register(name,fn,private=False,checks=None):
 # In event mode these checks run on each parsed revision before CDC, not inside current-state MVs.
 if checks and not (MODE=='events' and (private or name=='silver_checks')):fn=dp.expect_all_or_fail(checks)(fn)
 # Internal projections do not need independent persisted snapshots.
 if private:return dp.temporary_view(name=name)(fn)
 return dp.materialized_view(name=name,table_properties=PROPERTIES,refresh_policy=REFRESH_POLICY if name in CORE_REFRESH_TABLES else QUALITY_REFRESH_POLICY if name in QUALITY_REFRESH_TABLES else 'auto')(fn)

