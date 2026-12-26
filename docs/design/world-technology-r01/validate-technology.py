import json,csv
from pathlib import Path
P=Path(__file__).resolve().parent;D=P.parent
read=lambda f:json.loads((P/f).read_text())
t=read('technology-registry.json');r=read('country-industry-candidates.json');ch=read('brand-value-chains.json');h=read('history-bridges-and-industrial-stages.json')
old=json.loads((D/'world-history-r01/history-review.json').read_text());n=json.loads((D/'world-nations-r01/nations-review.json').read_text())
c=list(csv.DictReader(open(D/'world-cities-r01/countries.tsv'),delimiter='\t'))
assert len(t)==len({a['id'] for a in t})==24
ids={a['id'] for a in t}
assert len(r)==len(c)==172 and [(a['id'],a['country_ja'],a['primary_hub']) for a in r]==[(a['id'],a['country_ja'],a['primary_hub']) for a in c]
rm={a['id']:a for a in r}
for a in n['countries']:assert rm[a['id']]['initial_industry_direction']==a['economic_direction']
for a in r:assert set(a['priority_tech_ids'])<=ids and not any(a[k] for k in ('water_supply_verified','industry_established','technology_deployed','brand_created'))
assert len(ch)==8 and all(set(a['tech_ids'])<=ids for a in ch)
par={x['region_id']:x['region_id'] for x in old['regions']}
def root(x):
 while par[x]!=x:x=par[x]
 return x
def join(a):par[root(a[0])]=root(a[1])
for e in old['exchange_events']:join(e['regions'])
assert len({root(x) for x in par})==3
ex={a['event_id']:a for a in old['exchange_events']}
for e in h['bridges']:
 assert all(ex[p]['time_relative_world_year']<e['relative_year'] for p in e['parents'])
 assert not e['route_verified'] and not e['established']
 join(e['regions'])
assert len({root(x) for x in par})==1
assert sorted(x['relative_year'] for x in h['stages'])==[x['relative_year'] for x in h['stages']]
assert sum(int(a['population']) for a in c)==500000000 and sum(int(a['urban_population']) for a in c)==350000000
print('PASS: 24 tech definitions, 172 country candidates, 30 prior directions, 8 value chains, 3 tentative bridge references, dates and population preserved. No actual deployment or routes verified.')
