"""Matched shallow cases: select by local rainfall regimes before water-level simulation."""
from pathlib import Path
import json
import numpy as np
from scipy import ndimage
P=Path(__file__).resolve().parent;D=P.parent;Q=D/'world-water-terrain-r01'
z=np.load(Q/'elevation-candidate.npz');w=np.load(Q/'routed/watershed-candidate.npz');cl=np.load(D/'world-climate-fronts-r01/balanced/climate-candidate.npz');s=np.load(D/'world-water-network-r01/seasonal-water.npz')
h=z['height_m'];f=w['diagnostic_spill_m'];land=z['landmask'];H,W=h.shape;area=4*np.pi*1250**2/h.size;lat=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H));lon=(np.arange(W)+.5)*360/W-180
lab,n=ndimage.label((f>h)&land);cnt=np.bincount(lab.ravel());md=ndimage.maximum(f-h,lab,index=np.arange(1,n+1));sel=np.where((cnt[1:]*area>=8)&(cnt[1:]*area<=500)&(md<=7))[0]+1
rows=[]
for k,(y,x) in zip(sel,ndimage.minimum_position(h,lab,index=sel)):
    lo,la=lon[x],lat[y];pp=cl['precip'][:,y//5,x//5];t=cl['temperature'][:,y//5,x//5]
    cells=lab==k
    if abs(la)>65 or t.min()<=0 or len(np.unique(f[cells]))!=1:continue
    rows.append({'component':int(k),'lon_lat':[float(lo),float(la)],'area_km2':float(cnt[k]*area),'max_depth_m':int(md[k-1]),'annual_P_mm':float(pp.sum()),'min_season_P_mm':float(pp.min()),'driest_fraction':float(pp.min()/max(pp.sum(),.1))})
chosen=[]
def select(pool,key,label):
    for a in sorted(pool,key=key):
        if a['component'] not in [x['component'] for x in chosen]:
            chosen.append(dict(a,selection=label));return
for _ in range(2):select(rows,lambda a:a['annual_P_mm'],'low annual rain')
for _ in range(2):select(rows,lambda a:-a['annual_P_mm'],'high annual rain')
for _ in range(2):select(rows,lambda a:a['driest_fraction'],'strong seasonality')
tag=np.zeros(h.size,np.int16);to=w['next_cell'].ravel();ac=w['accum_cells'].ravel();ids=np.flatnonzero(land.ravel());d=lab.ravel()
for j,x in enumerate(chosen,1):tag[d==x['component']]=j
for i in ids[np.argsort(ac[ids],kind='stable')[::-1]]:
    if tag[i]==0 and to[i]>=0:tag[i]=tag[to[i]]
for j,x in enumerate(chosen,1):
    c=ids[tag[ids]==j];ext=c[d[c]!=x['component']];wet=c[d[c]==x['component']]
    def amounts(c):
        yy=c//W//5;xx=c%W//5;den=s['land_fraction'][yy,xx];return [float(np.sum(v[yy,xx]/den)*area/1e6) for v in s['runoff']]
    x.update({'name':f'SHALLOW-{j:02d}','seasonal_external_land_runoff_potential_km3':amounts(ext),'footprint_land_runoff_potential_km3':amounts(wet),'first_storage_catchment_km2':float(len(c)*area)})
result={'status':'separate matched-scale sensitivity, not simultaneously routed with the 13 large sites; no terrain edits','selection_pool_count':len(rows),'storage_input_candidates':chosen}
(P/'shallow-input.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print([(a['name'],a['component'],a['selection']) for a in chosen])
