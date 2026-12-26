import json,csv,collections
from pathlib import Path
P=Path(__file__).resolve().parent;D=P.parent
read=lambda p:json.loads(p.read_text())
n=read(P/'organization-candidates.json'); offers=read(P/'minashiro-offer-candidates.json'); links=read(P/'supply-relationship-candidates.json');spec=read(P/'product-spec-candidates.json');r=read(P/'review.json')
country=list(csv.DictReader(open(D/'world-cities-r01/countries.tsv'),delimiter='\t'))
hubs={x['hub_id']:x['country_id'] for x in csv.DictReader(open(D/'world-cities-r01/urban-centers.tsv'),delimiter='\t')}
price={x['id']:x for x in read(D/'world-living-costs-r01/prices.json')}
tech={x['id'] for x in read(D/'world-technology-r01/technology-registry.json')}
chain={x['id'] for x in read(D/'world-technology-r01/brand-value-chains.json')}|{f'S{i:02}' for i in range(1,9)}
ids={x['id'] for x in n};brand={x['brand_id'] for x in n};assert len(n)==len(ids)==len(brand)==224
for k in ('org_ja','org_en','brand_ja','brand_en'):assert len({x[k].casefold() for x in n})==224,k
g=[x for x in n if x['id'].startswith('G')];d=[x for x in n if x['id'].startswith('D-')];l=[x for x in n if x['id'].startswith('L')]
assert len(g)==32 and len(d)==172 and len(l)==20
assert sorted(x['country_id'] for x in d)==sorted(x['id'] for x in country)
assert all(hubs[x['city_id']]==x['country_id'] and x['chain_id'] in chain for x in n)
assert all(not any(x[k] for k in ('registered','actual_facility_verified','market_available','brand_design_approved')) for x in n)
assert all(set(x['tech_ids'])<=tech for x in g)
assert all(x['market_investigation_country_ids'] and set(x['market_investigation_country_ids'])<={x['id'] for x in country} for x in g)
assert all(v==3 for k,v in collections.Counter(x['chain_id'] for x in g if x['chain_id'].startswith('B')).items())
assert len(offers)==len(price)==36 and {x['price_item_id'] for x in offers}==set(price)
for x in offers:
 v=price[x['price_item_id']];assert x['price_MNR']==v['price_MNR'] and x['unit']==v['unit']
 assert x['seller_or_provider_id'] in ids and (x['producer_or_provider_id'] is None or x['producer_or_provider_id'] in ids)
 assert x['stock'] is None and not x['availability'] and not x['physical_product_approved']
assert len(links)==28 and all(x['upstream'] in ids and x['downstream'] in ids and x['upstream']!=x['downstream'] and not x['contracted'] for x in links)
assert len(spec)==6 and {x['offer_id'] for x in spec}<={x['id'] for x in offers}
v=dict(status='design registry/reference integrity only',organizations=len(n),brand_ids_unique=True,internal_org_and_brand_name_duplicates=0,international_candidates=len(g),all_country_origin_seeds=len(d),local_minashiro_candidates=len(l),candidate_locations_in_country=True,price_offer_refs=len(offers),price_values_preserved=True,supplier_relationships=len(links),sample_physical_spec_refs=len(spec),actual_commercial_or_trademark_clearance=False,actual_supply_or_business_verified=False,game_implementation_verified=False)
(P/'validation.json').write_text(json.dumps(v,indent=2)+'\n')
print(v)
