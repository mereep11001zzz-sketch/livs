"""W139 finite column water + moist enthalpy test with fixed/constrained old advection.
No momentum solution, radiation is explicit relaxation forcing, no country P multipliers."""
import numpy as np,json,time,hashlib,ctypes,runpy
from pathlib import Path
P=Path('w139-hydro');S=P/'source';d=runpy.run_path(str(P/'old-common.py'))
# Frozen exact W109 physics inputs, same W137 geographic new land definitions.
for key in ['x','fields','L','O','J','H','W','CH','CW','a','w','oldfrac','newfrac','Csoil','PET','phase','mc','gwcap','cellarea','advect','oldbase','Fland'] if False else ['x','fields','L','O','J','CH','CW','a','w','oldfrac','newfrac','Csoil','PET','phase','mc','gwcap','cellarea','advect','oldbase']:
 globals()[key]=d[key]
CD=1500.*1004.;LV=2500000.;CV=1850.;CL=4186.;LF=334000.
lib=ctypes.CDLL(str((S/'enthalpy-kernel.so').resolve()));nd=np.ctypeslib.ndpointer(dtype=np.float64,flags='C_CONTIGUOUS');lib.condense.argtypes=[nd,nd,nd,nd,nd,nd,ctypes.c_int]
def sat(t):
 u=np.clip(t,-80,60);e=611.2*np.exp(17.67*u/(u+243.5));return 1500*.622*e/(100000-e)
def adjust(H,V):
 T=np.empty_like(H);pr=np.empty_like(H);Hp=np.empty_like(H);cap=np.empty_like(H)
 lib.condense(H,V,T,pr,Hp,cap,H.size);return T,pr,Hp,cap
# Isolated parcel negative/positive test for exact mass, enthalpy and saturation.
tt=np.array([-15.,5.,20.,30.,50.,60.,20.]);vv=np.array([.1,2.,100.,20.,200.,5000.,30000.]);hh=(CD+CV*vv)*tt+LV*vv;orig=hh.copy();water=vv.copy();t,p,hp,cap=adjust(hh,vv)
assert np.max(np.abs(vv+p-water))<1e-10
assert np.max(np.abs(hh+hp-orig-cap))<1e-5
assert np.max(vv-sat(t))<1e-3
(P/'parcel-check.json').write_text(json.dumps(dict(initial_T_C=tt.tolist(),initial_vapor_mm=water.tolist(),final_T_C=t.tolist(),final_vapor_mm=vv.tolist(),precip_mm=p.tolist(),cap_external_heat_J_m2=cap.tolist(),mass_max_error_mm=float(np.max(abs(vv+p-water))),enthalpy_max_error_J_m2=float(np.max(abs(hh+hp-orig-cap))),saturation_excess_max_mm=float(max(0,np.max(vv-sat(t))))),indent=2))
init=np.load(S/'legacy-end-state.npz');initial={k:init[k] for k in init.files}
balanced=np.load(S/'balanced-flows.npz')['flows']
# W137 shortwave energy cap in fixed 14-day mapping; use T anomaly for snow phase and degree-day cap.
w137=np.load('w137-hydro/regional-snow-arrays.npz');energy14=w137['energy14_J_m2_per_step']/LF
Fland=oldfrac
def run(name,mode,steps):
 dt=128/steps
 V=initial['vapor'].copy();soil=initial['soil']*(1-(L-Fland)/np.maximum(L,1e-12));snow=initial['snow']*(1-(L-Fland)/np.maximum(L,1e-12));veg=initial['veg'].copy()
 ns=np.full(len(a),20.);nn=np.zeros(len(a));ng=np.zeros(len(a));T=fields[0]['T'].copy(); Hm=(CD+CV*V)*T+LV*V
 # Initial atmosphere inherits old W109 vapor, not new H; deliberately diagnose initial cap correction.
 init_v=float(V.sum());init_h=float(Hm.sum());out=[];report=[];caps=0;maxpre=-1.;maxloc=None;first={};maxpost=0.
 for j,F in enumerate(fields):
  v0=float(V.sum());h0=float(Hm.sum());soil0=soil+snow;ns0=(ns+nn+ng).copy();s0=float(soil0.sum()+np.sum(ns0*newfrac))
  snow0=float(snow.sum()+np.sum(nn*newfrac));tot={k:np.zeros_like(L) for k in ['precip','land_P','ocean_P','inland_P','ocean_E','land_E','snowfall','melt','runoff','air_temperature_sum','vapor_end','external_heat_J_m2','cap_heat_J_m2','evap_energy_J_m2','precip_energy_J_m2']}
  subcycles=max(1,int(np.ceil(dt)));flow=(balanced[j] if mode=='balanced' else F['flows'])*dt/subcycles;pf=F['polarmix']*dt/subcycles
  terr=0.;herr=0.;maxS=0.;minState=1e10
  # thermal exchange relaxation 1 physical-day tau relative to 14-day per season, not observed radiation.
  rad_frac=1.-np.exp(-14./steps/1.)
  for it in range(steps):
   anomaly=T-F['T'];landT=F['tland']+anomaly
   thermal=np.clip((landT+3)/22,0,1)
   moist=np.clip(soil/np.maximum(25*Fland,1e-12),0,1);veg+=.025*dt*(thermal*moist*(Fland>0)-veg)
   el=np.minimum(soil,Fland*np.clip(.1+.038*np.maximum(landT,0)+.65*veg,.08,2.2)*dt);soil-=el
   et=np.minimum(ns,PET[:,j]/steps*np.minimum(1,ns/(.35*Csoil)));ns-=et;el.ravel()[a]+=et*newfrac
   eo=F['eo']*dt
   # evaporation water brings actual vapor enthalpy, surface pays required source energy.
   eH=eo*(LV+CV*F['tsea'])+el*(LV+CV*landT);V+=eo+el;Hm+=eH
   T=(Hm-LV*V)/(CD+CV*V)
   # move vapor + its sensible/latent enthalpy conservatively; dry air column fixed locally.
   Hv=V*(LV+CV*T);Hd=Hm-Hv;vv=float(V.sum());hh=float(Hv.sum());
   for sub in range(subcycles):V=advect(V,flow,pf);Hv=advect(Hv,flow,pf)
   Hm=Hd+Hv
   terr=max(terr,abs(float(V.sum())-vv));herr=max(herr,abs(float(Hv.sum())-hh))
   T=(Hm-LV*V)/(CD+CV*V)
   # external temperature relaxation BEFORE instantaneous condensation. Heat source/sink explicit.
   Q=(CD+CV*V)*(F['T']-T)*rad_frac;Hm+=Q
   T=(Hm-LV*V)/(CD+CV*V)
   ex=np.maximum(V-sat(T),0);value=float(ex.max());ii=int(np.argmax(ex));yy,xx=divmod(ii,CW)
   if value>maxpre:maxpre=value;maxloc=dict(season=j,step=it+1,index=ii,lat=float(d['lat'][yy]),lon=float(d['lon'][xx]),pre_adjust_excess_mm=value,vapor_mm=float(V[yy,xx]),T_C=float(T[yy,xx]),land_fraction=float(L[yy,xx]))
   for threshold in [100,1000,10000,20000]:
    if value>threshold and str(threshold) not in first:first[str(threshold)]=dict(season=j,step=it+1,index=ii,lat=float(d['lat'][yy]),lon=float(d['lon'][xx]),excess_mm=value)
   T,pr,Hp,Qcap=adjust(Hm,V);caps+=int(np.count_nonzero(Qcap));maxpost=max(maxpost,float(np.maximum(0,V-sat(T)).max()))
   assert np.all(np.isfinite(T)) and np.max(T)<=60.+1e-6 and np.min(V)>=-1e-10
   lp=pr*L;op=pr*O;ip=pr*J
   # Phase shift responds to new column T anomaly; soil/GW and water ledger remain conserved.
   landT=F['tland']+(T-F['T']);frac=np.clip((1-landT)/3,0,1)
   sn=pr*Fland*frac;snow+=sn;ml=np.minimum(snow,Fland*np.maximum(landT,0)*.22*dt);snow-=ml;soil+=pr*Fland-sn+ml
   cap=(55+80*veg)*Fland;rr=np.maximum(soil-cap,0)+np.minimum(soil,cap)*.004*dt;soil-=rr
   p=pr.ravel()[a];lt=landT.ravel()[a];nsnow=p*np.clip((1-lt)/3,0,1);nn+=nsnow
   # 14-day hypothetical energy melt cap, DDF 3mm/(C day), same W137 shortwave limit.
   mcap=np.minimum(np.maximum(lt,0)*3.*14/steps,energy14[:,j]*dt)
   nm=np.minimum(nn,mcap);nn-=nm;rain=p-nsnow+nm
   infil=np.minimum(rain,(8.+8.*(1-ns/Csoil))*dt);sr=rain-infil;ns+=infil;over=np.maximum(ns-Csoil,0);ns-=over;sr+=over
   dr=np.minimum(ns,.012*dt*ns*np.clip(ns/Csoil,0,1));ns-=dr;ng+=dr;bf=ng*.0015*dt;ng-=bf;bf+=np.maximum(ng-gwcap,0);ng=np.minimum(ng,gwcap)
   sn.ravel()[a]+=nsnow*newfrac;ml.ravel()[a]+=nm*newfrac;rr.ravel()[a]+=(sr+bf)*newfrac
   for k,v in [('precip',pr),('land_P',lp),('ocean_P',op),('inland_P',ip),('ocean_E',eo),('land_E',el),('snowfall',sn),('melt',ml),('runoff',rr),('air_temperature_sum',T),('external_heat_J_m2',Q),('cap_heat_J_m2',Qcap),('evap_energy_J_m2',eH),('precip_energy_J_m2',Hp)]:tot[k]+=v
   minState=min(minState,float(V.min()),float(soil.min()),float(snow.min()),float(ns.min()),float(nn.min()),float(ng.min()))
  dv=float(V.sum())-v0;dh=float(Hm.sum())-h0;ds=float((soil+snow).sum()+np.sum((ns+nn+ng)*newfrac))-s0
  amounts={k:float(v.sum()) for k,v in tot.items()};terminal=amounts['ocean_P']+amounts['inland_P']-amounts['ocean_E']+amounts['runoff']
  aer=amounts['land_E']+amounts['ocean_E']-amounts['precip']-dv;ler=amounts['land_P']-amounts['land_E']-amounts['runoff']-ds;whole=dv+ds+terminal
  heat=amounts['evap_energy_J_m2']+amounts['external_heat_J_m2']+amounts['cap_heat_J_m2']-amounts['precip_energy_J_m2']-dh
  scale=max(abs(amounts['evap_energy_J_m2']),abs(amounts['precip_energy_J_m2']),abs(amounts['external_heat_J_m2']),1.)
  assert abs(aer)<1e-5 and abs(ler)<1e-5 and abs(whole)<1e-5 and abs(heat)/scale<1e-12 and minState>=-1e-8
  end=soil+snow-soil0;end.ravel()[a]+=((ns+nn+ng)-ns0)*newfrac;tot['net_storage']=end;tot['vapor_end']=V.copy();tot['temperature']=tot.pop('air_temperature_sum')/steps
  report.append(dict(season=j,atmos_water_residual_mm_cells=aer,land_water_residual_mm_cells=ler,total_water_residual_mm_cells=whole,air_heat_residual_J_m2_cells=heat,relative_heat_residual=abs(heat)/scale,max_advected_water_residual_mm_cells=terr,max_advected_enthalpy_residual_J_m2_cells=herr,vapor_delta_mm_cells=dv,land_delta_mm_cells=ds,terminal_delta_mm_cells=terminal,air_enthalpy_delta_J_m2_cells=dh,surface_freeze_melt_required_heat_J_m2_cells=LF*(amounts['melt']-amounts['snowfall']),T_min=float(T.min()),T_max=float(T.max()),vapor_max_mm=float(V.max()),amounts=amounts))
  out.append(tot);print(name,'season',j,'v_max',V.max(),'T range',T.min(),T.max(),'cap count',caps,flush=True)
 arrays={k:np.stack([q[k] for q in out]) for k in out[0]};arrays.update(soil_end_local_mm=ns,snow_end_local_mm=nn,ground_end_local_mm=ng)
 return arrays,dict(steps_per_season=steps,advective_subcycles=int(np.ceil(128/steps)),transport=mode,initial_vapor_mm_cells=init_v,initial_air_enthalpy_J_m2_cells=init_h,first_pre_excess=first,max_pre_excess_location=maxloc,max_post_saturation_excess_mm=maxpost,cap_cell_steps=caps,seasons=report)
report=dict(source_checkpoint_sha256=hashlib.sha256((S/'legacy-end-state.npz').read_bytes()).hexdigest(),source_global_W138_sha256=hashlib.sha256(Path('w138-hydro/moist-transport-land-arrays.npz').read_bytes()).hexdigest(),constants=dict(dry_mass_kg_m2=1500,cpd=1004,cpv=CV,cpl=CL,Lv_J_kg=LV,Lf_J_kg=LF,pressure_Pa=100000,temperature_cap_C=60,radiative_relaxation_days=1),scope='single column enthalpy, not moist Euler; fixed old wind or divergence projected, fixed dry mass, explicit heat reservoir, 14d thermal/surface source steps; 32/64 each use 4/2 safe nominal advective subcycles to maintain same 128 advective stages per season, not global physical time integration',cases={})
arr={'land_fraction':L}
# retain W138 full archive separate, include W137 P/E/R/storage only as stable baseline.
ref=np.load('w138-hydro/moist-transport-land-arrays.npz')
for k in ['land_P','land_E','runoff','net_storage','snowfall','melt']:arr['W137_baseline_'+k]=ref['W137_baseline_'+k]
for name,mode,steps in [('enthalpy_balanced_32','balanced',32),('enthalpy_balanced_64','balanced',64),('enthalpy_oldwind_32','old',32)]:
 ar,rr=run(name,mode,steps);report['cases'][name]=rr
 for k,v in ar.items():arr[name+'_'+k]=v
 np.savez_compressed(P/'moist-enthalpy-land-arrays.npz',**arr)
 (P/'enthalpy-validation.json').write_text(json.dumps(report,indent=2));print(name,'done',flush=True)
