@dp.temporary_view(name='ticket_base')
def ticket_base():
 return (spark.read.table('bronze_checks').withColumnRenamed('Id','CheckId')
  .withColumn('BusinessDateRaw',F.col('BusinessDate')).withColumn('BusinessDate',F.expr('try_cast(BusinessDate AS DATE)'))
  .withColumn('source_date',F.to_date(F.regexp_extract('source_file',r'dt=(\d{4}-\d{2}-\d{2})',1))))

def headers():
 base=spark.read.table('ticket_base')
 if FIXED_PRECISION:base=base.withColumn('ServiceCharge',F.col('ServiceCharge').cast('decimal(20,4)'))
 return (base.drop('ItemsSold','Payments','Discounts','Tax','Voids')
  .withColumn('open_local',F.expr('try_cast(OpenTime AS TIMESTAMP_NTZ)'))
  .withColumn('close_local',F.expr('try_cast(CloseTime AS TIMESTAMP_NTZ)')))
register('silver_checks',headers,checks={'key_present':'CheckId IS NOT NULL AND LocationId IS NOT NULL AND BusinessDate IS NOT NULL','partition_matches':'source_date IS NOT NULL AND source_date = BusinessDate'})
for dimension in ['locations','items','revenue_centers','employees']:
 def dim(dimension=dimension):return spark.read.table('bronze_'+dimension)
 register('silver_dim_'+dimension,dim,checks={'key_present':'Id IS NOT NULL'})

def children(field,position):
 return spark.read.table('ticket_base').select(*KEY,F.posexplode(field).alias(position,'record')).select(*KEY,position,'record.*')
def cast_money_columns(df,fields):
 for field in fields:
  # Preserve conversion validity before casting, then fail the materialized view if invalid.
  df=df.withColumn('_valid_'+field,F.col(field).isNull()|F.expr(f'try_cast(`{field}` AS DECIMAL(20,4))').isNotNull())
  df=df.withColumn(field,F.expr(f'try_cast(`{field}` AS DECIMAL(20,4))'))
 return df
for name,field,pos,amounts in [('items_sold','ItemsSold','item_pos',['GrossPrice','SoldPrice']),('payments','Payments','payment_pos',['Amount','Gratuity']),('taxes','Tax','tax_pos',['Amount']),('voids','Voids','void_pos',['Amount'])]:
 # Keep validation flags private, public tables preserve the original column contract.
 def parsed(field=field,pos=pos,amounts=amounts):
  frame=cast_money_columns(children(field,pos).drop('Discounts'),amounts)
  if FIXED_PRECISION and field in ['ItemsSold','Voids']:frame=frame.withColumn('Quantity',F.col('Quantity').cast('decimal(28,8)'))
  return frame
 register('_checked_'+name,parsed,private=True,checks={f'valid_{a}':f'_valid_{a}' for a in amounts})
 def public(name=name,amounts=amounts):return spark.read.table('_checked_'+name).drop(*['_valid_'+a for a in amounts])
 register('silver_'+name,public)

def discounts():
 header=children('Discounts','discount_pos').withColumn('discount_scope',F.lit('ticket'))
 line=(children('ItemsSold','item_pos').select(*KEY,'item_pos',F.posexplode('Discounts').alias('discount_pos','record'))
 .select(*KEY,'item_pos','discount_pos','record.*').withColumn('discount_scope',F.lit('item')))
 return cast_money_columns(header.unionByName(line,allowMissingColumns=True),['Amount'])
register('_checked_discounts',discounts,private=True,checks={'valid_amount':'_valid_Amount'})
register('silver_discounts',lambda:spark.read.table('_checked_discounts').drop('_valid_Amount'))

@dp.temporary_view(name='eda_input_facts')
def facts():
 checks=spark.read.table('silver_checks');items=spark.read.table('silver_items_sold');payments=spark.read.table('silver_payments');discounts=spark.read.table('silver_discounts')
 d=discounts.groupBy(*KEY).agg(F.max(F.when(F.col('Amount')>0,1).otherwise(0)).alias('has_discount'),F.sum(F.when(F.col('discount_scope')=='ticket',F.col('Amount')).otherwise(0)).alias('ticket_discount_amount'),F.sum(F.when(F.col('discount_scope')=='item',F.col('Amount')).otherwise(0)).alias('item_discount_amount'))
 p=payments.groupBy(*KEY).agg(F.count('*').alias('payment_count'),F.sum('Amount').alias('payment_amount_raw'),F.sum('Gratuity').alias('gratuity_raw'),F.max(F.when(F.col('Gratuity')<0,1).otherwise(0)).alias('has_negative_gratuity'))
 i=items.groupBy(*KEY).agg(F.count('*').alias('item_line_count'),F.sum('GrossPrice').alias('grossprice_sum_unvalidated'),F.sum('SoldPrice').alias('soldprice_sum_unvalidated'))
 v=spark.read.table('silver_voids').groupBy(*KEY).agg(F.count('*').alias('void_count'))
 t=spark.read.table('silver_taxes').groupBy(*KEY).agg(F.sum('Amount').alias('tax_amount'))
 for child in [d,p,i,v,t]:checks=checks.join(child,KEY,'left')
 return checks.fillna(0,subset=['has_discount','payment_count','item_line_count','void_count','has_negative_gratuity'])

for alias,table in {'items':'items_sold','payments':'payments','discounts':'discounts','taxes':'taxes','voids':'voids','locations':'dim_locations','channels':'dim_revenue_centers','employees':'dim_employees'}.items():
 def read_alias(table=table):return spark.read.table('silver_'+table)
 dp.temporary_view(name='eda_input_'+alias)(read_alias)

