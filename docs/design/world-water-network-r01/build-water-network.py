#!/usr/bin/env python3
"""WORLD59: selected candidate channels and 4-season catchment water budgets.
R04 mask and WORLD52 routing unchanged. No river widths, actual lake levels, or flow rates asserted.
"""
import json, math, hashlib
from pathlib import Path
import numpy as np
from scipy import ndimage
P=Path(__file__).resolve().parent;D=P.parent;R=1250.
Z=np.load(D/'world-elevation-r01/elevation-candidate.npz');WAT=np.load(D/'world-watersheds-r01/watershed-candidate.npz')
r0=json.load(open(D/'world-watersheds-r01/watershed-review.json'))
z=Z['height_m'];land=Z['landmask'];sea=Z['oceanmask'];lake=~(land|sea)
H,W=z.shape;N=H*W;area=4*np.pi*R**2/N
to=WAT['next_cell'].ravel();out=WAT['outlet_id'].ravel();ac=WAT['accum_cells'].ravel();fill=WAT['diagnostic_spill_m'].ravel();raw=z.ravel()
for k,a in [('next_cell',to),('outlet_id',out),('accum_cells',ac),('diagnostic_spill_m',fill)]:
    assert hashlib.sha256(a.tobytes()).hexdigest()==r0['grid_output_hashes'][k]
assert hashlib.sha256(z.tobytes()).hexdigest()==r0['elevation_grid_sha256']
lon=(np.arange(W)+.5)*360/W-180;lat=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H))
def coord(i):y,x=divmod(int(i),W);return [float(lon[x]),float(lat[y])]
def ix(lo,la):return min(H-1,max(0,int((1-np.sin(np.radians(la)))*H/2)))*W+int((lo+180)*W/360)%W
def dist(a,b):
    x,y=np.radians(a);u,v=np.radians(b)
    return float(2*R*np.arcsin(np.sqrt(np.clip(np.sin((y-v)/2)**2+np.cos(y)*np.cos(v)*np.sin((x-u)/2)**2,0,1))))
def wrap_labels(mask):
    lab,n=ndimage.label(mask);parent=np.arange(n+1,dtype=np.int32)
    def root(x):
        while x!=parent[x]:x=parent[x]
        return x
    for a,b in zip(lab[:,0],lab[:,-1]):
        if a and b:parent[root(a)]=root(b)
    return np.array([root(i) for i in range(n+1)],np.int32)[lab]
labels=wrap_labels(land).ravel()
centers=[(87,45.29),(20.52,51.26),(7.8,6.51),(-100.44,46.05),(-56.64,-10.99),(88.32,-28.51),(-6,-85.815)]
main=[int(labels[ix(*x)]) for x in centers];assert main[0]==main[1] and len(set(main))==6
def region(i):
    lo,la=coord(i);k=int(labels[i])
    if k==main[0]:return 'C1' if lo>=42 else 'C2' # display grouping only, not a boundary
    if k in main:return 'C'+str(main.index(k)+1)
    return 'C'+str(min(range(7),key=lambda j:dist((lo,la),centers[j]))+1)
ids=np.flatnonzero(land.ravel());K,counts=np.unique(out[ids],return_counts=True);cnt=dict(zip(map(int,K),map(int,counts)))
S=np.load(P/'seasonal-water.npz');f=S['land_fraction'];cl=np.load(D/'world-climate-fronts-r01/balanced/climate-candidate.npz');assert np.array_equal(f,cl['land_fraction'])
assert np.allclose(S['runoff'].sum(0)/np.maximum(f,1e-12),cl['runoff_land_mm'],atol=1e-9,rtol=0)
# Shared equal-area climate cell values projected to exact original land cells. Unit km^3 = mm*km²/1e6.
ci=(ids//W//5)*(W//5)+(ids%W//5);den=f.ravel()[ci];assert np.all(den>0)
inv=np.searchsorted(K,out[ids]);assert np.array_equal(K[inv],out[ids])
keys=('land_P','land_E','runoff','snowfall','melt','net_storage')
totals={}
for k in keys:
    v=np.stack([np.bincount(inv,weights=x.ravel()[ci]/den*area/1e6,minlength=len(K)) for x in S[k]])
    assert np.allclose(v.sum(1),S[k].sum((1,2))*25*area/1e6,atol=1e-9,rtol=1e-12)
    totals[k]=v
assert np.allclose(totals['land_P']-totals['land_E']-totals['runoff'],totals['net_storage'],atol=1e-9,rtol=0)
pos={int(k):i for i,k in enumerate(K)}
def budget(k):
    i=pos[int(k)];return {key:[float(x) for x in a[:,i]] for key,a in totals.items()}
def neighbors(i):
    y,x=divmod(int(i),W)
    for yy in (y-1,y,y+1):
        if 0<=yy<H:
            for xx in (x-1,x,x+1):
                j=yy*W+xx%W
                if j!=i:yield j
def route(i):
    # Start at terminal and walk into the largest upstream catchment at each confluence.
    path=[int(i)]
    while True:
        upstream=[j for j in neighbors(i) if to[j]==i]
        if not upstream:break
        i=max(upstream,key=lambda j:(int(ac[j]),int(raw[j]),-j));path.append(int(i))
    path=path[::-1];assert len(set(path))==len(path) and all(to[a]==b for a,b in zip(path,path[1:]))
    assert np.all(fill[path[:-1]]>=fill[path[1:]])
    return path
def channel(k,terminal,kind,group):
    p=route(terminal);assert all(out[i]==k for i in p)
    b=budget(k)
    return {'outlet_id':int(k),'continent_group':group,'terminal_kind':kind,'source_cell':p[0],'terminal_cell':p[-1],'source_lon_lat':coord(p[0]),'source_m':int(raw[p[0]]),'terminal_lon_lat':coord(p[-1]),'terminal_m':int(raw[p[-1]]),'catchment_area_km2':cnt[k]*area,'mainstem_length_km':sum(dist(coord(a),coord(b)) for a,b in zip(p,p[1:])),'raw_uphill_segments':sum(int(raw[b])>int(raw[a]) for a,b in zip(p,p[1:])),'mainstem_cell_ids':p,'annual_runoff_potential_km3':sum(b['runoff']),'seasonal_land_water_km3':b}
seakeys=[int(k) for k in K if k<=N and cnt[int(k)]*area>=5000]
by={f'C{i}':[] for i in range(1,8)}
for k in seakeys:by[region(k-1)].append(k)
# Keep major catchments plus geographic spread, and highest-runoff representatives.
# At least 5,000 km², not intended as a universal definition of river.
chosen={}
for group,ks in by.items():
    pick=[]
    def add(k):
        if k is not None and k not in pick:pick.append(k)
    for k in sorted(ks,key=lambda k:cnt[k],reverse=True)[:3]:add(k)
    for k in sorted(ks,key=lambda k:sum(totals['runoff'][:,pos[k]]),reverse=True)[:2]:add(k)
    if group=='C1':
        for x in r0['G01_south_candidates'][:3]:add(x['outlet_id'])
    # Geographic coverage: furthest separated mouth from selected set, largest basin in tie.
    if ks and pick:
        other=[k for k in ks if k not in pick]
        if other:add(max(other,key=lambda k:(min(dist(coord(k-1),coord(j-1)) for j in pick),cnt[k])))
    chosen[group]=pick
channels=[]
for g,ks in chosen.items():
    for j,k in enumerate(ks,1):
        ch=channel(k,k-1,'ice-bedrock drainage diagnostic' if g=='C7' else 'sea-edge diagnostic',g);ch['id']=f'{g}-'+('I' if g=='C7' else 'R')+f'{j:02d}';channels.append(ch)
# Existing inland-water masks, including connected components not yet confirmed as lake vs inland sea.
ll=wrap_labels(lake).ravel();lk,lc=np.unique(ll[ll>0],return_counts=True)
lake_rows=[]
for k,n in sorted(zip(lk,lc),key=lambda q:-q[1]):
    cells=np.flatnonzero(ll==k);yy=cells//W;xx=cells%W
    ang=np.radians(lon[xx]);lo=float(np.degrees(np.arctan2(np.sin(ang).mean(),np.cos(ang).mean())));la=float(lat[yy].mean())
    o=N+int(k);term=np.flatnonzero((to<0)&(out==o))
    b=budget(o) if o in pos else {key:[0.]*4 for key in keys}
    item={'water_component_id':int(k),'terminal_id':o,'area_km2':int(n)*area,'center_lon_lat':[lo,la],'catchment_area_km2':cnt.get(o,0)*area,'terminal_land_cells':len(term),'seasonal_land_input_potential_km3':b['runoff'],'annual_land_input_potential_km3':sum(b['runoff']),'status':'R04 inland-water mask; level, salinity, outflow, lake water budget unknown'}
    if len(term):
        q=int(term[np.argmax(ac[term])]);item['main_inlet']=channel(o,q,'inland-water shoreline',region(q))
        # Budget in main_inlet is whole component catchment, not only the main inlet.
        item['main_inlet']['budget_scope']='all land draining to same water component'
    lake_rows.append(item)
# All previously identified storage depressions are candidates; heights are minimum-spill diagnostics, not actual water surfaces.
storage=[]
for d in r0['largest_storage_patches']:
    i=ix(*d['low_cell']);storage.append(dict(d,continent_group=region(i),terminal_id=int(out[i]),status='diagnostic potential storage, not confirmed lake or inundation'))
# Identify C3 eastern rift case without painting new water in R04. Use existing depression centers in G04 belt.
dep=np.where(land.ravel(),fill-raw,0).reshape(H,W);dl=wrap_labels(dep>0).ravel();dk,dn=np.unique(dl[dl>0],return_counts=True)
rift_points=json.load(open(D/'world-geography-structure-r01/zones.json'))['features'][3]['points']
rift=[]
for k,n in zip(dk,dn):
    if n*area<10:continue
    v=np.flatnonzero(dl==k);low=int(v[np.argmin(raw[v])])
    if region(low)!='C3':continue
    lo,la=coord(low)
    if not -28<=la<=28:continue
    # Belt interpolation along G04 (not geological mapping).
    pts=sorted(rift_points,key=lambda p:p[1]);x=np.interp(la,[p[1] for p in pts],[p[0] for p in pts])
    if dist((lo,la),(x,la))<=85:
        rift.append({'id':int(k),'area_km2':float(n*area),'low_cell':[lo,la],'low_m':int(raw[low]),'diagnostic_level_at_low_m':int(fill[low]),'max_raise_m':int(dep.ravel()[v].max()),'continent_group':'C3','terminal_id':int(out[low]),'status':'G04 candidate depression only'})
rift.sort(key=lambda x:x['area_km2'],reverse=True)
for x in rift[:3]:
    if x['id'] not in [v['id'] for v in storage]:storage.append(x)
# Independent exact 17-region seasonal rainfall comparison from saved WORLD58 source.
reg=json.load(open(D/'world-climate-fronts-r01/balanced/calibration-review.json'))['candidate']
seasonal_regions=[{'id':x['id'],'name':x['name'],'seasonal_P_mm':x['P_seasons_mm'],'annual_P_mm':x['values']['p'],'driest_interval_mm':x['values']['p_min']} for x in reg]
# Ensure every outlet's geometry/volume is represented once in aggregated ledgers; selected rivers are not exhaustive.
sea_total={k:[float(a[:,K<=N].sum(1)[j]) for j in range(4)] for k,a in totals.items()}
inland_total={k:[float(a[:,K>N].sum(1)[j]) for j in range(4)] for k,a in totals.items()}
audit={'status':'design candidate; geometry and seasonal potential, not actual flow, water levels, widths or navigability','source_W58_commit':'17b09b10132321cb02574300e15f07fc37031fcc','source_W52_hashes':r0['grid_output_hashes'],'grid':[W,H],'area_per_cell_km2':area,'selected_count_by_continent':{k:len(v) for k,v in chosen.items()},'all_sea_outlets_ge_5000_count':len(seakeys),'all_land_outlet_count':len(K),'all_land_cells':len(ids),'inland_water_components':len(lake_rows),'sea_seasonal_budget_km3':sea_total,'inland_seasonal_budget_km3':inland_total,'season_order':['north spring','north summer','north autumn','north winter'],'region_group_rule':'largest land component labels; C1/C2 mouth split at 42E only for display, islands nearest reference center; not borders','channels':channels,'inland_water':lake_rows,'storage_candidates':storage,'rift_G04_candidate_count':len(rift),'seasonal_climate_regions':seasonal_regions}
(P/'water-network-review.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n')
print('selected',audit['selected_count_by_continent'],'water comps',len(lake_rows),'storage',len(storage),'G04',len(rift))
for x in channels:print(x['id'],x['outlet_id'],[round(v,1) for v in x['terminal_lon_lat']],round(x['catchment_area_km2']),round(x['mainstem_length_km']),round(x['annual_runoff_potential_km3'],2),[round(a,2) for a in x['seasonal_land_water_km3']['runoff']],x['raw_uphill_segments'])
