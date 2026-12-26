from pathlib import Path
from collections import defaultdict
import csv,json,math,numpy as np
P=Path(__file__).resolve().parent;R=P.parent
read=lambda f:list(csv.DictReader(open(P/f)))
s=read('corridor-screen.csv');paths=defaultdict(list)
for x in read('corridor-paths.csv'):paths[x['route_id']].append(x)
a=np.load(R/'w121-recovered/ecology-source/territorial-allocation-candidate.npz')['territorial_index_candidate'];H,W=a.shape
z=np.fromfile(R/'w121-recovered/terrain-base/Hstrict-z.bin','i2').reshape(H,W)
land=np.fromfile(R/'w121-recovered/terrain-base/Hstrict-land.bin','u1').reshape(H,W).astype(bool)
ct=list(csv.DictReader(open(R/'w132-country/country-177-water-demand-and-conditions.csv')));ids={int(c['stable_grid_index']):c['country_id'] for c in ct};code={v:k for k,v in ids.items()}
checks=[]
def ck(name,cond): assert cond,name;checks.append(name)
def allowed(y,x):return land[y,x] and int(a[y,x]) in ids
ck('detached 697',int((a>179).sum())==697)
ck('detached disallowed',all(not allowed(y,x) for y,x in zip(*np.where(a>179))))
lat=np.arcsin(1-2*(np.arange(H)+.5)/H)
for row in s:
 rr=paths[row['route_id']]
 ck(row['route_id']+' presence',bool(rr)==bool(row['nearest_hub']))
 if not rr:continue
 pp=[(int(x['row']),int(x['col'])) for x in rr];length=0;grades=[];crossings=0
 ck(row['route_id']+' start country',a[pp[0]]==code[row['country_id']])
 ck(row['route_id']+' end country',a[pp[-1]]==code[row['nearest_hub_country']])
 ck(row['route_id']+' unique cells',len(set(pp))==len(pp))
 for idx,((y,x),rec) in enumerate(zip(pp,rr)):
  ck(row['route_id']+' cell '+str(idx),allowed(y,x) and int(rec['cell_id'])==y*W+x and rec['country_id']==ids[int(a[y,x])] and int(rec['height_m'])==z[y,x])
 for (y,x),(yy,xx) in zip(pp,pp[1:]):
  ck(row['route_id']+' adjacency',abs(y-yy)+abs(x-xx)==1)
  d=2*1250*math.asin(math.cos(lat[y])*math.sin(math.pi/W)) if x!=xx else 1250*abs(lat[y]-lat[yy])
  length+=d;grades.append(abs(int(z[y,x])-int(z[yy,xx]))/(d*10));crossings+=int(a[y,x]!=a[yy,xx])
 ck(row['route_id']+' distance',abs(length-float(row['distance_km']))<=.000501)
 ck(row['route_id']+' grade',max(grades,default=0)<=int(row['threshold_pct'])+1e-8)
 ck(row['route_id']+' crossing count',crossings==int(row['country_crossings']))
 for y,x in pp:assert int(a[y,x])<=179
for x in read('housing-land-sensitivity.csv'):
 c=next(r for r in ct if r['country_id']==x['country_id'])
 ck('land sum',abs(sum(float(x[k]) for k in ['housing_fraction','food_fraction','industry_fraction','protected_fraction'])-1)<1e-8)
 ck('population conserved',int(x['urban_placed'])+int(x['rural_placed'])+int(x['unplaced'])==int(c['migration_candidate_total']))
 ck('capacity unknown',not x['actual_capacity'])
for x in read('imports-throughput.csv'):
 ck('throughput arithmetic',int(x['required_delivery_count'])==math.ceil(int(x['meal_equivalent_daily'])/int(x['nominal_equivalents_per_delivery'])) and not x['actual_inbound_capacity'])
out={'checks_passed':len(checks),'failed':0,'scope':'design numeric and path validation; not road or actual settlement capacity','checks':checks}
(P/'validation.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(len(checks))
