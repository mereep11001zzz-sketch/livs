#!/usr/bin/env python3
"""WORLD73: exact urban/rural population budgets and candidate urban centers, not infrastructure."""
from pathlib import Path
import csv,json,numpy as np,hashlib
from scipy.ndimage import uniform_filter
P=Path(__file__).resolve().parent; D=P.parent
source=json.load(open(D/'world-population-r01/population-review.json'))
atlas=np.load(D/'world-minashiro-r01/effective-atlas-candidate.npz')['territorial_index']
pop=np.load(D/'world-population-r01/population-grid.npz')['population']
H,W=atlas.shape; R=1250; A=source['cell_area_km2']
assert hashlib.sha256(pop.tobytes()).hexdigest()==source['population_grid_sha256']
names=list(csv.DictReader(open(P/'names.tsv'),delimiter='\t')); assert len(names)==172
assert len(set(n['country_ja'] for n in names))==172 and len(set(n['primary_city_ja'] for n in names))==172
resources=np.load(D/'world-resources-r01/resources-candidate.npz');patch=np.load(D/'world-minashiro-r01/nature-patch.npz')
old=np.load(D/'world-borders-r01/atlas-candidate.npz')['territorial_index']
y0,y1,x0,x1=patch['crop']; crop=(slice(y0,y1),slice(x0,x1));new=patch['island_mask'];rem=(old[crop]==8)&~new
def field(k):
 a=resources[k].copy();a[crop][rem]=0;a[crop][new]=patch[k][new];return a.astype(bool)
coast=field('coast_near'); water=field('drainage_near')|field('waterbody_near')
rain=field('rainfed')
# Candidate urbanization tendency (not derived actual economic outcomes).
rows=source['territories']; total=np.array([t['population'] for t in rows],dtype=np.int64)
density=np.array([t['density_per_km2'] for t in rows])
waterfrac=np.array([t['water_context_cells']/t['land_cells'] for t in rows])
coastfrac=np.array([t['coastal_context_cells']/t['land_cells'] for t in rows])
ruralfrac=np.array([t['rainfed_cells']/t['land_cells'] for t in rows])
# Differences in population concentration/coastal and river opportunities; agriculture is not an exclusively rural activity.
score=.22*np.log10(1+density)+.7*coastfrac+.42*waterfrac-.25*ruralfrac+.11*np.log10(1+total/1e6)
def frac(offset):return .35+.57/(1+np.exp(-3*(score+offset)))
lo,hi=-10.,10.
for _ in range(100):
 mid=(lo+hi)/2
 if (frac(mid)*total).sum()<350_000_000:lo=mid
 else:hi=mid
f=frac((lo+hi)/2)
def integer_alloc(v,target):
 a=np.floor(v).astype(np.int64); diff=int(target-a.sum())
 assert 0<=diff<=len(a)
 a[np.argsort(-(v-a),kind='stable')[:diff]]+=1
 return a
urban=integer_alloc(f*total,350_000_000)
# Population-weighted local context, not capacity or established urban limits.
local=uniform_filter(pop.astype(np.float32),size=9,mode=('nearest','wrap'))
pot=np.log1p(pop)+.65*np.log1p(local)+.45*water+.25*coast
out=[]; city=[]; urban_grid=np.zeros(atlas.shape,np.int32)
# Country-by-country data; exclude zero population cells from city cores.
for j,(t,n,u) in enumerate(zip(rows,names,urban),1):
 assert n['id']==t['id']; assert t['name_ja'] is None or t['name_ja']==n['country_ja']
 cells=np.flatnonzero((atlas==j)&(pop>0)); y,x=np.divmod(cells,W); p=pop.ravel()[cells].astype(np.int64)
 lon=np.radians((x+.5)*360/W-180);lat=np.arcsin(1-2*(y+.5)/H)
 xyz=np.stack([np.cos(lat)*np.cos(lon),np.cos(lat)*np.sin(lon),np.sin(lat)],axis=1)
 # Split cell populations into urban/nonurban without exceeding original cell population;
 # dense, water- and coast-adjacent locations receive greater urban allocation.
 local_score=.35*np.log1p(p)+.28*water.ravel()[cells]+.18*coast.ravel()[cells]
 low,high=-25.,25.
 for _ in range(45):
  m=(low+high)/2
  v=p/(1+np.exp(-(local_score+m)))
  if v.sum()<u:low=m
  else:high=m
 v=p/(1+np.exp(-(local_score+(low+high)/2)))
 uv=integer_alloc(v,int(u));assert np.all(uv<=p) and uv.sum()==u
 urban_grid.ravel()[cells]=uv
 # Each hub is a proposed regional center, not a claim about actual cities/roads.
 # Preserve previous anchor unless no urban population there; no automatic capital designation.
 first=int(t['settlement_anchor']['cell_id'])
 assert atlas.ravel()[first]==j
 idx=int(np.searchsorted(cells,first))
 if idx>=len(cells) or cells[idx]!=first:idx=int(np.argmax(p))
 hubs=[idx]
 # Additional centers grow sublinearly with urban population. Small countries get one.
 K=int(np.clip(1+np.floor(np.sqrt(u/450_000)),1,12))
 K=min(K,len(cells))
 sep_km=min(32.,max(4.,np.sqrt(t['land_km2']/K)/4))
 chord=2*np.sin(sep_km/(2*R))
 def distances(z):return np.linalg.norm(xyz-xyz[z],axis=1)
 ds=distances(idx)
 for k in range(1,K):
  eligible=(ds>=chord)&(uv>0)
  if not eligible.any():break
  merit=np.log1p(uv)+.65*np.log1p(local.ravel()[cells])+1.1*np.minimum(ds/(chord+1e-9),5)+.8*water.ravel()[cells]+.3*coast.ravel()[cells]
  z=int(np.argmax(np.where(eligible,merit,-np.inf)))
  hubs.append(z);ds=np.minimum(ds,distances(z))
 # catchments are geometric assignment only; not travel or cross-water network.
 matrix=np.stack([distances(z) for z in hubs],axis=0)
 group=matrix.argmin(0)
 catch=np.bincount(group,weights=uv,minlength=len(hubs)).astype(np.int64)
 # Name the first proposed center; keep other site IDs stable until naming/role design.
 # Budget city cores vs other urban settlements within each catchment.
 core=[]
 for k,(z,b) in enumerate(zip(hubs,catch),1):
  # Small compact settlements may have one urban center; large ones retain distributed urban habitats.
  ratio=.80 if u<10000 else (.65 if k==1 else .52)
  c=int(round(b*ratio));c=min(int(b),max(0,c));core.append(c)
  pos=int(cells[z]);latd=float(np.degrees(lat[z]));lond=float(np.degrees(lon[z]))
  city.append(dict(country_id=t['id'],hub_id=f"{t['id']}-U{k:02d}",name_ja=n['primary_city_ja'] if k==1 else None,name_en=n['primary_city_en'] if k==1 else None,cell_id=pos,longitude=round(lond,6),latitude=round(latd,6),center_population=c,other_urban_in_catchment=int(b)-c,catchment_urban_total=int(b),river_or_lake_context=bool(water.ravel()[pos]),coastal_context=bool(coast.ravel()[pos]),rainfed_context=bool(rain.ravel()[pos]),primary=k==1,capital_adopted=False,water_supply_verified=False,road_or_port_verified=False))
 out.append(dict(**n,population=int(total[j-1]),urban_population=int(u),nonurban_population=int(total[j-1]-u),urban_percent=round(100*int(u)/int(total[j-1]),3),land_km2=t['land_km2'],hub_count=len(hubs),primary_hub=f"{t['id']}-U01",urban_center_population=sum(core),other_urban_population=int(u)-sum(core),reference_anchor_preserved=int(cells[hubs[0]])==first,settlement_status="candidate; name, institution, water, transport and supply pending"))
assert int(urban_grid.sum())==350_000_000 and np.all(urban_grid<=pop)
assert sum(r['nonurban_population'] for r in out)==150_000_000
assert sum(r['center_population']+r['other_urban_in_catchment'] for r in city)==350_000_000
# Report and reproducibility
def write_tsv(name,ls):
 with (P/name).open('w') as ff:
  wr=csv.DictWriter(ff,fieldnames=list(ls[0]),delimiter='\t');wr.writeheader();wr.writerows(ls)
write_tsv('countries.tsv',out);write_tsv('urban-centers.tsv',city)
np.savez_compressed(P/'urban-grid.npz',urban_population=urban_grid)
review=dict(status='world design candidate; no actual urban construction, capital approval or simulation',population=500_000_000,urban_population=int(urban.sum()),nonurban_population=int(total.sum()-urban.sum()),country_count=len(out),named_country_candidates=len(out),primary_center_names=len(out),hub_count=len(city),named_centers=len(out),other_center_ids=len(city)-len(out),urban_core_population=sum(c['center_population'] for c in city),other_urban_population=sum(c['other_urban_in_catchment'] for c in city),country_urban_min=min(r['urban_percent'] for r in out),country_urban_max=max(r['urban_percent'] for r in out),river_lake_near_hubs=sum(c['river_or_lake_context'] for c in city),previous_anchor_retained=sum(r['reference_anchor_preserved'] for r in out),source_population_grid_sha256=source['population_grid_sha256'],urban_grid_sha256=hashlib.sha256(urban_grid.tobytes()).hexdigest(),supply_verified=False,country_names_adopted=False,roads_verified=False,capital_adopted=False)
(P/'review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2)+'\n')
print(review)
print('largest hub populations:',[(c['country_id'],c['name_ja'],c['center_population']) for c in sorted(city,key=lambda a:-a['center_population'])[:10]])
print('minashiro',out[7], [c for c in city if c['country_id']=='N08'])
