from pathlib import Path
import numpy as np,json,csv,hashlib,math,collections
D=Path(__file__).resolve().parent
load=lambda p:json.loads((D.parent/p).read_text())
def put(n,x):(D/n).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
G=load('world-governance-r01/country-governance-candidates.json')
F={r['country_id']:r for r in load('world-fiscal-r01/country-fiscal-candidates.json')}
J={r['country_id']:r for r in load('world-justice-r01/country-justice-candidates.json')}
E={r['country_id']:r for r in load('world-economy-r01/country-economic-candidates.json')}
B=load('world-brands-r01/organization-candidates.json')
C=load('world-currencies-r01/currency-unions.json')
atlas=load('world-borders-r01/atlas-review.json')
a=np.load(D.parent/'world-minashiro-r01/effective-atlas-candidate.npz')['territorial_index']
m=np.load(D.parent/'world-resources-r01/resources-candidate.npz')['mainland_reporting']
idx={v:i for i,v in enumerate(atlas['id_grid_index'])}
Gmap={g['country_id']:g for g in G}
def dist(x,y):
 lon1,lat1,lon2,lat2=map(math.radians,[*x,*y])
 v=math.sin(lat1)*math.sin(lat2)+math.cos(lat1)*math.cos(lat2)*math.cos(lon1-lon2)
 return 1250*math.acos(max(-1,min(1,v)))
regions={};reasons={};counts={}
for g in G:
 cid=g['country_id']; c=np.bincount(m[a==idx[cid]],minlength=8);c[0]=c[7]=0
 counts[cid]=[int(v) for v in c[1:7]]
 if c.sum()>0: regions[cid]=int(c.argmax());reasons[cid]='largest established mainland-grid overlap (geographical invitation only)'
mainland_ids=tuple(sorted(regions))
for g in G:
 cid=g['country_id']
 if cid in regions:continue
 if cid=='N08': regions[cid]=1;reasons[cid]='previous C1 east archipelago direction';continue
 nearest=min(mainland_ids,key=lambda other:(dist(g['government_seat_coord'],Gmap[other]['government_seat_coord']),other))
 regions[cid]=regions[nearest];reasons[cid]='island proximity to '+nearest+'; geographic invitation only'
# Maintain six continental forum seeds; no political borders or culture inferred.
assert set(regions.values())==set(range(1,7))
global_orgs=[
 ('IO01','環界協議会','対話・国際合意・紛争の平和的調整'),
 ('IO02','国際通商・決済協議機構','貿易の共通枠・決済協力・相談'),
 ('IO03','広域保健・生活協力会','医療・公衆衛生・生活支援の協力'),
 ('IO04','環界学術交流機構','教育・研究・資格認定の協力'),
 ('IO05','気象・環境観測連合','気象・水・海洋・自然環境の情報連携'),
 ('IO06','交通通信標準会','交通・通信・相互運用性の基準協力'),
 ('IO07','国際救援・復旧協力機構','災害時の援助要請・資源・復旧連携')]
regional_names={1:'東方・中央大陸交流会',2:'西方大陸地域協議会',3:'南西大陸協力会',4:'北西大陸広域交流会',5:'南西海域・大陸協議会',6:'南東大陸・島嶼交流会'}
orgs=[dict(id=i,name_ja=n,scope='world',purpose=p,invitation_scope='all 172 countries',mandate='limited by charter and explicit consent',headquarters=None,staff=None,budget=None,legal_adoption=False) for i,n,p in global_orgs]
for i,n in regional_names.items():
 orgs.append(dict(id=f'RF{i:02}',name_ja=n,scope='regional',purpose='地域交通・経済・教育・環境の協議。個別条約で権限を明示。',invitation_scope=sorted(cid for cid,v in regions.items() if v==i),mandate='geographic invitation does not imply membership',headquarters=None,staff=None,budget=None,legal_adoption=False))
for c in C:
 orgs.append(dict(id='CO-'+c['id'],name_ja=c['name']+'共同通貨協議候補',scope='currency',purpose='WORLD75の共同通貨構成候補を維持',invitation_scope=c['members'],mandate='no automatic trade, mobility, visa, common budget or political union',currency=c['code'],headquarters=None,staff=None,budget=None,legal_adoption=False))
put('organization-candidates.json',orgs)
def interest(cid,orgid):
 n=int(hashlib.sha256(f'W84-R01:{cid}:{orgid}'.encode()).hexdigest()[:8],16)%10
 return 'participation_candidate' if n<7 else 'observer_candidate' if n<9 else 'open_invitation'
rows=[]
for g in G:
 cid=g['country_id'];i=regions[cid]
 # Invitation/interest placeholders; no signature, ratification, diplomatic ties or observed attitudes.
 global_interests={o[0]:('participation_candidate' if o[0]=='IO01' else interest(cid,o[0])) for o in global_orgs}
 if cid=='N08':global_interests['IO04']='participation_candidate'
 rows.append(dict(country_id=cid,country_ja=g['country_ja'],population=g['population'],urban_population=g['urban_population'],currency_code=E[cid]['currency_code'],government_seat_id=g['government_seat_id'],government_seat_coord=g['government_seat_coord'],geographic_forum=f'RF{i:02}',geographic_basis=reasons[cid],mainland_overlap_counts=counts[cid],global_interest_candidates=global_interests,regional_interest_candidate=interest(cid,f'RF{i:02}'),shared_currency_candidate_ids=[c['id'] for c in C if cid in c['members']],ratified_organization_ids=[],actual_relationship_verified=False,actual_route_verified=False))
put('country-international-candidates.json',rows)
with (D/'country-international-candidates.tsv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=['country_id','country_ja','population','currency_code','geographic_forum','geographic_basis','regional_interest_candidate']+[o[0] for o in global_orgs]+['shared_currency_candidate_ids'],delimiter='\t',extrasaction='ignore');w.writeheader()
 for r in rows:w.writerow({**r,**r['global_interest_candidates'],'shared_currency_candidate_ids':','.join(r['shared_currency_candidate_ids'])})
# Pair invitations derive from actual candidate geometry and prior brand market-investigation entries.
pairs={}
def add(a,b,reason,domain):
 if a==b or a not in Gmap or b not in Gmap:return
 key=tuple(sorted([a,b]));q=pairs.setdefault(key,dict(id='BI-'+key[0]+'-'+key[1],parties=list(key),basis=[],discussion_domains=[],status='discussion_candidate',signed=False,ratified=False,effective_date=None,route_verified=False,actual_relationship_verified=False))
 if reason not in q['basis']:q['basis'].append(reason)
 if domain not in q['discussion_domains']:q['discussion_domains'].append(domain)
# Match effective world, not stale shoreline. Recompute 4-neighbor including world seam.
links=set()
for x,y in [(a,np.roll(a,-1,axis=1)),(a[:-1],a[1:])]:
 mask=x!=y
 for u,v in np.unique(np.stack((np.minimum(x[mask],y[mask]),np.maximum(x[mask],y[mask])),axis=1),axis=0):
  n1,n2=atlas['id_grid_index'][u],atlas['id_grid_index'][v]
  if n1 in Gmap and n2 in Gmap:links.add(tuple(sorted((n1,n2))))
for n1,n2 in sorted(links):add(n1,n2,'effective atlas four-neighbor border (not an open crossing)','border_local_transport')
for b in B:
 if b['id'].startswith('G'):
  for dest in b.get('market_investigation_country_ids',[]):add(b['country_id'],dest,'WORLD78 market investigation '+b['id']+' (not contract)','trade')
for n1,n2,domain in [('N08','N07','education'),('N08','N06','trade'),('N08','N21','education'),('N08','N09','travel'),('N08','N30','climate_observation'),('N03','N16','health'),('N10','N21','academic_research'),('N26','N30','environment')]:
 add(n1,n2,'authored discussion example; no route or agreement confirmed',domain)
for c in C:
 # Shared currency group references multilateral organization, not implied bilateral treaties.
 for q in pairs.values():
  if set(q['parties'])<=set(c['members']):q.setdefault('related_currency_candidate_ids',[]).append(c['id'])
pairlist=sorted(pairs.values(),key=lambda q:q['id'])
assert len(rows)==len({r['country_id'] for r in rows})==172 and sum(r['population'] for r in rows)==500000000
assert sum(len(c['members']) for c in C)==40
assert len(pairlist)==len({q['id'] for q in pairlist}) and all(len(q['parties'])==2 and not q['ratified'] for q in pairlist)
put('bilateral-discussion-candidates.json',pairlist)
put('international-review.json',{'countries':172,'population':500000000,'world_organizations':7,'regional_forums':6,'currency_cooperation_candidates':6,'regional_counts':dict(collections.Counter(r['geographic_forum'] for r in rows)),'world_interest_counts':{i:dict(collections.Counter(r['global_interest_candidates'][i] for r in rows)) for i,_,_ in global_orgs},'effective_land_neighborhoods':len(links),'pair_discussions':len(pairlist),'discussion_domains':dict(collections.Counter(d for q in pairlist for d in q['discussion_domains'])),'minashiro':next(r for r in rows if r['country_id']=='N08'),'actual_treaties':0,'actual_memberships':0,'actual_routes':0,'basis_note':'geography and market investigation are proposals only, not history, relations, or sovereignty; interest placeholders seeded independently pending review'})
