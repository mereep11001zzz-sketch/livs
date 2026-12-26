"""Recheck steepest-surface paths on the same conditioned surface; thermal/mass probe matched once."""
from pathlib import Path
import json
import numpy as np
P=Path(__file__).resolve().parent;D=P.parent
a=np.load(P/'c7-ice-candidate.npz');p=np.load(P/'conditioned-surface.npz');r=json.load(open(P/'ice-review.json'));d=json.load(open(P/'drainage-comparison.json'));z=np.load(D/'world-water-terrain-r01/elevation-candidate.npz');o=np.load(D/'world-elevation-r01/elevation-candidate.npz');cl=np.load(D/'world-climate-fronts-r01/balanced/climate-candidate.npz')
I=a['grounded_thickness_m']>0;C=a['c7_mask'];H,W=I.shape;N=I.size;R=1250.;A=r['c7_land_area_km2']/r['c7_land_cells']
surface=a['grounded_surface_m'].astype(float)+p['surface_raise_m'];ice=a['grounded_thickness_m'].astype(float)+p['surface_raise_m'];O=z['oceanmask'];L=z['landmask']
def adj(m):
    b=np.roll(m,1,1)|np.roll(m,-1,1);b[1:]|=m[:-1];b[:-1]|=m[1:];return b
margin=I&adj(~I);marine=I&adj(O);assert np.all(p['surface_raise_m'][margin]==0) and np.all(p['surface_raise_m'][~I]==0)
lat=np.arcsin(1-2*(np.arange(H)+.5)/H);lon=(np.arange(W)+.5)*360/W-180
ew=2*R*np.arcsin(np.cos(lat)*np.sin(np.pi/W));ns=R*np.abs(np.diff(lat));grid=np.arange(N,dtype=np.int32).reshape(H,W)
to=np.full((H,W),-1,np.int32);best=np.zeros((H,W),np.float32)
for sy,sx in [(0,1),(0,-1),(1,0),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)]:
    nh=np.roll(surface,(sy,sx),(0,1));ng=np.roll(I,(sy,sx),(0,1));ni=np.roll(grid,(sy,sx),(0,1))
    if sy and sx:
        b=np.roll(lat,sy);metric=2*R*np.arcsin(np.sqrt(np.clip(np.sin((lat-b)/2)**2+np.cos(lat)*np.cos(b)*np.sin(np.pi/W)**2,0,1)))
        ng &= np.roll(I,sy,0)&np.roll(I,sx,1)
    elif sx:metric=ew
    else:metric=np.r_[ns[0],ns] if sy==1 else np.r_[ns,ns[-1]]
    valid=I&~margin&ng&(surface>nh)
    if sy==1:valid[0]=False
    if sy==-1:valid[-1]=False
    grade=(surface-nh)/np.maximum(metric[:,None],1e-9);take=valid&(grade>best);to[take]=ni[take];best[take]=grade[take]
flat=I.ravel();to=to.ravel();sf=surface.ravel();ids=np.flatnonzero(flat);order=ids[np.argsort(sf[ids],kind='stable')];acc=np.zeros(N,np.int32);term=np.full(N,-1,np.int32);acc[ids]=1
for i in order:term[i]=term[to[i]] if to[i]>=0 else i
for i in order[::-1]:
    if to[i]>=0:acc[to[i]]+=acc[i]
assert np.sum(acc[flat&(to<0)])==len(ids)
sink=flat&(to<0)&~margin.ravel();oldterm=a['ice_surface_terminal'].ravel();oldresolved=margin.ravel()[oldterm[ids]];coast=marine.ravel()&(to<0)
# Recompute precise temperature at corrected local ice surface, same coarse-bed baseline.
y,x=np.where(C);base=z['height_m'][C].astype(float);meanbed=np.where(L,o['height_m'],0).reshape(H//5,5,W//5,5).mean((1,3))/np.maximum(cl['land_fraction'],1e-12);ci=(y//5,x//5)
T=cl['temperature'][:,ci[0],ci[1]]-.006*(base-meanbed[ci])-.006*ice[C]
Tbase=cl['temperature'][:,ci[0],ci[1]]-.006*(base-meanbed[ci])-.006*a['grounded_thickness_m'][C]
assert np.allclose(Tbase-T,.006*p['surface_raise_m'][C],rtol=0,atol=1e-6)
pp=cl['precip'][:,ci[0],ci[1]];snow=np.zeros(len(y),float);store=ice[C]*.917*1000;remain=store.copy();bud=[]
for j in range(4):
    solid=pp[j]*np.clip((1-T[j])/3,0,1);rain=pp[j]-solid;sn0=snow.copy();ice0=remain.copy();snow+=solid
    heat=128*.22*np.maximum(T[j],0);sm=np.minimum(snow,heat);snow-=sm;im=np.minimum(remain,np.maximum(heat-sm,0));remain-=im
    resid=np.max(np.abs(sn0+ice0+solid-sm-im-snow-remain));assert resid<1e-8
    vol=lambda x:float(x.sum()*A/1e6)
    bud.append({'solid_precip_km3_we':vol(solid),'liquid_precip_km3':vol(rain),'snow_melt_km3':vol(sm),'old_ice_melt_km3_we':vol(im),'snow_storage_end_km3_we':vol(snow),'residual_max_mm':float(resid)})
# Shelf feeding term remains on unchanged marine margin; compare upstream ice catchment at same locations.
def coord(i):y,x=divmod(int(i),W);return [float(lon[x]),float(np.degrees(lat[y]))]
def dis(a,b):
    x,y=np.radians(a);u,v=np.radians(b);return float(2*R*np.arcsin(np.sqrt(np.clip(np.sin((y-v)/2)**2+np.cos(y)*np.cos(v)*np.sin((x-u)/2)**2,0,1))))
def neigh(i):
    y,x=divmod(int(i),W);return [yy*W+xx%W for yy in (y-1,y,y+1) if 0<=yy<H for xx in (x-1,x,x+1) if yy!=y or xx!=x]
paths=[]
for g in r['paths']:
    i=g['terminal_cell'];assert coast[i];q=[i]
    while True:
        up=[j for j in neigh(q[-1]) if to[j]==q[-1]]
        if not up:break
        q.append(max(up,key=lambda k:(int(acc[k]),-k)))
    q.reverse();assert np.all(to[np.array(q[:-1])]==np.array(q[1:]))
    paths.append({'id':g['id'],'terminal_cell':i,'old_area_km2':g['upstream_ice_area_km2'],'new_area_km2':float(acc[i]*A),'path_cells':q,'path_length_km':sum(dis(coord(a),coord(b)) for a,b in zip(q,q[1:]))})
result={'status':'conditional ice-surface candidate, geometry and drainage direction only; not mechanical ice-flow equilibrium','interior_sink_count':int(sink.sum()),'interior_sink_source_area_km2':float(acc[sink].sum()*A),'marine_source_area_km2':float(acc[coast].sum()*A),'old_resolved_terminal_match_fraction':float((term[ids][oldresolved]==oldterm[ids][oldresolved]).mean()),'all_ice_terminal_match_fraction':float((term[ids]==oldterm[ids]).mean()),'surface_max_m':float(surface[C].max()),'grounded_max_ice_m':float(ice[C].max()),'surface_raise_max_m':d['max_raise_m'],'surface_raise_area_km2':d['raised_area_km2'],'new_volume_km3':r['grounded_ice_volume_km3']+d['extra_ice_volume_km3'],'grounded_coverage_same':True,'shelf_footprints_same':True,'matched_thermal_budget':bud,'paths':paths}
np.savez_compressed(P/'conditional-routing.npz',next_cell=to.reshape(H,W),terminal=term.reshape(H,W),accumulation=acc.reshape(H,W))
(P/'conditioned-review.json').write_text(json.dumps(result,indent=2)+'\n');print({k:v for k,v in result.items() if k not in ['paths','matched_thermal_budget']});print([(q['id'],q['old_area_km2'],q['new_area_km2']) for q in paths])
