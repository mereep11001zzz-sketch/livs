from pathlib import Path
import csv,json
P=Path(__file__).resolve().parent; D=P.parent
v=json.load(open(P/'currency-registry.json')); u=json.load(open(P/'currency-unions.json')); a=json.load(open(D/'world-borders-r01/atlas-review.json'))
c=list(csv.DictReader(open(D/'world-cities-r01/countries.tsv'),delimiter='\t'))
cur=v['currencies'];countries=v['country_assignments']; cr={x['currency_id']:x for x in cur}
assert len(cur)==len(cr)==len({x['code'] for x in cur})==138
assert sum(x['type']=='national' for x in cur)==132
assert len(u)==6 and sum(len(x['members']) for x in u)==40
assert [(x['country_id'],x['country_ja'],x['population']) for x in countries]==[(x['id'],x['country_ja'],int(x['population'])) for x in c]
assert len(countries)==172 and sum(x['population'] for x in countries)==500_000_000
for x in countries:
 item=cr[x['primary_currency_id']]
 assert x['country_id'] in item['jurisdiction_ids'] and x['display_code']==item['code']
 assert not x['legal_tender_verified'] and not item['legal_adoption_verified'] and item['initial_exchange_rate'] is None
assert sorted(i for x in cur for i in x['jurisdiction_ids'])==sorted(x['country_id'] for x in countries)
for z in u:
 m=set(z['members']);seen={z['members'][0]}
 while True:
  old=seen.copy()
  for x,y in a['land_adjacencies']:
   if x in m and y in m and (x in seen or y in seen):seen.update((x,y))
  if old==seen:break
 assert seen==m
fx=json.load(open(P/'ledger-fixture-results.json'));assert fx['test_count']==11 and fx['initial_currency_totals']==fx['final_currency_totals']
val=dict(**v['validation'],ledger_fixtures=fx['test_count'],ledger_totals_preserved=True,technology_correction="2020s-like contemporary baseline; limited specialist/pilot advanced uses",implementation_verified=False)
(P/'validation.json').write_text(json.dumps(val,indent=2)+'\n')
print(val)
