#!/usr/bin/env python3
"""WORLD71 local delta: make Minashiro three major islands plus offshore islets, preserve other land/country cells.
No global atmosphere/ocean re-solve. New shores and relief are local design candidates."""
from pathlib import Path
import json,hashlib,heapq,math
import numpy as np
from scipy import ndimage as ndi
P=Path(__file__).resolve().parent;D=P.parent;R=1250.
atlas=np.load(D/'world-borders-r01/atlas-candidate.npz')['territorial_index'];old_mask=atlas==8
E=np.load(D/'world-water-terrain-r01/elevation-candidate.npz');L=E['landmask'];O=E['oceanmask'];h=E['height_m'];H,W=L.shape;A=4*np.pi*R*R/L.size
assert old_mask.sum()==5365 and np.array_equal(atlas>0,L)
core=np.load(P/'source-island-core.npz')['source_island'];assert np.all((core==0)|old_mask)
# use nearest reference main-island core; split only the southern small main island seam.
indices=ndi.distance_transform_edt(core==0,return_distances=False,return_indices=True)
region=core[indices[0],indices[1]];diff=ndi.maximum_filter(region,3)!=ndi.minimum_filter(region,3)
cut=old_mask&diff&(region==3);assert cut.sum()==57
newL=L&~cut;newO=O|cut;newh=h.copy()
# Narrow strait candidate: entirely submerged, shallow seabed depth shaped by distance from new land.
dd=ndi.distance_transform_edt(~newL);newh[cut]=-np.rint(15+8*np.minimum(dd[cut],4)).astype(newh.dtype)
# Add three small offshore volcanic/shelf island concepts; place in existing sea near south shore,
# with clearance from all prior land and depths under 650 m at selected cells. No outside country land edits.
yy,xx=np.mgrid[0:H,0:W];add=np.zeros(L.shape,bool);islets=[]
for j,(cy,cx,rx,ry,angle) in enumerate([(395,2520,2.4,1.8,.30),(380,2508,2.1,1.8,-.4),(373,2542,2.5,1.6,.6)],1):
    Y=yy-cy;X=xx-cx;u=X*np.cos(angle)+Y*np.sin(angle);v=-X*np.sin(angle)+Y*np.cos(angle);theta=np.arctan2(v/ry,u/rx)
    m=((u/rx)**2+(v/ry)**2)<(1+.12*np.sin(theta*3+j)+.05*np.cos(theta*5))**2
    assert m.sum()>=6 and m.sum()<100 and np.all(O[m]) and not np.any(ndi.binary_dilation(m,iterations=2)&(L|add)) and h[m].min()>-650
    islets.append(dict(id='MS-I%02d'%j,center_pixel=[cy,cx],cells=int(m.sum()),old_seabed_depth_range_m=[int(h[m].min()),int(h[m].max())],area_km2=float(m.sum()*A)))
    add|=m;newL|=m;newO&=~m
    newh[m]=np.rint(10+14*ndi.distance_transform_edt(m)[m]).astype(newh.dtype)

# Existing undetermined inland-water basins opening to the new strait must not retain lake sentinel or separate outlet.
J0=~(L|O);jl,_=ndi.label(J0);opened=np.unique(jl[ndi.binary_dilation(cut)&J0]);opened=opened[opened>0];reconnect=np.isin(jl,opened)&J0
assert not np.any(ndi.binary_dilation(reconnect)&L&~old_mask)
newO|=reconnect;newh[reconnect]=-np.rint(15+8*np.minimum(dd[reconnect],4)).astype(newh.dtype)
new_atlas=atlas.copy();new_atlas[cut]=0;new_atlas[add]=8
new_mask=new_atlas==8;delta=cut|add
assert np.array_equal(L^newL,delta) and np.array_equal(O^newO,delta|reconnect)
assert np.array_equal(new_atlas[~delta],atlas[~delta]) and np.array_equal(new_atlas>0,newL)
assert np.all(newh[cut]<0) and np.all(newh[add]>0) and np.array_equal(newh[~(delta|reconnect)],h[~(delta|reconnect)])
# No political geometry outside N08 changes. Both old and new islands are geographically isolated from other land.
for mask,l in [(old_mask,L),(new_mask,newL)]:
 assert not np.any(ndi.binary_dilation(mask,structure=np.ones((3,3),int))&l&~mask)
assert not np.any(ndi.binary_dilation(add,structure=np.ones((3,3),int))&newL&~add)
# Strait must connect to original ocean; no newly cut inland water pockets.
ocean_labels,_=ndi.label(newO,structure=np.ones((3,3),int));q=np.unique(ocean_labels[cut]);assert all(np.any((ocean_labels==k)&O) for k in q if k>0)
# Distinguish islands at 4 and 8 neighbor connectivity, 100 native cell screen defines main examples here.
def islands(mask,conn):
 lab,count=ndi.label(mask,structure=conn);stats=[]
 for k in range(1,count+1):
  v=np.flatnonzero(lab.ravel()==k);y,x=np.divmod(v,W);stats.append(dict(component=k,cells=len(v),area_km2=float(len(v)*A),centroid_lon=float((x.mean()+.5)*360/W-180),centroid_lat=float(np.degrees(np.arcsin(1-2*(y.mean()+.5)/H)))))
 return lab,sorted(stats,key=lambda a:-a['cells'])
oldlab,oldstats=islands(old_mask,np.ones((3,3),int));newlab,stats=islands(new_mask,np.ones((3,3),int));_,stats4=islands(new_mask,ndi.generate_binary_structure(2,1))
print('component8',[(s['cells']) for s in stats], 'component4',[(s['cells']) for s in stats4], 'islets',islets)
assert len([s for s in stats if s['cells']>=100])==3 and len(stats)==6 and len([s for s in stats4 if s['cells']>=100])==3
# Preserve the named nation and CV17 historical sample coordinates, not automatic capitals or history.
n=json.loads((D/'world-nations-r01/nations-review.json').read_text())['countries'];anchor=next(q for q in n if q['id']=='N08')['cell_id']
cv=next(q for q in json.loads((D/'world-civilization-r01/civilization-review.json').read_text())['nodes'] if q['id']=='CV17')['cell_id']
assert new_mask.ravel()[anchor] and new_mask.ravel()[cv]
# entire 172 IDs maintained; reserved areas unchanged.
assert np.array_equal(np.unique(new_atlas),np.unique(atlas))
# Local crop contains all N08, plus surrounding ocean and all modified islets.
y0,y1,x0,x1=205,410,2490,2705;sl=np.s_[y0:y1,x0:x1];assert old_mask[sl].sum()==old_mask.sum() and new_mask[sl].sum()==new_mask.sum()
# Reference global routing; rerun isolated N08 islands with minimum-spill priority flood and ordered downhill slopes.
lat=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H));lon=(np.arange(W)+.5)*360/W-180
ew=2*R*np.arcsin(np.cos(np.radians(lat))*math.sin(math.pi/W));ns=R*np.abs(np.diff(np.radians(lat)))
J=~(L|O)
lakes,nlake=ndi.label(J);paren=np.arange(nlake+1,dtype=np.int32)
def root(t):
 while t!=paren[t]:paren[t]=paren[paren[t]];t=paren[t]
 return t
for v,u in zip(lakes[:,0],lakes[:,-1]):
 if v and u:paren[root(v)]=root(u)
lakes=np.array([root(i) for i in range(nlake+1)],np.int32)[lakes]
newlakes=lakes.copy();newlakes[reconnect]=0
def route(mask,heights,ocean,lake_ids):
    cells=np.flatnonzero(mask.ravel());z=heights.ravel();mf=mask.ravel();of=ocean.ravel();N=H*W
    # Local dicts keyed by invariant global grid index.
    def nb4(i):return [i-1,i+1,i-W,i+W]
    def nb8(i):
        yield from nb4(i)
        for sy in [-1,1]:
            for sx in [-1,1]:
                if mf[i+sx] and mf[i+sy*W]:yield i+sy*W+sx
    sea_seeds=[int(i) for i in cells if any(of[k] for k in nb4(int(i)))]
    sea_set=set(sea_seeds);lake_seeds=[int(i) for i in cells if int(i) not in sea_set and any(lake_ids.flat[k]>0 for k in nb4(int(i)))]
    seeds=sea_seeds+lake_seeds
    fill={i:int(z[i]) for i in seeds};parent={i:-1 for i in seeds};heap=[(fill[i],i) for i in seeds];heapq.heapify(heap);order=[];rank={}
    while heap:
        v,i=heapq.heappop(heap);rank[i]=len(order);order.append(i)
        for k in nb8(i):
            if mf[k] and k not in fill:fill[k]=max(v,int(z[k]));parent[k]=i;heapq.heappush(heap,(fill[k],k))
    assert len(order)==len(cells)
    dest=parent.copy();out={i:i+1 for i in sea_seeds};out.update({i:N+min(int(lake_ids.flat[k]) for k in nb4(i) if lake_ids.flat[k]>0) for i in lake_seeds});acc={int(i):1 for i in cells}
    for i in order:
        if dest[i]<0:continue
        j=i//W;best=np.float32(0)
        # old reference tie order: left, right, up, down, then diagonal order
        candidates=[(i-1,ew[j]),(i+1,ew[j]),(i-W,ns[j-1]),(i+W,ns[j])]
        for sy in [1,-1]:
            for sx in [1,-1]:
                # np.roll shifts sign opposite to actual source neighbors
                dy=-sy;dx=-sx
                if mf[i+dx] and mf[i+dy*W]:
                    a,b=np.radians(lat[j]),np.radians(lat[j+dy]);metric=2*R*np.arcsin(np.sqrt(np.clip(np.sin((a-b)/2)**2+np.cos(a)*np.cos(b)*np.sin(np.pi/W)**2,0,1)))
                    candidates.append((i+dy*W+dx,metric))
        for k,metric in candidates:
            if k in rank and rank[k]<rank[i] and fill[k]<fill[i]:
                score=(fill[i]-fill[k])/metric
                if score>best:dest[i]=k;best=np.float32(score)
        assert rank[dest[i]]<rank[i] and fill[dest[i]]<=fill[i]
        out[i]=out[dest[i]]
    for i in reversed(order):
        j=dest[i]
        if j>=0:acc[j]+=acc[i]
    assert sum(acc[i] for i in seeds)==len(order)
    # Output full local crop, -1 offshore destination/fill, 0 offshore outlet/accum.
    def arr(d,default):
        u=np.full((y1-y0,x1-x0),default,np.int32)
        for i,k in d.items():j,x=divmod(i,W);u[j-y0,x-x0]=k
        return u
    return dict(next_cell=arr(dest,-1),outlet_id=arr(out,0),accum_cells=arr(acc,0),diagnostic_spill_m=arr(fill,-1)),seeds
oldroute,oldseeds=route(old_mask,h,O,lakes);newroute,newseeds=route(new_mask,newh,newO,newlakes)
w=np.load(D/'world-water-terrain-r01/routed/watershed-candidate.npz')
replay={k:int((oldroute[k][old_mask[sl]]!=w[k][sl][old_mask[sl]]).sum()) for k in oldroute}
# All old N08 route edges are restricted to their islands; no old route outside points to N08.
oldoutside=np.flatnonzero(L.ravel()&~old_mask.ravel());nr=w['next_cell'].ravel()[oldoutside];assert not np.any(old_mask.ravel()[nr[nr>=0]])
assert not np.any(w['outlet_id'][L&~old_mask]>0) or set(np.unique(w['outlet_id'][L&~old_mask])).isdisjoint(set(np.unique(w['outlet_id'][old_mask])))
for k in oldroute:assert (newroute[k][~new_mask[sl]]==(-1 if k in ['next_cell','diagnostic_spill_m'] else 0)).all()
np.savez_compressed(P/'island-patch.npz',crop=np.array([y0,y1,x0,x1]),landmask=newL[sl],oceanmask=newO[sl],height_m=newh[sl],territorial_index=new_atlas[sl],cut_mask=cut[sl],added_mask=add[sl],newly_sea_from_inland_mask=reconnect[sl],island_component=newlab[sl],**newroute)
hsh=lambda a:hashlib.sha256(a.tobytes()).hexdigest()
report=dict(status='local candidate; original global layers immutable; local physical topology and routing only',source_commit='4f8e3a9d8949d16414e7f31a1963a80e92a2a327',cell_area_km2=A,crop=[y0,y1,x0,x1],removed_cells=int(cut.sum()),reconnected_old_inland_water_cells=int(reconnect.sum()),new_islet_cells=int(add.sum()),old_islands=oldstats,new_islands=stats,new_islands_four_neighbor=stats4,islets=islets,new_country_cells=int(new_mask.sum()),old_country_cells=int(old_mask.sum()),new_world_land_cells=int(newL.sum()),old_world_land_cells=int(L.sum()),land_fraction=float(newL.mean()),all_other_territories_preserved=True,original_anchor_and_cv17_preserved=True,old_land_elevation_range_m=[int(h[old_mask].min()),int(h[old_mask].max())],new_land_elevation_range_m=[int(newh[new_mask].min()),int(newh[new_mask].max())],candidate_strait_depth_m=[int(-newh[cut].max()),int(-newh[cut].min())],old_seeds=len(oldseeds),new_seeds=len(newseeds),old_routing_replay_differences=replay,new_terminal_accumulation=int(newroute['accum_cells'].ravel()[np.flatnonzero(newroute['next_cell'].ravel()==-1)].sum()),source_hashes={'land':hsh(L),'ocean':hsh(O),'height':hsh(h),'atlas':hsh(atlas),'outlet':hsh(w['outlet_id'])},candidate_hashes={'land':hsh(newL),'ocean':hsh(newO),'height':hsh(newh),'atlas':hsh(new_atlas)})
(P/'island-review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print('old',[(x['cells']) for x in oldstats],'new',[x['cells'] for x in stats],'cut/add',cut.sum(),add.sum(),'routing old diffs',replay,'new seeds',len(newseeds))
