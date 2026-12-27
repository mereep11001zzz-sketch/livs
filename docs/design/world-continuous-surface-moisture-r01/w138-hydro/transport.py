"""WORLD138 global old-wind conservative moisture / conditional latent-energy ledger.
Run root scratch. W109 old fields exact; W137 regional land bucket frozen support."""
import numpy as np,json,hashlib,time,ctypes,subprocess
from pathlib import Path
from scipy import ndimage
P=Path('w138-hydro'); S=P/'source';C=Path('w137-hydro/source/climate-candidate.npz')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(C)=='65c3a8161786f4124c096fc69e79d13f12c000797ebac9f07fc1fcc69f80bb0c';x=np.load(C)
R=1250.;CH,CW=300,600;N=4500000;cellarea=4*np.pi*R**2/(CH*CW);finearea=cellarea/25;LV=2.5e6;LF=334000.
L=x['land_fraction'];O=x['ocean_fraction'];J=x['inland_fraction'];assert np.allclose(L+O+J,1)
land=np.fromfile('w121-recovered/terrain-base/Hstrict-land.bin','u1').astype(bool).reshape(1500,3000)
assert np.array_equal(L,land.reshape(CH,5,CW,5).mean((1,3)))
oldh=np.fromfile('w121-recovered/terrain-base/C-z.bin','<i2');patch=np.load(S/'L-from-C-height-patch.npz');oldh[patch['cell_id']]=patch['height_m'];assert hashlib.sha256(oldh.tobytes()).hexdigest()=='d17ad8da416c844cd3f0a0d0b5753b05ff54a49016b5e08e31819b451f449749'
h=np.where(land,oldh.reshape(1500,3000),0).reshape(CH,5,CW,5).mean((1,3))/np.maximum(L,1e-12)
lon=(np.arange(CW)+.5)*360/CW-180;lat=np.degrees(np.arcsin(1-2*(np.arange(CH)+.5)/CH));X,Y=np.meshgrid(lon,lat);phi=np.radians(Y)
g=lambda a,b,s:np.exp(-.5*((a-b)/s)**2)
ew=2*R*np.arcsin(np.cos(phi)*np.sin(np.pi/CW));dy=np.abs(np.diff(np.radians(lat)))*R
northdist=np.r_[dy[0],dy][:,None];southdist=np.r_[dy,dy[-1]][:,None]
fields=[]
for j,center in enumerate([0,14,28,42]):
 T=x['temperature'][j];tl=x['land_temperature'][j];ts=x['sea_temperature'][j];u=x['wind_e'][j];v=x['wind_n'][j]
 itcz=9*np.sin(2*np.pi*center/56)+3.*np.sin(np.radians(X*2))*L;p=Y-itcz;ab=np.abs(p)
 wz=np.where(u>=0,np.roll(h,1,1),np.roll(h,-1,1));nz=np.vstack([h[:1],h[:-1]]);sz=np.vstack([h[1:],h[-1:]])
 vz=np.where(v>=0,sz,nz);uplift=np.maximum(0,h-wz)*np.abs(u)+np.maximum(0,h-vz)*np.abs(v)
 oro=np.clip(uplift/18000,0,.13)
 loss=np.clip(.007+.026*g(p,0,12)+.020*g(ab,51,16)+oro*L,.006,.18)
 flows=np.stack([np.maximum(u,0)/ew,np.maximum(-u,0)/ew,np.maximum(v,0)/northdist,np.maximum(-v,0)/southdist]);flows[2,0]=0;flows[3,-1]=0
 flows*=np.minimum(.78/np.maximum(flows.sum(axis=0),1e-9),3.5);flows+=.035;flows[2,0]=0;flows[3,-1]=0
 assert flows.sum(0).max()<=1+1e-12
 pf=np.zeros_like(flows)
 edge=.46*np.clip((np.abs((Y[:-1]+Y[1:])/2)-49)/10,0,1);pf[2,1:]=edge;pf[3,:-1]=edge
 tsm=ndimage.gaussian_filter(T,(2,2),mode=('nearest','wrap'));us=ndimage.gaussian_filter(u,(2,2),mode=('nearest','wrap'));vs=ndimage.gaussian_filter(v,(2,2),mode=('nearest','wrap'))
 ddy=np.abs(np.gradient(np.radians(Y),axis=0))*R;tx=(np.roll(tsm,-1,1)-np.roll(tsm,1,1))/(2*ew);ty=-np.gradient(tsm,axis=0)/ddy
 gradient=100*np.hypot(tx,ty);convergence=100*np.maximum(0,-(np.roll(us,-1,1)-np.roll(us,1,1))/(2*ew)+np.gradient(vs,axis=0)/ddy)
 mid=np.clip((np.abs(Y)-30)/6,0,1)*np.clip((70-np.abs(Y))/10,0,1)
 front=.024*mid*L*np.clip(gradient/3,0,1)*np.clip(convergence/3,0,1);loss=np.maximum(.006,loss-.005*mid*O*(1-np.clip(convergence/3,0,1)))
 eo=1.25*O*np.clip(.65+.12*np.maximum(ts,0),.15,4.2)
 assert np.allclose(eo*128,x['ocean_E'][j],atol=2e-10,rtol=1e-11)
 # hypothetical saturation column: 1500 kg dry air/m², fixed 100kPa.
 # Bolton/Tetens-style saturation pressure, kg vapor/kg dry air.
 es=611.2*np.exp(17.67*np.clip(T,-80,60)/(np.clip(T,-80,60)+243.5))
 qsat=1500.*.622*es/(100000.-es)
 fields.append(dict(T=T,tland=tl,tsea=ts,loss=loss,flows=flows,polarmix=pf,front=front,eo=eo,thermal=np.clip((tl+3)/22,0,1),frac=np.clip((1-tl)/3,0,1),moisture_denom=3.5*np.exp(np.clip(T,-45,40)*.035),qsat=qsat))
def transfer(q,f):
 e,w,n,s=q*f;a=q-e-w-n-s;a+=np.roll(e,1,1)+np.roll(w,-1,1);a[:-1]+=n[1:];a[1:]+=s[:-1];return a
so=S/'transport-kernel.so'
if not so.exists():subprocess.run(['g++','-O3','-fPIC','-shared','-ffp-contract=off',str(P/'transport-kernel.cpp'),'-o',str(so)],check=True)
lib=ctypes.CDLL(str(so.resolve()))
nd=np.ctypeslib.ndpointer(dtype=np.float64,flags='C_CONTIGUOUS')
lib.advect5.argtypes=[nd,nd,nd,nd,nd,ctypes.c_int,ctypes.c_int]
def advect(q,f,pf):
 out=np.empty_like(q);work=np.empty_like(q)
 lib.advect5(np.ascontiguousarray(q),np.ascontiguousarray(f),np.ascontiguousarray(pf),out,work,CH,CW);return out
# independent bit-exact match on deterministic arrays and actual seasonal coefficients.
probe=np.random.default_rng(8).random((CH,CW))
for ff in fields:
 f=ff['flows'];pf=ff['polarmix']; expected=transfer(transfer(transfer(transfer(transfer(probe,f),f),pf),pf),pf)
 assert np.array_equal(advect(probe,f,pf),expected)

w136=np.load('w136-hydro/regional-bucket-arrays.npz');w137=np.load('w137-hydro/regional-snow-arrays.npz');a=w136['indices'];w=w136['weight'];assert np.array_equal(a,w137['indices'])
lf=L.ravel();oldfrac=L.copy();oldfrac.ravel()[a]*=1-w
newfrac=lf[a]*w
hm=h.ravel()[a] # W137 actually Hstrict mean h; use separately
hz=np.fromfile('w121-recovered/terrain-base/Hstrict-z.bin','<i2').reshape(1500,3000)
hnew=np.where(land,hz,0).reshape(CH,5,CW,5).mean((1,3))/np.maximum(L,1e-12);hm=hnew.ravel()[a]
Csoil=70+30*np.exp(-np.maximum(hm,0)/1200);gwcap=300.
PET=(1800-600*w136['monsoon'][:,None])*np.array([.23,.38,.24,.15])
mc=w137['limit14_mm_per_step'];phase=w137['phase']
old_P=x['land_P'];old_E=x['land_E'];old_run=x['runoff']
# Output array per column; W137 baseline from actual archived regional fields and old outside.
oldbase={k:x[k].copy() if k!='net_storage' else x['land_P']-x['land_E']-x['runoff'] for k in ['land_P','land_E','runoff','net_storage','snowfall','melt']}
for k,n in [('land_P','regional_P_mm'),('land_E','regional_E_mm'),('runoff','regional_R_mm'),('net_storage','regional_delta_mm')]:
 oldbase[k].reshape(4,-1)[:,a]=w137['T_phase_and_melt_14d_'+n].T*lf[a]
for k,n in [('snowfall','regional_snowfall_mm'),('melt','regional_melt_mm')]:
 oldbase[k].reshape(4,-1)[:,a]=(1-w)*x[k].reshape(4,-1)[:,a]+w*w137['T_phase_and_melt_14d_'+n].T*lf[a]
# first exact legacy reconstruction, then common initial branch state converted by area fraction.
def run(name,mode,steps,years,initial=None):
 dt=128/steps
 joint=initial is not None
 Fland=oldfrac if joint else L
 if joint:
  vapor=initial['vapor'].copy();soil=initial['soil']*(1-(L-Fland)/np.maximum(L,1e-12));snow=initial['snow']*(1-(L-Fland)/np.maximum(L,1e-12));veg=initial['veg'].copy()
  ns=np.full(len(a),20.);nn=np.zeros(len(a));ng=np.zeros(len(a))
  # joint active land replacement is independently initialized, not equal to legacy old inventories.
 else:
  vapor=np.zeros_like(L);soil=15*L;snow=np.zeros_like(L);veg=np.where(L>0,.15,0.);ns=nn=ng=None
 out=[];ledgers=[];last_state=None
 for yr in range(years):
  for j,F in enumerate(fields):
   sv=float(vapor.sum());sl=float((soil+snow).sum())+(float(((ns+nn+ng)*newfrac).sum()) if joint else 0.)
   s_snow=float(snow.sum())+(float((nn*newfrac).sum()) if joint else 0.)
   totals={k:np.zeros_like(L) for k in ['precip','land_P','ocean_P','inland_P','ocean_E','land_E','snowfall','melt','runoff']}
   st=soil+snow;newst=(ns+nn+ng).copy() if joint else None
   adv_error=0.;max_oversat=0.;minstate=1e10
   flow=F['flows']*dt;pf=F['polarmix']*dt
   for it in range(steps):
    moist=np.clip(soil/np.maximum(25*Fland,1e-12),0,1);veg+=.025*dt*(F['thermal']*moist*(Fland>0)-veg)
    el=np.minimum(soil,Fland*np.clip(.1+.038*np.maximum(F['tland'],0)+.65*veg,.08,2.2)*dt);soil-=el
    if joint:
     et=np.minimum(ns,PET[:,j]/steps*np.minimum(1,ns/(.35*Csoil)));ns-=et
     el.ravel()[a]+=et*newfrac
    eo=F['eo']*dt;vapor+=eo+el
    pre=float(vapor.sum());vapor=advect(vapor,flow,pf);adv_error=max(adv_error,abs(float(vapor.sum())-pre))
    moisture=np.clip(vapor/F['moisture_denom'],0,1)
    eff=np.minimum(F['loss']+.016*L*veg*F['thermal']+F['front']*moisture,.24)
    if mode=='legacy':pr=vapor*eff*dt
    else:
     # New conditional closure: condensation only over saturation, relaxed with the same
     # legacy coefficient (not a country/position precipitation multiplier).
     excess=np.maximum(0,vapor-F['qsat']);pr=excess*eff*dt
     max_oversat=max(max_oversat,float(excess.max()))
    vapor-=pr
    lp=pr*L;op=pr*O;ip=pr*J
    # old land fraction retains old formula; new land fraction receives same generated column P.
    sn=pr*Fland*F['frac'];snow+=sn;ml=np.minimum(snow,Fland*np.maximum(F['tland'],0)*.22*dt);snow-=ml;soil+=pr*Fland-sn+ml
    cap=(55+80*veg)*Fland;rr=np.maximum(soil-cap,0)+np.minimum(soil,cap)*.004*dt;soil-=rr
    if joint:
     p=pr.ravel()[a];nsnow=p*phase[:,j];nn+=nsnow
     nm=np.minimum(nn,mc[:,j]*dt);nn-=nm;rain=p-nsnow+nm
     infil=np.minimum(rain,(8.+8.*(1-ns/Csoil))*dt);sr=rain-infil;ns+=infil
     over=np.maximum(ns-Csoil,0);ns-=over;sr+=over
     dr=np.minimum(ns,.012*dt*ns*np.clip(ns/Csoil,0,1));ns-=dr;ng+=dr
     bf=ng*.0015*dt;ng-=bf;bf+=np.maximum(ng-gwcap,0);ng=np.minimum(ng,gwcap)
     sn.ravel()[a]+=nsnow*newfrac;ml.ravel()[a]+=nm*newfrac;rr.ravel()[a]+=(sr+bf)*newfrac
    for k,v in [('precip',pr),('land_P',lp),('ocean_P',op),('inland_P',ip),('ocean_E',eo),('land_E',el),('snowfall',sn),('melt',ml),('runoff',rr)]:totals[k]+=v
    minstate=min(minstate,float(vapor.min()),float(soil.min()),float(snow.min()))
   dv=float(vapor.sum())-sv;ds=float((soil+snow).sum())+(float(((ns+nn+ng)*newfrac).sum()) if joint else 0.)-sl
   snowdelta=float(snow.sum())+(float((nn*newfrac).sum()) if joint else 0.)-s_snow
   amounts={k:float(v.sum()) for k,v in totals.items()}
   aer=amounts['land_E']+amounts['ocean_E']-amounts['precip']-dv
   ler=amounts['land_P']-amounts['land_E']-amounts['runoff']-ds
   partition=amounts['precip']-amounts['land_P']-amounts['ocean_P']-amounts['inland_P']
   # Land runoff delivered to terminal water reservoir (inland/sea combined here); no external water.
   ocean_inland=amounts['ocean_P']+amounts['inland_P']-amounts['ocean_E']+amounts['runoff']
   whole=dv+ds+ocean_inland
   # Required thermal exchange to keep temperature fixed, not solved sensible/total atmosphere energy.
   thermal=LV*(amounts['land_E']+amounts['ocean_E']-amounts['precip'])+LF*(amounts['melt']-amounts['snowfall'])
   latent_change=LV*dv-LF*snowdelta
   energy_resid=thermal-latent_change
   assert abs(aer)<1e-5 and abs(ler)<1e-5 and abs(partition)<1e-5 and abs(whole)<1e-5 and minstate>=-1e-8
   assert abs(energy_resid)<50 # J/m² summed over equal-area cells, numerical absolute
   end=soil+snow-st
   if joint:end.ravel()[a]+=((ns+nn+ng)-newst)*newfrac
   totals['net_storage']=end
   ledgers.append(dict(year=yr+1,season=j,atmos_water_residual_mm_cell_sum=aer,land_water_residual_mm_cell_sum=ler,total_water_residual_mm_cell_sum=whole,partition_residual_mm_cell_sum=partition,transport_max_residual_mm_cell_sum=adv_error,latent_energy_residual_J_m2_cell_sum=energy_resid,required_thermal_exchange_J_m2_cell_sum=thermal,vapor_delta_mm_cell_sum=dv,land_delta_mm_cell_sum=ds,terminal_reservoir_delta_mm_cell_sum=ocean_inland,max_excess_vapor_mm=max_oversat,amounts=amounts))
   if yr==years-1:out.append(totals)
  print(name,'cycle',yr+1,flush=True)
 last_state=dict(vapor=vapor,soil=soil,snow=snow,veg=veg)
 result={k:np.stack([t[k] for t in out]) for k in out[0]}
 if joint:
  result['soil_end_local_mm']=ns;result['snow_end_local_mm']=nn;result['ground_end_local_mm']=ng
 return result,last_state,ledgers
t0=time.time()
base,state,bl=run('legacy_replay','legacy',128,3)
# Tolerance must not imply byte identity if arithmetic ordering differs.
compare={k:dict(max_abs=float(np.max(np.abs(base[k]-x[k]))),rms=float(np.sqrt(np.mean((base[k]-x[k])**2)))) for k in ['precip','land_P','land_E','runoff','snowfall','melt','ocean_E']}
print('legacy comparison',compare,flush=True)
# Publish intermediate baseline and compare same initial state in both branches.
report={'source_climate_sha256':sha(C),'terrain_sha256':hashlib.sha256(oldh.tobytes()).hexdigest(),'legacy_replay_compare':compare,'legacy_replay':bl,'phase_assumption':'same W137 14d potential cap','saturation_assumption':'1500 kg dry air/m² at fixed 100kPa; fixed archived T; diagnostic saturation water vapor only','time_scope':'W109 old transport model-step, 128 or 256 per season, not physical clock; each candidate one model year from same legacy replay end (new land bucket reset), not equilibrium','thermal_scope':'latent water and phase ledger with required heating to keep temperature fixed, no total energy or sensible transport','actual_global_moist_euler_coupling':False,'cases':{}}
arrays={'land_fraction':L}
for k,v in oldbase.items(): arrays['W137_baseline_'+k]=v
for k,v in base.items(): arrays['legacy_replay_'+k]=v
np.savez_compressed(P/'moist-transport-land-arrays.npz',**arrays)
(P/'transport-validation.json').write_text(json.dumps(report,indent=2))
for name,mode,steps in [('legacy_transport_joint_land','legacy',128),('saturation_transport_joint_land','saturation',128),('saturation_transport_joint_land_refined','saturation',256)]:
 res,_,logs=run(name,mode,steps,1,state)
 for k,v in res.items():arrays[name+'_'+k]=v
 report['cases'][name]=logs
 print(name,'annual P km3',float(res['precip'].sum()*cellarea/1e6),flush=True)
 # preserve completed outputs even if later scenario interrupted
 np.savez_compressed(P/'moist-transport-land-arrays.npz',**arrays)
 (P/'transport-validation.json').write_text(json.dumps(report,indent=2))
print('elapsed',time.time()-t0)
