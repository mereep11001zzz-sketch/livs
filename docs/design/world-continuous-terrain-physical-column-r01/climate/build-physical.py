#!/usr/bin/env python3
"""W116 prescribed-flow physical humidity column experiment; not a dynamical atmosphere."""
import os,sys,math,json,hashlib,pathlib,importlib.util,numpy as np
from scipy.spatial import cKDTree
P=pathlib.Path;case=sys.argv[1];forcing=P(sys.argv[2]);src=P(sys.argv[3]);patcharg=sys.argv[4];out=P(sys.argv[5]);out.mkdir(parents=True,exist_ok=True)
module=P(sys.argv[6]);spec=importlib.util.spec_from_file_location('column',module);col=importlib.util.module_from_spec(spec);spec.loader.exec_module(col)
assert case in ('P','PF')
sha=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
ah=lambda a:hashlib.sha256(np.asarray(a).tobytes()).hexdigest()
DT=21600.;R=1250000.;H,W=300,600;NH,NW=1500,3000
G=col.G;CE=.0012;MIX=86400.;SOILCAP=100.;DRAIN=7*86400.;LV=2.5e6
s=np.load(src/'elevation-candidate.npz');height=s['height_m'].copy();land0=s['landmask'].copy();island=np.load(src/'island-patch.npz');a,b,c,d=island['crop'];height[a:b,c:d]=island['height_m'];land0[a:b,c:d]=island['landmask']
z=np.load(src/'terrain-C-patch.npz');height[z['rows'],z['cols']]=z['height_m']
for f in [src/'L-from-C-height-patch.npz',P('/tmp/livs-w111-terrain/D-from-L-height-patch.npz')]+([P(patcharg)] if patcharg!='-' else []):
 z=np.load(f)
 if z['height_m'].shape==height.shape:height=z['height_m'].copy()
 else:height.ravel()[z['cell_id']]=z['height_m']
z=np.load(src/'combined-land-topology.npz');land=z['landmask'];ocean=z['largest_ocean_4near'];inland=~(land|ocean)
agg=lambda a:a.reshape(H,5,W,5).mean((1,3),dtype=np.float64)
L,O,J=agg(land),agg(ocean),agg(inland);h=agg(np.where(land,height,0))/np.maximum(L,1e-12)
z=np.load(forcing);QF={k:z[k] for k in z.files}
for n,f in [('land_fraction',L),('ocean_fraction',O),('inland_fraction',J)]:assert np.array_equal(f,QF[n])
assert np.all(height[land]>0) and np.allclose(L+O+J,1)
X,Y=np.meshgrid((np.arange(W)+.5)*360/W-180,np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H)))
lon=np.radians(X);lat=np.radians(Y);xyz=lambda lo,la:np.stack([np.cos(la)*np.cos(lo),np.cos(la)*np.sin(lo),np.sin(la)],axis=-1)
Q=xyz(lon,lat);east=np.stack([-np.sin(lon),np.cos(lon),np.zeros_like(lon)],axis=-1)
north=np.stack([-np.sin(lat)*np.cos(lon),-np.sin(lat)*np.sin(lon),np.cos(lat)],axis=-1)
def remap_plan(u,v,dt=DT):
 speed=np.hypot(u,v);a=speed*dt/R;direction=(u[...,None]*east+v[...,None]*north)/np.maximum(speed[...,None],1e-30)
 target=Q*np.cos(a)[...,None]+direction*np.sin(a)[...,None]
 x=(np.arctan2(target[...,1],target[...,0])+np.pi)*W/(2*np.pi)-.5
 y=np.clip((1-target[...,2])*H/2-.5,0,H-1)
 i0=np.floor(y).astype(np.int32);j0=np.floor(x).astype(np.int32);fy=y-i0;fx=x-j0
 ii=np.minimum(i0+1,H-1)
 ids=np.stack([i0*W+j0%W,i0*W+(j0+1)%W,ii*W+j0%W,ii*W+(j0+1)%W]).reshape(4,-1)
 wt=np.stack([(1-fy)*(1-fx),(1-fy)*fx,fy*(1-fx),fy*fx]).reshape(4,-1)
 assert np.all(wt>=0) and np.max(abs(wt.sum(0)-1))<1e-12
 return ids,wt
def transport(a,plan):
 ids,wt=plan;flat=a.ravel();ans=np.zeros(H*W)
 for i in range(4):ans+=np.bincount(ids[i],weights=flat*wt[i],minlength=H*W)
 return ans.reshape(H,W)
def pull(a,plan):
 ids,wt=plan;return (a.ravel()[ids]*wt).sum(0).reshape(H,W)
# Fixed positive and exact mass remap; seam/poles remainders tested with nonzero migration.
ramp=(np.arange(H*W)%11+1.).reshape(H,W);zero=np.zeros((H,W))
ident=transport(ramp,remap_plan(zero,zero));assert np.max(abs(ident-ramp))<1e-9
wild=transport(ramp,remap_plan(np.full_like(zero,17.),np.full_like(zero,8.)))
assert wild.min()>=0 and abs(wild.sum()-ramp.sum())<1e-6
tests={'zero_wind_identity_max':float(np.max(abs(ident-ramp))),'nonzero_global_mass_residual':float(wild.sum()-ramp.sum()),'nonzero_min':float(wild.min())}
fields=[];fdiag=[]
for i in range(4):
 T=QF['temperature'][i];tl=QF['tland'][i];ts=QF['tsea'][i];u=QF['wind_e'][i];v=QF['wind_n'][i];uu=QF['upper_wind_e'][i];vv=QF['upper_wind_n'][i]
 B=col.build_column(T,L,h,native_height_m=height,native_land=land,tland_C=tl,tsea_C=ts)
 ps=B['surface_pressure_Pa'];m=B['air_mass_kg_m2'];cap=B['capacity_mm'];Tk=B['temperature_K'];zi=B['height_interfaces_m'];thick=zi[1]-zi[0];assert np.all(thick>0)
 assert np.max(np.abs(m.sum(0)-ps*.7/G))<1e-8
 a=remap_plan(u,v);b=remap_plan(uu,vv)
 advmass=np.stack([transport(m[0],a),transport(m[1],b)])
 assert abs(advmass.sum()-m.sum())<1e-5
 air_res=advmass.sum(0)-m.sum(0)
 # Orographic along-flow positive climb, using mean cell terrain and geometry, not rain goals.
 rise=np.maximum(pull(h*L,a)-h*L,0.)
 # Equal air mass exchange: explicit time-scale mixing and terrain-lift proxy; no dry-air vertical diagnosis solved.
 mixfrac=1-np.exp(-DT/MIX-rise/np.maximum(thick,1.))
 mixmass=np.minimum(m[0],m[1])*mixfrac
 p_land=col.pressure_ground(tl+273.15,h)
 qsea=col.qsat(ts+273.15,np.full_like(ts,col.P0),phase='liquid')*.98
 qland=col.qsat(tl+273.15,p_land)
 rho_o=col.P0/(col.RD*(ts+273.15));rho_l=p_land/(col.RD*(tl+273.15))
 speed=np.hypot(u,v)
 eo_coeff=DT*CE*speed*rho_o*O;el_coeff=DT*CE*speed*rho_l*L
 fields.append((B,a,b,mixmass,qsea,qland,eo_coeff,el_coeff,T,tl,ts,air_res))
 fdiag.append({'season':i,'surface_pressure_Pa_min_max':[float(ps.min()),float(ps.max())],'layer_air_mass_kg_m2_min_max':[[float(x.min()),float(x.max())]for x in m],'capacity_mm_min_max':[[float(x.min()),float(x.max())]for x in cap],'dry_mass_remap_global_residual':float(advmass.sum()-m.sum()),'prescribed_air_mass_continuity_relative_abs_p50_p95_p99_max':np.percentile(abs(air_res)/m.sum(0),[50,95,99,100]).tolist(),'mix_fraction_min_max':[float(mixfrac.min()),float(mixfrac.max())],'native_25_subcolumn_aggregation':True})
 print('column prepared',i,fdiag[-1]['capacity_mm_min_max'],flush=True)
# Water reservoirs are named kg m^-2 of whole cell area (= mm). Air mass is prescribed, not time-evolved.
water=fields[0][0]['capacity_mm']*.5
soil=40.*L;snow=np.zeros_like(L);veg=np.where(L>0,.15,0.)
results=[];checks=[]
for yr in range(3):
 for si,F in enumerate(fields):
  B,a,b,mixmass,qsea,qland,ecoc,eclc,T,tl,ts,air_res=F
  m=B['air_mass_kg_m2'];cap=B['capacity_mm'];Tk=B['temperature_K']
  init=water.copy();ls0=float((soil+snow).sum());q0=float(water.sum());tot={n:np.zeros_like(L) for n in ['P','land_P','ocean_P','inland_P','ocean_E','land_E','snowfall','melt','runoff','lo_cond','hi_cond','virga','exchange_up','exchange_down','latent']};mx=0.;mxt=0.;mxs=0.;minstate=0.;maxsat=0.
  for step in range(56):
   qbefore=float(water.sum());lbefore=float((soil+snow).sum());lo=water[0]/m[0]
   # Surface bulk mass flux, sea/land split; inland evaporation omitted in this prototype.
   eo=ecoc*np.maximum(qsea-lo,0)
   liquid=np.clip((tl+1)/2,0,1);moist=np.clip(soil/np.maximum(SOILCAP*L,1e-12),0,1)
   el=np.minimum(soil,eclc*np.maximum(qland-lo,0)*moist*liquid)
   soil-=el;water[0]+=eo+el
   bfr=float(water.sum());water=np.stack([transport(water[0],a),transport(water[1],b)])
   mxt=max(mxt,abs(float(water.sum())-bfr))
   # Equal-air-mass exchange transfers vapor proportionally; exact net cancellation.
   up=water[0]/m[0]*mixmass;down=water[1]/m[1]*mixmass
   water[0]+=down-up;water[1]+=up-down;assert water.min()>=-1e-9
   water=np.maximum(water,0.)
   cc=col.condense(water,cap,m,Tk);vap=cc['vapour_mm'];cond=cc['condensate_mm']
   virga=np.minimum(cond[1],np.maximum(0,cap[0]-vap[0]));vap[0]+=virga
   P=cond[0]+cond[1]-virga;water=vap;maxsat=max(maxsat,float(np.max(water/cap)))
   lp=P*L;op=P*O;jp=P*J;sn=lp*np.clip((1-tl)/2,0,1);snow+=sn
   melt=np.minimum(snow,L*3*np.maximum(tl,0)*DT/86400);snow-=melt;soil+=lp-sn+melt
   overflow=np.maximum(soil-SOILCAP*L,0);soil-=overflow
   drain=soil*(1-np.exp(-DT/DRAIN));soil-=drain;run=overflow+drain
   target=np.clip((tl+3)/22,0,1)*np.clip(soil/np.maximum(SOILCAP*L,1e-12),0,1)*(L>0);veg+=(1-np.exp(-DT/(14*86400)))*(target-veg)
   mn=min(float(water.min()),float(soil.min()),float(snow.min()),float(P.min()));minstate=min(minstate,mn)
   mx=max(mx,abs(qbefore+float((eo+el).sum())-float(P.sum())-float(water.sum())))
   mxs=max(mxs,abs(lbefore+float(lp.sum())-float(el.sum())-float(run.sum())-float((soil+snow).sum())))
   assert mn>=-1e-9 and maxsat<=1+1e-10 and max(mx,mxt,mxs)<1e-5
   for n,val in [('P',P),('land_P',lp),('ocean_P',op),('inland_P',jp),('ocean_E',eo),('land_E',el),('snowfall',sn),('melt',melt),('runoff',run),('lo_cond',cond[0]),('hi_cond',cond[1]),('virga',virga),('exchange_up',up),('exchange_down',down),('latent',cc['latent_J_m2'].sum(0)-virga*LV)]:tot[n]+=val
  sums={k:float(v.sum())for k,v in tot.items()}
  aerr=q0+sums['ocean_E']+sums['land_E']-sums['P']-float(water.sum())
  lerr=ls0+sums['land_P']-sums['land_E']-sums['runoff']-float((soil+snow).sum())
  sper=sums['P']-sums['land_P']-sums['ocean_P']-sums['inland_P']
  rain_identity=sums['P']-sums['lo_cond']-sums['hi_cond']+sums['virga']
  assert max(abs(aerr),abs(lerr),abs(sper),abs(rain_identity))<1e-5
  checks.append({'year':yr+1,'season':si,'atmosphere_residual_mm_cell':aerr,'land_residual_mm_cell':lerr,'precip_partition_residual_mm_cell':sper,'rain_origin_residual_mm_cell':rain_identity,'min_storage':minstate,'max_relative_saturation':maxsat,'max_per_step_atmosphere_residual':mx,'max_per_step_horizontal_mass_residual':mxt,'max_per_step_land_residual':mxs,'initial_water_mm_cell':q0,'final_water_mm_cell':float(water.sum()),'initial_land_water_mm_cell':ls0,'final_land_water_mm_cell':float((soil+snow).sum()),'sums':sums})
  if yr==2:results.append(dict(**tot,vapour_initial=init,vapour_final=water.copy()))
  print('physical cycle',yr+1,si,'P',sums['P'],'residual',aerr,lerr,'maxsat',maxsat,flush=True)
Pp=np.stack([q['P'] for q in results]);annual_run=sum(q['runoff'] for q in results)/np.maximum(L,1e-12)
arr=dict(temperature=QF['temperature'],land_temperature=QF['tland'],sea_temperature=QF['tsea'],precip=Pp,wind_e=QF['wind_e'],wind_n=QF['wind_n'],runoff_land_mm=annual_run,land_fraction=L,ocean_fraction=O,inland_fraction=J,land_P=np.stack([q['land_P'] for q in results]),land_E=np.stack([q['land_E'] for q in results]),ocean_P=np.stack([q['ocean_P'] for q in results]),inland_P=np.stack([q['inland_P'] for q in results]),ocean_E=np.stack([q['ocean_E'] for q in results]),runoff=np.stack([q['runoff'] for q in results]),snowfall=np.stack([q['snowfall'] for q in results]),melt=np.stack([q['melt'] for q in results]),green_proxy=veg,final_soil_mm_cell=soil,final_snow_mm_cell=snow)
assert len(arr)==21;np.savez_compressed(out/'climate-candidate.npz',**arr)
diag={n:np.stack([F[0][n]for F in fields])for n in ['surface_pressure_Pa','p_interfaces_Pa','height_interfaces_m','air_mass_kg_m2','temperature_K','pressure_mid_Pa','height_mid_m','capacity_mm','qsat_kgkg']}
diag.update({n:np.stack([q[n] for q in results])for n in ['vapour_initial','vapour_final','lo_cond','hi_cond','virga','exchange_up','exchange_down','latent']})
diag['prescribed_air_mass_residual_kg_m2']=np.stack([F[-1]for F in fields])
np.savez_compressed(out/'physical-column-diagnostics.npz',**diag)
print('physical arrays done',flush=True)
# Use old frozen W55/W110 sampling implementation for traceability, not physical acceptance.
RR=R/1000.;rxyz=lambda lo,la:xyz(np.radians(lo),np.radians(la))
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
  q=2*RR*np.arcsin(np.clip(np.linalg.norm(Q-rxyz(lo,la),axis=-1)/2,0,1));sel=(q<=rad)&(lf>=.5);assert sel.any()
  ts=[float(np.average(a[sel],weights=lf[sel])) for a in tt];ps=[float(np.average(a[sel],weights=lf[sel])) for a in pp];vv=vals(ts,ps)
  ch={k:bool(a<=vv[k]<=b) for k,(a,b) in spec.items()};rows.append(dict(id=key,name=name,criteria=spec,cells=int(sel.sum()),T_seasons_C=ts,P_seasons_mm=ps,values=vv,checks=ch,passed=all(ch.values())))
 by={a['id']:a['values'] for a in rows};cc=[]
 for name,a,b,k,val in contrasts:
  actual=by[a]['p']/max(by[b]['p'],.1) if k=='p' else by[a]['warm']-by[b]['warm'];cc.append(dict(name=name,threshold=val,actual=actual,passed=bool(actual>=val)))
 return rows,cc
newr,newc=sample(arr['temperature'],Pp,L)
normalized_r,normalized_c=sample(arr['temperature'],Pp*(365.25/56),L)
owner=np.load(src/'territorial-allocation-candidate.npz')['territorial_index_candidate'];country=[]
for name,code in [('ARE',260),('QAT',261),('KWT',262),('OMN',264),('PSX',255)]:
 sy,sx=np.where(owner==code);ty,tx=sy//5,sx//5
 ts=arr['land_temperature'][:,ty,tx]-.006*(height[sy,sx]-h[ty,tx]);ps=Pp[:,ty,tx]
 country.append(dict(reference=name,cells=int(len(sy)),mean_T_C=ts.mean(1).tolist(),mean_precip_mm=ps.mean(1).tolist(),mean_runoff_mm_model_season=(arr['runoff'][:,ty,tx]/L[ty,tx]).mean(1).tolist(),annual_365d_equiv_precip=float(ps.sum(0).mean()*(365.25/56))))
r={'case':case,'status':'Physical column prescribed flow pilot; 56-day actual simulation time; legacy gates only diagnostic; fixed wind/ground-temperature fields, no prognostic energy or pressure dynamics','controls':{'scheme':'physical_sigma_column','seconds_per_step':DT,'steps_per_season':56,'CE':CE,'mixing_tau_s':MIX,'source_forcing':str(forcing),'terrain_patch':str(patcharg)},'source_hashes':{'forcing':sha(forcing),'column_module':sha(module),'native_patch':None if patcharg=='-' else sha(patcharg)},'native_height_sha256':ah(height),'native_land_cells':int(land.sum()),'native_ocean_cells':int(ocean.sum()),'native_inland_cells':int(inland.sum()),'output_sha256':sha(out/'climate-candidate.npz'),'physical_column_sha256':sha(out/'physical-column-diagnostics.npz'),'model_years':3,'season_steps':56,'mass_checks':checks,'column_fields':fdiag,'synthetic_remap_tests':tests,'maximum_atmosphere_residual_mm_cell':max(abs(q['atmosphere_residual_mm_cell'])for q in checks),'maximum_land_residual_mm_cell':max(abs(q['land_residual_mm_cell'])for q in checks),'maximum_precip_partition_residual_mm_cell':max(abs(q['precip_partition_residual_mm_cell'])for q in checks),'new_region_pass':sum(q['passed']for q in newr),'new_contrast_pass':sum(q['passed']for q in newc),'new_regions':newr,'new_contrasts':newc,'normalized_diagnostic_not_gate':{'scale':365.25/56,'regions':normalized_r,'contrasts':normalized_c,'old17_pass_diagnostic':sum(q['passed']for q in normalized_r),'old5_pass_diagnostic':sum(q['passed']for q in normalized_c)},'new_countries':country,'physical_diagnostic_arrays':{k:{'shape':v.shape,'dtype':str(v.dtype),'decoded_sha256':ah(v)}for k,v in diag.items()}}
(out/'review.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
print('physical complete',case,r['new_region_pass'],r['new_contrast_pass'],r['normalized_diagnostic_not_gate']['old17_pass_diagnostic'],r['normalized_diagnostic_not_gate']['old5_pass_diagnostic'],flush=True)
