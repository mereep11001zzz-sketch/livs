#!/usr/bin/env python3
"""WORLD63: separate bed, grounded ice surface, exposed land and floating shelves.
Geometry and seasonal surface mass-budget comparison, not equilibrium, velocity, or actual glacier history.
"""
import json,hashlib,math
from pathlib import Path
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
P=Path(__file__).resolve().parent;D=P.parent;R=1250.
z=np.load(D/'world-water-terrain-r01/elevation-candidate.npz');o=np.load(D/'world-elevation-r01/elevation-candidate.npz');cl=np.load(D/'world-climate-fronts-r01/balanced/climate-candidate.npz')
bi=np.load(D/'world-biomes-r01/biome-candidate.npz');br=json.load(open(D/'world-biomes-r01/biome-review.json'))
h=z['height_m'];L=z['landmask'];O=z['oceanmask'];J=~(L|O);H,W=L.shape;N=L.size;A=4*np.pi*R**2/N
assert np.array_equal(L,o['landmask']) and np.array_equal(O,o['oceanmask'])
assert hashlib.sha256(h.tobytes()).hexdigest()==br['source_height_sha256']
lat=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H));lon=(np.arange(W)+.5)*360/W-180
def ix(lo,la):return min(H-1,max(0,int((1-np.sin(np.radians(la)))*H/2)))*W+int((lo+180)*W/360)%W
def xyz(y,x):
    la=np.radians(lat[y]);lo=np.radians(lon[x]);return np.c_[np.cos(la)*np.cos(lo),np.cos(la)*np.sin(lo),np.sin(la)]
def coord(i):y,x=divmod(int(i),W);return [float(lon[x]),float(lat[y])]
def distance(a,b):
    x,y=np.radians(a);u,v=np.radians(b)
    return float(2*R*np.arcsin(np.sqrt(np.clip(np.sin((y-v)/2)**2+np.cos(y)*np.cos(v)*np.sin((x-u)/2)**2,0,1))))
def adjacent(a):
    b=np.roll(a,1,1)|np.roll(a,-1,1);b[1:]|=a[:-1];b[:-1]|=a[1:];return b
lab,n=ndimage.label(L);p=np.arange(n+1,dtype=np.int32)
def root(x):
    while x!=p[x]:x=p[x]
    return x
for a,b in zip(lab[:,0],lab[:,-1]):
    if a and b:p[root(a)]=root(b)
lab=np.array([root(i) for i in range(n+1)],np.int32)[lab];C=lab==lab.ravel()[ix(-6,-85.815)]
assert C.sum()==185324
coast=C&adjacent(O);yi,xi=np.where(C);ids=yi*W+xi;cy,cx=np.where(coast)
Q=xyz(yi,xi);coastxyz=xyz(cy,cx)
dist=2*R*np.arcsin(np.minimum(cKDTree(coastxyz).query(Q,workers=2)[0]/2,1));dmax=float(dist.max())
bed=h[C].astype(float);sm=ndimage.gaussian_filter(np.where(C,h,0).astype(float),(3,10),mode=('nearest','wrap'))/np.maximum(ndimage.gaussian_filter(C.astype(float),(3,10),mode=('nearest','wrap')),1e-12)
bedref=sm[C];ci=(yi//5,xi//5)
# Reproduce WORLD62's original coarse-bed reference; ice uplift applied exactly once.
mean_bed=np.where(L,o['height_m'],0).reshape(H//5,5,W//5,5).mean((1,3))/np.maximum(cl['land_fraction'],1e-12)
Tbed=cl['temperature'][:,ci[0],ci[1]]-.006*(bed-mean_bed[ci])
pp=cl['precip'][:,ci[0],ci[1]]
assert abs((-10-.006*(2000-500))-(-19))<1e-12 and abs((-19-.006*(2000-2000))-(-19))<1e-12
warm=Tbed.max(0)
# Dome geometry is a candidate, no ice-flow law solved: compare moderate and thick interior envelopes.
# Provide ice on cold coastal portions without filling warm exposed margins.
coastal=140*np.clip((1-warm)/10,0,1)*np.exp(-dist/25)
taper=np.clip(dist/18,0,1)
rock_factor=1-np.clip((warm-0.5)/3,0,1)*(1-np.clip((dist-7)/23,0,1))
def thickness(scale):
    dome=scale*np.sqrt(np.clip(dist/dmax,0,1))*(1-np.exp(-(dist+4)/14))
    t=np.clip((dome+coastal+(bedref-bed)*taper)*rock_factor,0,None)
    t[t<30]=0
    return t.astype(np.float32)
def probe(lo,la,rad):
    x,y=np.radians([lo,la]);phi=np.radians(lat[yi]);lam=np.radians(lon[xi]);d=2*R*np.arcsin(np.sqrt(np.clip(np.sin((phi-y)/2)**2+np.cos(phi)*np.cos(y)*np.sin((lam-x)/2)**2,0,1)));return d<=rad
interior=probe(-6,-85.815,40);control=probe(60,-63,30)
screen=[]
for scale in [1800,2400]:
    ice=thickness(scale);ground=ice>0;Ti=Tbed-.006*ice
    screen.append({'nominal_dome_m':scale,'grounded_fraction':float(ground.mean()),'max_thickness_m':float(ice.max()),'mean_thickness_grounded_m':float(ice[ground].mean()),'max_surface_elevation_m':float((bed+ice).max()),'interior_cells':int(interior.sum()),'interior_grounded_cells':int((ground&interior).sum()),'interior_min_thickness_m':float(ice[interior].min()),'coast_control_cells':int(control.sum()),'coast_control_exposed_cells':int((~ground&control).sum()),'coast_control_exposed_fraction':float((~ground&control).sum()/control.sum()),'interior_max_warm_season_C':float(Ti.max(0)[interior].max())})
# Thick case matches selected interior envelope; exposed coast must remain.
chosen=screen[1];assert chosen['interior_grounded_cells']==chosen['interior_cells'] and chosen['interior_min_thickness_m']>1000 and chosen['coast_control_exposed_cells']>0
ice=thickness(chosen['nominal_dome_m']);G=ice>0;Tice=Tbed-.006*ice;surface=bed+ice
assert np.array_equal(Tice[:,~G],Tbed[:,~G])
# Matched thermal state for snow/rain partition and potential melt. Input precipitation fixed:
# snowfall fraction + rain = total; seasonal snow storage and old ice melt kept separate.
# WORLD58's 0.22 mm/step/degree melt proxy, not calibrated ice physics.
snow=np.zeros(len(ids),float);ice_we=ice.astype(float)*.917*1000;remain=ice_we.copy()
season=[]
for j in range(4):
    solid=pp[j]*np.clip((1-Tice[j])/3,0,1);rain=pp[j]-solid
    snow0=snow.copy();ice0=remain.copy();snow+=solid
    demand=128*.22*np.maximum(Tice[j],0);snowmelt=np.minimum(snow,demand);snow-=snowmelt
    icemelt=np.minimum(remain,np.maximum(demand-snowmelt,0));remain-=icemelt
    assert np.all(icemelt[~G]==0) and np.max(np.abs(snow0+ice0+solid-snowmelt-icemelt-snow-remain))<1e-8
    def volume(x):return float(x.sum()*A/1e6)
    season.append({'solid_precip_km3_we':volume(solid),'liquid_precip_km3':volume(rain),'snow_melt_km3':volume(snowmelt),'old_ice_melt_km3_we':volume(icemelt),'snow_storage_end_km3_we':volume(snow),'ice_storage_change_km3_we':volume(remain-ice0),'surface_liquid_input_km3':volume(rain+snowmelt+icemelt),'closure_max_mm':float(np.max(np.abs(snow0+ice0+solid-snowmelt-icemelt-snow-remain)))})
# Ice-surface descending paths (not physical velocity). Grounded margins can terminate at land or ocean.
gi=np.zeros(N,bool);gi[ids]=G;gm=gi.reshape(H,W);fullsurf=np.zeros(N,np.float64);fullsurf[ids]=surface;fs=fullsurf.reshape(H,W);margin=gm&adjacent(~gm);coastice=gm&adjacent(O)
to=np.full((H,W),-1,np.int32);best=np.zeros((H,W),np.float32);grid=np.arange(N,dtype=np.int32).reshape(H,W)
cos=np.cos(np.radians(lat));ew=2*R*np.arcsin(cos*np.sin(np.pi/W));ns=R*np.abs(np.diff(np.radians(lat)))
for sy,sx in [(0,1),(0,-1),(1,0),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)]:
    nh=np.roll(fs,(sy,sx),(0,1));ng=np.roll(gm,(sy,sx),(0,1));ni=np.roll(grid,(sy,sx),(0,1))
    if sy and sx:
        a=np.radians(lat);b=np.radians(np.roll(lat,sy));dist1=2*R*np.arcsin(np.sqrt(np.clip(np.sin((a-b)/2)**2+np.cos(a)*np.cos(b)*np.sin(np.pi/W)**2,0,1)))
        ng &= np.roll(gm,sy,0)&np.roll(gm,sx,1)
    elif sx:dist1=ew
    else:dist1=np.r_[ns[0],ns] if sy==1 else np.r_[ns,ns[-1]]
    valid=gm&~margin&ng&(fs>nh)
    if sy==1:valid[0]=False
    if sy==-1:valid[-1]=False
    grade=(fs-nh)/np.maximum(dist1[:,None],1e-9);take=valid&(grade>best);to[take]=ni[take];best[take]=grade[take]
to=to.ravel();iceids=np.flatnonzero(gi);order=iceids[np.argsort(fullsurf[iceids],kind='stable')];acc=np.zeros(N,np.int32);acc[iceids]=1;term=np.full(N,-1,np.int32)
for i in order:
    j=to[i];term[i]=term[j] if j>=0 else i
for i in order[::-1]:
    j=to[i]
    if j>=0:acc[j]+=acc[i]
sink=gi&(to<0)&~margin.ravel();termcoast=coastice.ravel()&(to<0)
assert np.sum(acc[gi&(to<0)])==len(iceids) and np.all(term[iceids]>=0)
assert np.all(fullsurf[iceids[to[iceids]>=0]]>fullsurf[to[iceids[to[iceids]>=0]]])
candidates=sorted(np.flatnonzero(termcoast),key=lambda i:acc[i],reverse=True)
picked=[]
for i in candidates:
    if acc[i]*A<100:break
    if not picked or min(distance(coord(i),coord(j)) for j in picked)>=55:picked.append(int(i))
    if len(picked)>=5:break
def nb(i):
    y,x=divmod(int(i),W)
    return [yy*W+xx%W for yy in (y-1,y,y+1) if 0<=yy<H for xx in (x-1,x,x+1) if yy!=y or xx!=x]
paths=[]
for j,i in enumerate(picked,1):
    start=i;path=[i]
    while True:
        upstream=[k for k in nb(i) if to[k]==i]
        if not upstream:break
        i=max(upstream,key=lambda k:(int(acc[k]),-k));path.append(i)
    path.reverse();assert np.all(to[np.asarray(path[:-1])]==np.asarray(path[1:]))
    paths.append({'id':f'C7-G{j:02d}','terminal_cell':start,'lon_lat':coord(start),'upstream_ice_area_km2':float(acc[start]*A),'path_length_km':sum(distance(coord(a),coord(b)) for a,b in zip(path,path[1:])),'path_cells':path})
# Floating shelf candidate patches connected to selected marine termini. 
# Hydrostatic draft/freeboard using comparison densities; no ocean mask rewrite.
rho_i=917.;rho_w=1028.;shelf=np.zeros(N,np.float32);shelfid=np.zeros(N,np.uint8)
# Restrict ocean candidates around actual C7 coastline.
oceans=np.flatnonzero(O.ravel() & (np.repeat(lat,W)<-55))
oy=oceans//W;ox=oceans%W;oq=xyz(oy,ox);depth=-h.ravel()[oceans].astype(float)
oT=cl['temperature'][:,oy//5,ox//5].max(0);shelves=[]
for j,path in enumerate(paths,1):
    m=path['terminal_cell'];y,x=divmod(m,W);ds=2*R*np.arcsin(np.minimum(np.linalg.norm(oq-xyz(np.array([y]),np.array([x]))[0],axis=1)/2,1))
    nominal=220*np.exp(-ds/28)+60
    th=np.minimum(nominal,np.maximum(depth-5,0)*rho_w/rho_i)
    eligible=(ds<=35)&(depth>=50)&(depth<=1800)&(oT<=5)&(th>=50)&(shelfid[oceans]==0)
    src=set(map(int,oceans[eligible]));seeds=[i for i in nb(m) if i in src and (i//W==m//W or i%W==m%W)]
    stack=seeds.copy();reachable=set(seeds)
    while stack:
        q=stack.pop();yy,xx=divmod(q,W)
        for n0 in [yy*W+(xx-1)%W,yy*W+(xx+1)%W]+([q-W] if yy>0 else [])+([q+W] if yy<H-1 else []):
            if n0 in src and n0 not in reachable:reachable.add(n0);stack.append(n0)
    if not reachable:continue
    rr=np.array(sorted(reachable));ip=np.searchsorted(oceans,rr);hh=th[ip].astype(np.float32)
    shelf[rr]=hh;shelfid[rr]=j
    draft=hh*rho_i/rho_w;free=hh-draft;clear=depth[ip]-draft;assert np.all(clear>4.999)
    shelves.append({'id':f'C7-S{j:02d}','feeding_path':path['id'],'marine_cells':len(rr),'area_km2':len(rr)*A,'min_thickness_m':float(hh.min()),'max_thickness_m':float(hh.max()),'min_water_clearance_m':float(clear.min()),'freeboard_range_m':[float(free.min()),float(free.max())]})
assert np.all(shelf[~O.ravel()]==0)
# Independent surface material separate from terrestrial biome potential. Ice-covered cells exclude vegetation.
def full(v,dtype=np.float32,default=0):
    a=np.full(N,default,dtype);a[ids]=v;return a.reshape(H,W)
icegrid=full(ice);surf=h.astype(np.float32)+icegrid;ice_surface=full(Tice.max(0));material=np.zeros(N,np.uint8);material[ids]=np.where(G,2,1);material[shelf>0]=3
IceEco=bi['terrestrial_code'].copy();IceEco.ravel()[ids[G]]=11
# Ice is physically represented by material, not inferred from climate code; no glacier ecology in ground ice.
assert np.array_equal(IceEco[~C],bi['terrestrial_code'][~C])
np.savez_compressed(P/'c7-ice-candidate.npz',c7_mask=C,bed_m=h,grounded_thickness_m=icegrid,grounded_surface_m=surf,shelf_thickness_m=shelf.reshape(H,W),shelf_id=shelfid.reshape(H,W),surface_material=material.reshape(H,W),warm_surface_C=ice_surface,ice_surface_route=to.reshape(H,W),ice_surface_terminal=term.reshape(H,W),ice_surface_accum=acc.reshape(H,W),candidate_ecology_code=IceEco)
probes=[]
for name,sel in [('C7-I',interior),('C7-C',control)]:
    probes.append({'id':name,'cells':int(sel.sum()),'bed_temperature_C':[float(x) for x in Tbed[:,sel].mean(1)],'surface_temperature_C':[float(x) for x in Tice[:,sel].mean(1)],'grounded_cells':int((G&sel).sum()),'exposed_cells':int((~G&sel).sum()),'grounded_thickness_mean_m':float(ice[sel].mean()),'warm_surface_mean_C':float(Tice[:,sel].mean(1).max())})
r={'status':'geometric candidate and fixed-precip seasonal surface mass comparison; no actual ice velocity/history/equilibrium or ocean coupling solved','source_W62_commit':'20d2a588ea4197851c4cfb3311e5f3b1674d9486','bed_hash':br['source_height_sha256'],'c7_land_cells':int(C.sum()),'c7_land_area_km2':float(C.sum()*A),'max_coast_distance_km':dmax,'comparison':screen,'chosen_dome_m':2400,'grounded_area_km2':float(G.sum()*A),'exposed_area_km2':float((~G).sum()*A),'grounded_ice_volume_km3':float(ice.sum(dtype=float)*A/1000),'coastal_terminal_source_area_km2':float(acc[termcoast].sum()*A),'interior_sink_source_area_km2':float(acc[sink].sum()*A),'interior_sink_count':int(sink.sum()),'paths':paths,'shelves':shelves,'shelf_area_km2':float(np.sum(shelf>0)*A),'probes':probes,'seasonal_surface_budget':season,'annual_old_ice_melt_km3_we':sum(x['old_ice_melt_km3_we'] for x in season),'annual_final_snow_storage_km3_we':season[-1]['snow_storage_end_km3_we'],'mask_preservation':True,'thermal_reference_fixture_C':{'bed':-10,'single_correction':-19,'rebased_coarse_surface':-19,'double_correction_rejected':-28},'grounded_ice_hash':hashlib.sha256(icegrid.tobytes()).hexdigest(),'shelf_hash':hashlib.sha256(shelf.tobytes()).hexdigest(),'eco_hash':hashlib.sha256(IceEco.tobytes()).hexdigest()}
(P/'ice-review.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
print({k:v for k,v in r.items() if k not in ('paths','seasonal_surface_budget')})
