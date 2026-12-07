QUERIES=json.loads((Path(__file__).parent/'queries.json').read_text())['queries']
for name,entry in QUERIES.items():
 def query(sql=entry['query']):return spark.sql(sql)
 if entry['kind']=='temporary_view':dp.temporary_view(name=name)(query)
 else:register(name,query)

