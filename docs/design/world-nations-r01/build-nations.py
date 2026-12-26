#!/usr/bin/env python3
"""WORLD69 authored fictional country prototypes on fixed R04 land. No actual borders/population."""
from pathlib import Path
import csv,json,hashlib
import numpy as np
from scipy import ndimage as ndi
P=Path(__file__).resolve().parent;D=P.parent
r=np.load(D/'world-resources-r01/resources-candidate.npz');e=np.load(D/'world-water-terrain-r01/elevation-candidate.npz')
source=D/'world-civilization-r01/civilization-review.json';hist=D/'world-history-r01/history-review.json';cal=D/'world-calendar-r01/calendar-review.json'
cv={n['id']:n for n in json.loads(source.read_text())['nodes']};H=json.loads(hist.read_text());C=json.loads(cal.read_text())
L=r['landmask'];M=r['mainland_reporting'];Hn,W=L.shape;assert np.array_equal(L,e['landmask'])
lat=np.degrees(np.arcsin(1-2*(np.arange(Hn)+.5)/Hn));lon=(np.arange(W)+.5)*360/W-180;cc,_=ndi.label(L)
rows=list(csv.DictReader(open(P/'nation-prototypes.tsv'),delimiter='\t'));families=list(csv.DictReader(open(P/'language-families.tsv'),delimiter='\t'))
family_by_lang={}
for f in families:
 f['language_ids']=f['language_ids'].split(',')
 for z in f['language_ids']:
  assert z not in family_by_lang;family_by_lang[z]=f['id']
ee={e['event_id']:e for e in H['events']};hcc={e['event_id']:e for e in C['historical_year_conversions']}
hsh=lambda a:hashlib.sha256(a.tobytes()).hexdigest()
valid=L&r['terrain_eligible'].astype(bool)&~r['seasonal_water_risk'].astype(bool)
out=[]
for n in rows:
 x,y=float(n['anchor_lon']),float(n['anchor_lat']);m=int(n['main'])
 v=np.flatnonzero(valid&(M==m));yy,xx=np.divmod(v,W)
 dd=2*1250*np.arcsin(np.sqrt(np.clip(np.sin(np.radians((lat[yy]-y)/2))**2+np.cos(np.radians(lat[yy]))*np.cos(np.radians(y))*np.sin(np.radians((lon[xx]-x)/2))**2,0,1)))
 i=int(np.argmin(dd));j,k=int(yy[i]),int(xx[i]);assert dd[i]<35,(n['id'],dd[i]);size=int((cc==cc[j,k]).sum())
 if m==0:assert size>=100
 l=n['primary_language'];others=n['contact_language_ids'].split(',');cs=n['history_context'].split(',')
 assert l in family_by_lang and all(z in family_by_lang and z!=l for z in others) and all(q in cv for q in cs)
 links=[]
 for c in cs:
  event_ids=[c+'-E'+str(i) for i in range(1,5)];assert all(z in ee for z in event_ids)
  links.append(dict(region_id=c,relation=n['relation'],event_ids=event_ids,calendar_year_candidates=[hcc[z]['calendar_year'] for z in event_ids]))
 entry=dict(id=n['id'],region=n['region'],name_ja=n['name_ja'],name_en=n['name_en'],motif=n['motif'],anchor_requested=[x,y],anchor_lon_lat=[float(lon[k]),float(lat[j])],anchor_distance_km=round(float(dd[i]),3),cell_id=int(v[i]),mainland_reporting=m,component_cells=size,source_height_m=int(e['height_m'][j,k]),primary_language_candidate_id=l,primary_language_candidate=n['local_standard'],family_candidate_id=family_by_lang[l],other_language_contact_candidates=others,history_links=links,local_predecessors_to_design=n['relation']=='context',political_direction=n['political_direction'],economic_direction=n['economic_direction'],cultural_direction=n['cultural_direction'],country_status='prototype; territory, capital, population, legal status and history not adopted')
 out.append(entry)
assert len(out)==30 and len({n['id'] for n in out})==30 and len({n['name_ja'] for n in out})==30 and len({n['name_en'] for n in out})==30 and len({n['cell_id'] for n in out})==30
assert len(families)==19 and {v['region_id'] for n in out for v in n['history_links']}==set(cv)
assert len([n for n in out if n['mainland_reporting']==0])==4
report=dict(status='30 country-name and regional prototypes, NOT country count or accepted borders, governments, populations, capitals or real cultures',source_commit='e6a9abf917313af095d0b2de54364d4fcc8e46a7',source_hashes={'land':hsh(L),'mainland_reporting':hsh(M),'civilization':hashlib.sha256(source.read_bytes()).hexdigest(),'history':hashlib.sha256(hist.read_bytes()).hexdigest(),'calendar':hashlib.sha256(cal.read_bytes()).hexdigest()},world_country_count_target=[150,200],major_powers='multi-polar; exact influence, economy and population undecided',families=families,countries=out,do_not_use_as_borders=True,language_or_culture_not_sole_national_identity=True)
(P/'nations-review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print('country prototypes',len(out),'families',len(families),'existing historical regions covered',len(cv),'new local predecessor bundles',sum(n['local_predecessors_to_design'] for n in out))
for n in out:print(n['id'],n['name_ja'],[round(x,2) for x in n['anchor_lon_lat']],n['anchor_distance_km'],n['family_candidate_id'])
