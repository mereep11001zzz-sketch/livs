#!/usr/bin/env python3
"""WORLD109 original global seasonal moisture box-model rerun. Numerical design model, not measured climate.
W53/W55/W56/W57/W58 final equations transcribed from fixed reference scripts (see provenance).
Optional target terrain is exact same native topology; no regional rain targets inserted."""
import numpy as np, json, math, hashlib, sys, heapq, time, os
from pathlib import Path
from scipy import ndimage
from scipy.spatial import cKDTree
R=1250.;H,W=1500,3000;CH,CW=300,600;fac=5
mode,src,out,oceanarg,oldarg,*extras=sys.argv[1:]
diffusion=float(os.getenv('W110_DIFFUSION','.035'))
monsoon_scale=float(os.getenv('W110_MONSOON_SCALE','1'))
oro_scale=float(os.getenv('W110_ORO_SCALE','1'))
ocean_evap_scale=float(os.getenv('W110_OCEAN_EVAP_SCALE','1'))
assert 0<=diffusion<=.035 and 0<=monsoon_scale<=1 and 0<=oro_scale<=1 and 0<=ocean_evap_scale<=1
wind_mode=os.getenv('W111_WIND_MODE','old');assert wind_mode in ['old','thermal-directed']
controls=dict(diffusion=diffusion,monsoon_scale=monsoon_scale,oro_scale=oro_scale,ocean_evap_scale=ocean_evap_scale,wind_mode=wind_mode)
assert diffusion==.035 and monsoon_scale==oro_scale==ocean_evap_scale==1.0
print('W110 controls',json.dumps(controls),flush=True)
src=Path(src);out=Path(out);out.mkdir(exist_ok=True,parents=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
Z=np.load(src/'elevation-candidate.npz');Lnative=Z['landmask'].copy();Onative=Z['oceanmask'].copy();height=Z['height_m'].copy()
island=np.load(src/'island-patch.npz');a,b,c,d=island['crop'];Lnative[a:b,c:d]=island['landmask'];Onative[a:b,c:d]=island['oceanmask'];height[a:b,c:d]=island['height_m']
topology=np.load(src/'combined-land-topology.npz');newL=topology['landmask'];newO=topology['largest_ocean_4near']
patch=np.load(src/'terrain-C-patch.npz');height[patch['rows'],patch['cols']]=patch['height_m']
source_hashes={n:sha(src/n) for n in ['elevation-candidate.npz','island-patch.npz','combined-land-topology.npz','terrain-C-patch.npz','territorial-allocation-candidate.npz']}
for patch_index,patch_arg in enumerate(extras):
 if patch_arg=='-':continue
 # preferred terrain optional NPZ containing full height_m or patch rows/cols/height_m. Topology must remain exact.
 p=Path(patch_arg);z=np.load(p);source_hashes['preferred_height_input' if patch_index==0 else f'candidate_height_input_{patch_index}']=sha(p)
 if z['height_m'].shape==(H,W):height=z['height_m'].copy()
 elif 'cell_id' in z:
  idx=z['cell_id'];assert np.unique(idx).size==idx.size and z['height_m'].size==idx.size;height.ravel()[idx]=z['height_m']
 else:
  assert 'rows' in z and 'cols' in z; height[z['rows'],z['cols']]=z['height_m']
 for key,base in [('landmask',newL),('oceanmask',newO)]:
  if key in z:assert np.array_equal(z[key],base)
assert newL.shape==(H,W) and not(np.any(newL&newO)) and (height[newL]>0).all() and (height[newO]<0).all()
assert (newL&~Lnative).sum()==31755
land=newL;ocean=newO;water=~(land|ocean)
agg=lambda a:a.reshape(CH,5,CW,5).mean((1,3),dtype=np.float64)
L=agg(land);O=agg(ocean);J=agg(water);assert np.allclose(L+O+J,1)
assert abs(L.sum()*25-land.sum())<1e-6 and abs(O.sum()*25-ocean.sum())<1e-6
h=agg(np.where(land,height,0))/np.maximum(L,1e-12)
lon=(np.arange(CW)+.5)*360/CW-180;lat=np.degrees(np.arcsin(1-2*(np.arange(CH)+.5)/CH));X,Y=np.meshgrid(lon,lat)
def xyz(lo,la):
 lo,la=np.broadcast_arrays(np.radians(lo),np.radians(la));return np.stack([np.cos(la)*np.cos(lo),np.cos(la)*np.sin(lo),np.sin(la)],axis=-1)
Q=xyz(X,Y);iy,ix=np.where(O>.05)
dist=2*R*np.arcsin(np.minimum(cKDTree(Q[iy,ix]).query(Q.reshape(-1,3),workers=2)[0].reshape(CH,CW)/2,1))
continental=(1-np.exp(-dist/110))*L
phi=np.radians(Y)
def sun(day):
 delta=np.radians(23.4)*np.sin(2*np.pi*np.asarray(day)/56);cs=-np.tan(phi)*np.tan(delta);a=np.arccos(np.clip(cs,-1,1))
 return np.maximum(0,(a*np.sin(phi)*np.sin(delta)+np.cos(phi)*np.cos(delta)*np.sin(a))/np.pi),24*a/np.pi
annual=np.mean([sun(day)[0] for day in range(56)],axis=0)
def g(a,b,s):return np.exp(-.5*((a-b)/s)**2)
ew=2*R*np.arcsin(np.cos(phi)*np.sin(np.pi/CW));dy=np.abs(np.diff(np.radians(lat)))*R
northdist=np.r_[dy[0],dy][:,None];southdist=np.r_[dy,dy[-1]][:,None]
ocean_adjustment=np.zeros((4,CH,CW));land_adjustment=ocean_adjustment.copy()
if mode!='W53':
 p=Path(oceanarg);oc=np.load(p);source_hashes['current_ocean_candidate']=sha(p)
 ocean_adjustment=oc['ocean_air_adjustment'];land_adjustment=oc['land_air_adjustment']
 assert ocean_adjustment.shape==land_adjustment.shape==(4,CH,CW)
 if 'ocean_fraction' in oc:assert np.array_equal(oc['ocean_fraction'],O)
# WORLD57 route plan (only positive ocean evaporation used in source eligibility; W55 eo lower bound >0 wherever O>.95).
# Original route targets from W57, not retuned. Dynamic paths recomputed against new land and height.
def make_corridors():
 configs={'C2-M':(20.52,51.26,45,85,3.4,[.65,.9,1,.35]),
 'C4-P':(-100,43,60,135,8.,[.7,1,.65,.15]),'C5-S':(-63,-38,45,75,5.2,[.5,.45,.6,1])}
 U=np.zeros((4,CH,CW));V=U.copy();plans=[]
 for name,(lo,la,radius,width,speed,weights) in configs.items():
  dr=2*R*np.arcsin(np.minimum(1,np.linalg.norm(Q-xyz(lo,la),axis=-1)/2));select=(L>=.95)&(dr<=radius)
  if not select.any():select=(L>=.50)&(dr<=radius)
  assert select.any()
  target=int(np.argmin(np.where(select,dr,np.inf)))
  if name=='C2-M':sector=(X<lo-6)&(Y>36)&(Y<62)
  elif name=='C4-P':sector=(X>lo-5)&(X<-55)&(Y<38)&(Y>15)
  else:sector=(X>lo+1)&(X<-30)&(Y>-55)&(Y<-20)
  source=((O>.95)&(dr>35)&sector).ravel();assert source.any()
  score=np.full(CH*CW,np.inf);prev=np.full(CH*CW,-1,np.int32);score[target]=0;heap=[(0.,target)];q=Q.reshape(-1,3);hf=h.ravel();end=-1
  while heap:
   v,i=heapq.heappop(heap)
   if score[i]!=v:continue
   if source[i]:end=i;break
   y,x=divmod(i,CW)
   for dy,dx in [(0,1),(0,-1),(1,0),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)]:
    yy=y+dy;xx=(x+dx)%CW
    if yy<0 or yy>=CH:continue
    j=yy*CW+xx;km=2*R*math.asin(min(1,float(np.linalg.norm(q[i]-q[j]))/2));up=max(0,hf[i]-hf[j]);cost=km*(1+up/650+.28*(hf[i]+hf[j])/4000);v1=v+cost
    if v1<score[j]:score[j]=v1;prev[j]=i;heapq.heappush(heap,(v1,j))
  assert end>=0
  path=[end];i=end
  while prev[i]>=0:i=int(prev[i]);path.append(i)
  path=np.array(path,np.int32);ys,xs=np.divmod(path,CW);coords=np.c_[lon[xs],lat[ys]];q=Q[ys,xs]
  seg=2*R*np.arcsin(np.clip(np.linalg.norm(np.diff(q,axis=0),axis=-1)/2,0,1));cum=np.r_[0,np.cumsum(seg)];tang=np.zeros((len(path),2))
  for k in range(len(path)):
   a0=max(0,k-2);a1=min(len(path)-1,k+2);dx=(coords[a1,0]-coords[a0,0]+180)%360-180;dy2=coords[a1,1]-coords[a0,1];v=np.array([dx*math.cos(math.radians(coords[k,1])),dy2]);tang[k]=v/max(np.linalg.norm(v),1e-9)
  dd,ii=cKDTree(q).query(Q.reshape(-1,3),workers=2);dd=(2*R*np.arcsin(np.minimum(dd/2,1))).reshape(CH,CW);ii=ii.reshape(CH,CW)
  weight=np.exp(-.5*(dd/width)**2)*(.50+.50*np.clip((cum[-1]-cum[ii])/50,0,1))
  for j,v in enumerate(weights):U[j]+=speed*v*weight*tang[ii,0];V[j]+=speed*v*weight*tang[ii,1]
  plans.append({'id':name,'path_lon_lat':coords.tolist(),'path_length_km':float(cum[-1]),'path_max_land_elevation_m':float(h[ys,xs].max()),'source_lon_lat':coords[0].tolist(),'target_lon_lat':coords[-1].tolist()})
 return U,V,plans
coupled=mode!='W53';final_mode=mode=='W58'
corridor_u,corridor_v,plans=make_corridors() if final_mode else (np.zeros_like(ocean_adjustment),np.zeros_like(land_adjustment),[])
fields=[];gate_diagnostics=[]
# W111 freeze: use W53 continental attenuation 110 km, representative equal-area cell length,
# and existing general pressure wind cap/gain (3/1.3) as non-fitted thermal response scales.
gate_length_km=110.;gate_sigma=gate_length_km/np.sqrt(4*np.pi*R**2/(CH*CW));gate_thermal_scale=3/1.3
for j,center in enumerate([0,14,28,42]):
 days=np.arange(center-7,center+7)
 il=np.mean([sun(day-2)[0] for day in days],axis=0);io=np.mean([sun(day-5)[0] for day in days],axis=0)
 tland=29-54*np.sin(phi)**2+(90+60*continental)*(il-annual)-6.0*h/1000
 tsea=28-44*np.sin(phi)**2+48*(io-annual)
 if coupled:
  tsea+=ocean_adjustment[j];tland+=land_adjustment[j]
 if final_mode:
  tland+=5.8*g(np.abs(Y),52,24)*(1-np.exp(-np.abs(Y)/15));tland+=.20*np.exp(-dist/180)*np.maximum(tsea-tland,0)*(np.abs(Y)>30)
 T=L*tland+(1-L)*tsea
 itcz=9*np.sin(2*np.pi*center/56)+3.0*np.sin(np.radians(X*2))*L
 p=Y-itcz;ab=np.abs(p)
 u=-5*g(ab,15,14)+8*g(ab,47,13)-3*g(np.abs(Y),76,10)
 v=-3*np.tanh(p/10)*g(ab,17,15)+1.7*np.tanh(Y/8)*g(ab,46,13)-1.4*np.tanh(Y/8)*g(np.abs(Y),76,10)
 therm=ndimage.gaussian_filter((tland-tsea)*L,(2,3),mode=('nearest','wrap'))
 gx=(np.roll(therm,-1,1)-np.roll(therm,1,1))*.5;gy=np.zeros_like(therm);gy[1:-1]=(therm[:-2]-therm[2:])*.5
 u+=np.clip(1.3*gx,-3,3);v+=np.clip(1.3*gy,-3,3)
 monsoon=([.13,1.10,.29,-.95][j] if final_mode else np.sin(2*np.pi*center/56))*g(X,85,29)*g(Y,16,19)
 monsoon*=monsoon_scale
 # Old additional G01 forcing direction, gated by broad land-sea thermal contrast gradient.
 # Keep W58 season multipliers and latitude/longitude envelope exactly as originally fixed.
 gate=np.ones_like(L)
 if wind_mode=='thermal-directed':
  anomaly=ndimage.gaussian_filter((tland-tsea)*L,(gate_sigma,gate_sigma),mode=('nearest','wrap'))
  grad_e=(np.roll(anomaly,-1,1)-np.roll(anomaly,1,1))/(2*ew)
  grad_n=-np.gradient(anomaly,axis=0)/(np.abs(np.gradient(np.radians(Y),axis=0))*R)
  norm=np.hypot(grad_e,grad_n)
  direction=np.sign([.13,1.10,.29,-.95][j]);speed=np.hypot(3.3,8.5)
  align=np.clip(direction*(3.3*grad_e+8.5*grad_n)/(speed*np.maximum(norm,1e-15)),0,1)
  strength=np.tanh(gate_length_km*norm/gate_thermal_scale)
  gate=align*strength
  assert np.isfinite(gate).all() and np.min(gate)>=0 and np.max(gate)<=1
 old_monsoon=monsoon.copy()
 monsoon*=gate
 gate_diagnostics.append(dict(season=j,old_global_abs_G01_amplitude=float(np.abs(old_monsoon).sum()),new_global_abs_G01_amplitude=float(np.abs(monsoon).sum()),G01_weighted_gate=float((np.abs(old_monsoon)*gate).sum()/np.abs(old_monsoon).sum()),gate_p05_p50_p95=np.percentile(gate,[5,50,95]).tolist(),nonzero_gate_cells=int((gate>0).sum())))
 v+=8.5*monsoon;u+=3.3*monsoon
 eastmon=np.sin(2*np.pi*center/56)*g(X,120,13)*g(Y,29,17)
 u-=3.0*eastmon;v+=2.0*eastmon
 if final_mode:u+=corridor_u[j];v+=corridor_v[j]
 wz=np.where(u>=0,np.roll(h,1,1),np.roll(h,-1,1));nz=np.vstack([h[:1],h[:-1]]);sz=np.vstack([h[1:],h[-1:]])
 vz=np.where(v>=0,sz,nz);uplift=np.maximum(0,h-wz)*np.abs(u)+np.maximum(0,h-vz)*np.abs(v)
 oro=np.clip(uplift/18000,0,.13)*oro_scale
 loss=np.clip(.007+.026*g(p,0,12)+.020*g(ab,51,16)+oro*L,.006,.18) if coupled else np.clip(.009+.032*g(p,0,12)+.023*g(ab,51,16)+oro*L,.007,.18)
 flows=np.stack([np.maximum(u,0)/ew,np.maximum(-u,0)/ew,np.maximum(v,0)/northdist,np.maximum(-v,0)/southdist]);flows[2,0]=0;flows[3,-1]=0
 flows*=np.minimum((.78 if coupled else .82)/np.maximum(flows.sum(axis=0),1e-9),3.5)
 if coupled:flows+=diffusion;flows[2,0]=0;flows[3,-1]=0
 assert flows.sum(0).max()<=1+1e-12
 pf=np.zeros_like(flows);front=np.zeros_like(L)
 if final_mode:
  edge=.46*np.clip((np.abs((Y[:-1]+Y[1:])/2)-49)/10,0,1);pf[2,1:]=edge;pf[3,:-1]=edge;assert pf.sum(0).max()<=.92+1e-12
  ts=ndimage.gaussian_filter(T,(2,2),mode=('nearest','wrap'));us=ndimage.gaussian_filter(u,(2,2),mode=('nearest','wrap'));vs=ndimage.gaussian_filter(v,(2,2),mode=('nearest','wrap'))
  ddy=np.abs(np.gradient(np.radians(Y),axis=0))*R;tx=(np.roll(ts,-1,1)-np.roll(ts,1,1))/(2*ew);ty=-np.gradient(ts,axis=0)/ddy
  gradient=100*np.hypot(tx,ty);convergence=100*np.maximum(0,-(np.roll(us,-1,1)-np.roll(us,1,1))/(2*ew)+np.gradient(vs,axis=0)/ddy)
  mid=np.clip((np.abs(Y)-30)/6,0,1)*np.clip((70-np.abs(Y))/10,0,1);front=.024*mid*L*np.clip(gradient/3,0,1)*np.clip(convergence/3,0,1);loss=np.maximum(.006,loss-.005*mid*O*(1-np.clip(convergence/3,0,1)))
 fields.append(dict(T=T,tland=tland,tsea=tsea,u=u,v=v,loss=loss,flows=flows,polarmix=pf,front=front))
# Global native mass conservation, original transfer operation order and model-year time.
def transfer(q,f):
 e,w,n,s=q*f;a=q-e-w-n-s;a+=np.roll(e,1,1)+np.roll(w,-1,1);a[:-1]+=n[1:];a[1:]+=s[:-1];return a
def stack(k):return np.stack([f[k] for f in fields])
pinned_fields=out/'thermal-wind-fields.npz'
np.savez_compressed(pinned_fields,temperature=stack('T'),tland=stack('tland'),tsea=stack('tsea'),wind_e=stack('u'),wind_n=stack('v'),land_fraction=L,ocean_fraction=O,inland_fraction=J)
(out/'wind-gate-review.json').write_text(json.dumps({'wind_mode':wind_mode,'scale_length_km':gate_length_km,'gaussian_sigma_coarse_cells':gate_sigma,'thermal_scale_C':gate_thermal_scale,'seasons':gate_diagnostics},indent=2)+'\n')
print('fields ready',mode,sha(pinned_fields),flush=True)
if mode=='W53':sys.exit(0)
vapor=np.zeros_like(L);soil=15*L;snow=np.zeros_like(L);vegetation=np.where(L>0,.15,0.);results=[];checks=[]
for yr in range(3):
 for j,F in enumerate(fields):
  ini_at=float(vapor.sum());ini_ls=float((soil+snow).sum());tot={k:np.zeros_like(L) for k in ['P','land_P','ocean_P','inland_P','ocean_E','land_E','snowfall','melt','runoff']}
  # eo, thermal and snow fraction are fixed per season; precompute exact expression with unchanged arithmetic.
  eo=1.25*ocean_evap_scale*O*np.clip(.65+.12*np.maximum(F['tsea'],0),.15,4.2)
  thermal=np.clip((F['tland']+3)/22,0,1);frac=np.clip((1-F['tland'])/3,0,1)
  moisture_denom=3.5*np.exp(np.clip(F['T'],-45,40)*.035)
  for t in range(128):
   moist=np.clip(soil/np.maximum(25*L,1e-12),0,1);vegetation+=.025*(thermal*moist*(L>0)-vegetation)
   el=np.minimum(soil,L*np.clip(.10+.038*np.maximum(F['tland'],0)+.65*vegetation,.08,2.2));soil-=el;vapor+=eo+el
   vapor=transfer(transfer(vapor,F['flows']),F['flows'])
   if final_mode:vapor=transfer(transfer(transfer(vapor,F['polarmix']),F['polarmix']),F['polarmix'])
   if final_mode:
    moisture_factor=np.clip(vapor/moisture_denom,0,1);effective_loss=np.minimum(F['loss']+.016*L*vegetation*thermal+F['front']*moisture_factor,.24)
   else:effective_loss=np.minimum(F['loss']+.016*L*vegetation*thermal,.24)
   precip=vapor*effective_loss;vapor-=precip
   lp=precip*L;op=precip*O;jp=precip*J;sn=lp*frac;snow+=sn
   melt=np.minimum(snow,L*np.maximum(F['tland'],0)*.22);snow-=melt;soil+=lp-sn+melt
   cap=(55+80*vegetation)*L;run=np.maximum(soil-cap,0)+np.minimum(soil,cap)*.004;soil-=run
   for k,aa in [('P',precip),('land_P',lp),('ocean_P',op),('inland_P',jp),('ocean_E',eo),('land_E',el),('snowfall',sn),('melt',melt),('runoff',run)]:tot[k]+=aa
  at=float(vapor.sum())-ini_at;ls=float((soil+snow).sum())-ini_ls;sums={k:float(a.sum()) for k,a in tot.items()}
  aerr=sums['ocean_E']+sums['land_E']-sums['P']-at;lerr=sums['land_P']-sums['land_E']-sums['runoff']-ls;split=sums['P']-sums['land_P']-sums['ocean_P']-sums['inland_P']
  minstate=float(min(vapor.min(),soil.min(),snow.min()));assert abs(aerr)<1e-6 and abs(lerr)<1e-6 and abs(split)<1e-6 and minstate>=-1e-9
  checks.append({'year':yr+1,'season':j,'atmosphere_residual_mm_cell':aerr,'land_residual_mm_cell':lerr,'precip_partition_residual_mm_cell':split,'min_storage':minstate,'sums':sums,'vapor_change':at,'land_storage_change':ls})
  if yr==2:results.append(dict(**tot,at_change=at,land_storage_change=ls))
  print('cycle',yr+1,'season',j,'mass_error',aerr,lerr,flush=True)
P=np.stack([f['P'] for f in results]);annual_run=sum(f['runoff'] for f in results)/np.maximum(L,1e-12)
T=stack('T');outnpz=out/'climate-candidate.npz'
arrays=dict(temperature=T,land_temperature=stack('tland'),sea_temperature=stack('tsea'),precip=P,wind_e=stack('u'),wind_n=stack('v'),runoff_land_mm=annual_run,land_fraction=L,ocean_fraction=O,inland_fraction=J,land_P=np.stack([f['land_P'] for f in results]),land_E=np.stack([f['land_E'] for f in results]),ocean_P=np.stack([f['ocean_P'] for f in results]),inland_P=np.stack([f['inland_P'] for f in results]),ocean_E=np.stack([f['ocean_E'] for f in results]),runoff=np.stack([f['runoff'] for f in results]),snowfall=np.stack([f['snowfall'] for f in results]),melt=np.stack([f['melt'] for f in results]),green_proxy=vegetation,final_soil_mm_cell=soil,final_snow_mm_cell=snow)
np.savez_compressed(outnpz,**arrays)
print('climate ready',sha(outnpz),flush=True)
# Original W55 target criteria and five contrasts; new regions measured separately, no forced target tuning.
targets=[
 ('C1-S','C1南部季節雨平野',82,21,45,{'p':(700,2400),'warm':(20,40),'summer_winter_ratio':(2,1000)}),
 ('C1-P','C1北側高原',82,38,40,{'p':(0,600),'cold':(-65,0)}),
 ('C1-I','C1東方温帯群島',131.4,34.5181,32,{'p':(600,2400),'warm':(15,32),'cold':(-10,15)}),
 ('C1-N','C1北方森林',100,61,45,{'p':(200,1200),'warm':(10,25),'cold':(-55,0)}),
 ('C2-M','C2中部河川平野',20.52,51.26,45,{'p':(450,1400),'warm':(12,30),'cold':(-20,10)}),
 ('C2-S','C2南部温暖半島',22,38,32,{'p':(300,1400),'warm':(20,38),'cold':(-5,18)}),
 ('C3-T','C3中央熱帯森林',7.8,6.51,55,{'p':(1200,4000),'p_min':(120,1500),'cold':(18,40)}),
 ('C3-D','C3北部乾燥域',8,24,50,{'p':(0,350),'warm':(20,45)}),
 ('C3-S','C3南方草原',20,-24,45,{'p':(300,1200),'warm':(18,38)}),
 ('C4-P','C4中央大平原',-100,43,60,{'p':(300,1200),'warm':(15,35),'cold':(-30,8)}),
 ('C4-W','C4西側高山',-118,49,45,{'cold':(-50,0),'warm':(-10,24)}),
 ('C5-T','C5熱帯大流域森林',-56.64,-10.99,55,{'p':(1200,4000),'p_min':(120,1500),'cold':(18,40)}),
 ('C5-S','C5南部草原',-63,-38,45,{'p':(250,1000),'warm':(12,30)}),
 ('C6-D','C6内陸乾燥盆地',82,-27,45,{'p':(0,350),'warm':(18,40)}),
 ('C6-E','C6東岸生活圏',102,-26,35,{'p':(500,1800),'warm':(18,38)}),
 ('C7-I','C7氷床内陸',-6,-85.815,40,{'warm':(-60,0),'p':(10,400)}),
 ('C7-C','C7沿岸露岩',60,-63,30,{'warm':(-10,12),'p':(20,800)})]
contrasts=[('G01 wetter','C1-S','C1-P','p',2.),('C3 tropical wetter','C3-T','C3-D','p',3.),('C6 east wetter','C6-E','C6-D','p',1.5),('C7 coast warmer','C7-C','C7-I','warm_difference',5.),('C4 range colder','C4-P','C4-W','warm_difference',3.)]
def vals(ts,ps):return {'p':float(sum(ps)),'p_min':float(min(ps)),'warm':float(max(ts)),'cold':float(min(ts)),'summer_winter_ratio':float(ps[1]/max(ps[3],.1))}
def sample(tt,pp,lf):
 rows=[]
 for key,name,lo,la,rad,spec in targets:
  q=2*R*np.arcsin(np.clip(np.linalg.norm(Q-xyz(lo,la),axis=-1)/2,0,1));sel=(q<=rad)&(lf>=.5);assert sel.any()
  ts=[float(np.average(a[sel],weights=lf[sel])) for a in tt];ps=[float(np.average(a[sel],weights=lf[sel])) for a in pp];vv=vals(ts,ps)
  ch={k:bool(a<=vv[k]<=b) for k,(a,b) in spec.items()};rows.append(dict(id=key,name=name,criteria=spec,cells=int(sel.sum()),T_seasons_C=ts,P_seasons_mm=ps,values=vv,checks=ch,passed=all(ch.values())))
 by={a['id']:a['values'] for a in rows};cc=[]
 for name,a,b,k,val in contrasts:
  actual=by[a]['p']/max(by[b]['p'],.1) if k=='p' else by[a]['warm']-by[b]['warm'];cc.append(dict(name=name,threshold=val,actual=actual,passed=bool(actual>=val)))
 return rows,cc
old=np.load(oldarg);source_hashes['old_W58']=sha(oldarg);oldr,oldc=sample(old['temperature'],old['precip'],old['land_fraction']);newr,newc=sample(T,P,L)
owner=np.load(src/'territorial-allocation-candidate.npz')['territorial_index_candidate'];rr,cc=np.where(land&~Lnative);country=[]
for name,code in [('ARE',260),('QAT',261),('KWT',262),('OMN',264),('PSX',255)]:
 sy,sx=np.where(owner==code);assert len(sy)>0 and land[sy,sx].all()
 # Native land temperature from common tland at block plus original lapse delta for local cell height.
 ty,tx=sy//5,sx//5;ts=arrays['land_temperature'][:,ty,tx]-.006*(height[sy,sx]-h[ty,tx]);ps=P[:,ty,tx]
 country.append(dict(reference=name,cells=int(len(sy)),mean_T_C=ts.mean(1).tolist(),mean_precip_mm=ps.mean(1).tolist(),coldest_native_C=float(ts.min()),hottest_native_C=float(ts.max()),annual_precip_mm_p05_p50_p95=np.percentile(ps.sum(0),[5,50,95]).tolist(),mean_runoff_mm_model_season=(arrays['runoff'][:,ty,tx]/L[ty,tx]).mean(1).tolist(),status='climate design comparison; no local measured climate or resource supply proof'))
report=dict(controls=controls,wind_gate_diagnostics=gate_diagnostics,base_source_commit='aa8ecba2129afb25c3882a1d97a33017a1e7f6af',status='global 300x600 conservative illustrative atmosphere box-model recomputed with new topography, new W54 ocean adjustment and W57 path candidate; not dynamical forecast, final tuning or gameplay-day conversion',mode=mode,source_hashes=source_hashes,output_sha256=sha(outnpz),native_height_sha256=hashlib.sha256(height.tobytes()).hexdigest(),native_land_cells=int(land.sum()),native_ocean_cells=int(ocean.sum()),native_inland_cells=int(water.sum()),model_years=3,season_steps=128,mass_checks=checks,maximum_atmosphere_residual_mm_cell=max(abs(a['atmosphere_residual_mm_cell']) for a in checks),maximum_land_residual_mm_cell=max(abs(a['land_residual_mm_cell']) for a in checks),maximum_precip_partition_residual_mm_cell=max(abs(a['precip_partition_residual_mm_cell']) for a in checks),old_region_pass=sum(x['passed'] for x in oldr),new_region_pass=sum(x['passed'] for x in newr),old_contrast_pass=sum(x['passed'] for x in oldc),new_contrast_pass=sum(x['passed'] for x in newc),old_regions=oldr,new_regions=newr,old_contrasts=oldc,new_contrasts=newc,new_countries=country,proposed_corridors=plans,global_fields_minmax={'temperature_C':[float(T.min()),float(T.max())],'annual_precip_mm':[float(P.sum(0).min()),float(P.sum(0).max())]})
(out/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:report[k] for k in ['old_region_pass','new_region_pass','new_contrast_pass','maximum_atmosphere_residual_mm_cell','maximum_land_residual_mm_cell','new_countries']},ensure_ascii=False),flush=True)


