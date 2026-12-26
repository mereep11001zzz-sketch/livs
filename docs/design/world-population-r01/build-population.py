#!/usr/bin/env python3
"""LIVS WORLD72: provisional spatial population allocation, no real population input."""
from pathlib import Path
import numpy as np, json, csv, hashlib
from scipy.ndimage import uniform_filter
P=Path(__file__).resolve().parent; D=P.parent
TOTAL=500_000_000; R=1250; A=4*np.pi*R**2/(1500*3000)
atlas=np.load(D/'world-minashiro-r01/effective-atlas-candidate.npz')['territorial_index']
H,W=atlas.shape
old=np.load(D/'world-borders-r01/atlas-candidate.npz')['territorial_index']
info=json.load(open(D/'world-borders-r01/atlas-review.json')); labels=info['id_grid_index']
assert len(labels)==175 and labels[8]=='N08'
valid=(atlas>=1)&(atlas<=172)
base=np.load(D/'world-resources-r01/resources-candidate.npz')
patch=np.load(D/'world-minashiro-r01/nature-patch.npz')
y0,y1,x0,x1=patch['crop']; crop=(slice(y0,y1),slice(x0,x1))
new=patch['island_mask']; rem=(old[crop]==8)&~new
def field(k):
    a=base[k].copy(); b=a[crop]; b[rem]=0
    b[new]=patch[k][new]
    return a.astype(bool)
rain=field('rainfed'); irr=field('irrigation_context'); forest=field('forest_potential')
graze=field('grazing_potential'); coast=field('coast_near'); river=field('drainage_near'); lake=field('waterbody_near'); farm=field('agricultural_settlement_context')
hyd=base['water_overlay'].copy();hyd[crop]=patch['water_overlay']
eligible=base['terrain_eligible'].astype(bool);eligible[crop][rem]=False;eligible[crop][new]=patch['water_overlay'][new]!=2
usable=valid&eligible&(hyd!=2)
height=np.load(D/'world-water-terrain-r01/elevation-candidate.npz')['height_m'].copy()
ip=np.load(D/'world-minashiro-r01/island-patch.npz');height[crop][new]=ip['height_m'][new]
prospect=field('prospect_bits')
# Thermal comfort and elevation penalize remote cold/high terrain independently of settlement asset.
T=np.load(D/'world-climate-fronts-r01/balanced/climate-candidate.npz')['temperature'].mean(0).repeat(5,0).repeat(5,1)
T[crop][new]=patch['temperature_seasonal_C'].mean(0)[new]
temp=np.exp(-((T-17)/20)**2)
alt=np.exp(-np.maximum(height-1000,0)/1600)
water=river|lake
flood=np.isin(hyd,[3,4,5])
# Local water adjacency alone does not denote safe/proven supply. No mine output or real national demographics.
rural=(0.012+1.2*rain+0.36*irr+0.18*graze+0.12*forest)*(0.35+0.65*temp)*alt
rural*=np.where(flood,.25,1)
# Town opportunity is a local neighborhood score, not a city count/urban population share.
town=(.05+.85*farm+.5*(coast&water)+.25*coast+.45*river+.12*(prospect&water))*(.25+.75*temp)*alt
town*=np.where(flood,.2,1)
town*=usable
town=town*(.25+1.5*uniform_filter(town.astype(np.float32),size=11,mode=('nearest','wrap')))
nations=json.load(open(D/'world-nations-r01/nations-review.json'))['countries']
origins=json.load(open(D/'world-civilization-r01/civilization-review.json'))['nodes']
iy,ix=np.nonzero(usable)
lon=(ix+.5)*360/W-180; lat=np.degrees(np.arcsin(1-2*(iy+.5)/H))
def dist(lon0,lat0):
    la=np.radians(lat);lo=np.radians(lon)
    p=np.radians(lat0);l=np.radians(lon0)
    return 2*R*np.arcsin(np.sqrt(np.clip(np.sin((la-p)/2)**2+np.cos(la)*np.cos(p)*np.sin((lo-l)/2)**2,0,1)))
hist=np.zeros(len(iy)); anch=np.zeros_like(hist)
for o in origins: hist=np.maximum(hist,np.exp(-dist(*o['lon_lat'])/150))
for o in nations: anch=np.maximum(anch,np.exp(-dist(*o['anchor_lon_lat'])/75))
base_w=rural[iy,ix]; town_w=town[iy,ix]
def weights(townscale,histscale):
    return (base_w+townscale*town_w)*(1+histscale*(.8*hist+.2*anch))
def allocation(w):
    exact=w/w.sum()*TOTAL
    vals=np.floor(exact).astype(np.int64); diff=TOTAL-int(vals.sum())
    order=np.argsort(-(exact-vals),kind='stable')
    vals[order[:diff]]+=1
    grid=np.zeros(atlas.shape,np.int32);grid[iy,ix]=vals
    return grid
p=allocation(weights(1.8,1.4)); low=allocation(weights(.8,.6)); high=allocation(weights(3.2,2.1))
def sums(g):return np.bincount(atlas.ravel(),weights=g.ravel(),minlength=len(labels)).astype(np.int64)
s,sl,sh=map(sums,(p,low,high))
names={n['id']:n['name_ja'] for n in nations}
territories=[]
for j,id in enumerate(labels[1:173],1):
    m=atlas==j; v=m&usable; count=int(m.sum()); pop=int(s[j])
    candidate=v&(water|coast)&(town>0)
    if not candidate.any(): candidate=v
    cell=None
    if candidate.any():
        cells=np.flatnonzero(candidate); sel=int(cells[np.argmax(p.ravel()[cells])]); y,x=divmod(sel,W)
        cell=dict(cell_id=sel,lon_lat=[round((x+.5)*360/W-180,5),round(float(np.degrees(np.arcsin(1-2*(y+.5)/H))),5)],coast_context=bool(coast[y,x]),river_or_lake_context=bool(water[y,x]),rainfed_context=bool(rain[y,x]),local_population_cell=int(p[y,x]),city_status='site candidate only; not city population or capital')
    territories.append(dict(id=id,name_ja=names.get(id),land_cells=count,land_km2=round(count*A,3),population=pop,density_per_km2=round(pop/(count*A),3),sensitivity_low=int(sl[j]),sensitivity_high=int(sh[j]),usable_cells=int(v.sum()),rainfed_cells=int((m&rain).sum()),water_context_cells=int((m&water).sum()),coastal_context_cells=int((m&coast).sum()),settlement_anchor=cell))
out=dict(status='initial population design candidate; not population simulation, food/water capacity, legal demography, or city population',total=TOTAL,territory_count=172,cell_area_km2=A,territories=territories,source_atlas_sha256=hashlib.sha256(atlas.tobytes()).hexdigest(),population_grid_sha256=hashlib.sha256(p.tobytes()).hexdigest(),excluded_population=int(p[~valid].sum()),unusable_population=int(p[~usable].sum()),total_low=int(low.sum()),total_high=int(high.sum()),candidate_population_0_cells=int(((p==0)&valid).sum()),population_territory_min=int(s[1:173].min()),density_max=float(p.max()/A),settlement_anchor_count=sum(t['settlement_anchor'] is not None for t in territories),settlement_anchor_with_water_context_count=sum(t['settlement_anchor'] is not None and t['settlement_anchor']['river_or_lake_context'] for t in territories),territory_no_population=[t['id'] for t in territories if t['population']==0],sensitivity_note='low/high are alternative weight recipes, not confidence intervals',real_population_imported=False,urban_fraction_fixed=False)
np.savez_compressed(P/'population-candidate.npz',population=p,lower_urban_history_emphasis=low,higher_urban_history_emphasis=high)
(P/'population-review.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
with (P/'country-populations.tsv').open('w') as f:
    cols=['id','name_ja','land_km2','population','density_per_km2','sensitivity_low','sensitivity_high','usable_cells','rainfed_cells','water_context_cells','coastal_context_cells']
    wr=csv.DictWriter(f,fieldnames=cols,delimiter='\t',extrasaction='ignore');wr.writeheader();wr.writerows(territories)
print({k:v for k,v in out.items() if k!='territories'});print('top',[(t['id'],t['name_ja'],t['population'],t['density_per_km2']) for t in sorted(territories,key=lambda t:-t['population'])[:12]]);print('small',[(t['id'],t['population'],t['land_cells'],t['usable_cells']) for t in sorted(territories,key=lambda t:t['population'])[:10]])
assert p.sum()==low.sum()==high.sum()==TOTAL and p[~usable].sum()==0 and len(territories)==172 and sum(t['population'] for t in territories)==TOTAL
