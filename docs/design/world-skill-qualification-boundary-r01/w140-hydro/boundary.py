"""W140 physically dimensioned forcing / isolated column energy-bound comparison.
Actual W109 archived climate fields for source; no global climate reroute or country calibration."""
import numpy as np,csv,json,hashlib,ast
from pathlib import Path
P=Path('w140-hydro');C=Path('w137-hydro/source/climate-candidate.npz')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(C)=='65c3a8161786f4124c096fc69e79d13f12c000797ebac9f07fc1fcc69f80bb0c'
x=np.load(C);L=x['land_fraction'];O=x['ocean_fraction'];J=x['inland_fraction'];assert np.allclose(L+O+J,1)
H,W=300,600;R=1250.;AREA=4*np.pi*R**2/(H*W);g=9.80665;RD=287.05;CD=1004.;CV=1850.;CL=4186.;LV=2.5e6;SIG=5.670374419e-8;TSI=1361.
lat=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H));lon=(np.arange(W)+.5)*360/W-180;X,Y=np.meshgrid(lon,lat);phi=np.radians(Y)
def ins(center):
 vals=[]
 for day in range(center-7,center+7):
  delta=np.radians(23.4)*np.sin(2*np.pi*day/56);h=np.arccos(np.clip(-np.tan(phi)*np.tan(delta),-1,1))
  vals.append(np.maximum(0,(h*np.sin(phi)*np.sin(delta)+np.cos(phi)*np.cos(delta)*np.sin(h))/np.pi))
 return np.mean(vals,axis=0)
I=np.stack([ins(j) for j in [0,14,28,42]]);TOA=TSI*I
# Explicit surface absorbed shortwave illustrative comparison: cloud/air reflect .25, remaining .65 transmitted.
# Land 0.18, ocean 0.07, inland water 0.07. No claim that local net radiation equals this.
alb=.18*L+.07*(O+J);sw_surface=TOA*.75*.65*(1-alb);sw_air=TOA*.75*.35
def write(name,rows):
 with (P/name).open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
# actual column demand power; energy mapping distinguishes legacy seasonal totals from physical days.
power=[]
for days in [14.,91.25]:
 for s in range(4):
  for domain,mask in [('global',np.ones_like(L,dtype=bool)),('mostly_land',L>=.95),('mostly_ocean',O>=.95)]:
   er=x['land_E'][s]+x['ocean_E'][s]; ep=er*LV/(days*86400);cap=sw_surface[s]*(days*86400)/LV
   # Compare energy on same equal-area coarse cells; not net energy or actual feasible evap.
   power.append(dict(mapping_days_per_season=days,season=s,domain=domain,cell_count=int(mask.sum()),old_P_mm_column=float(x['precip'][s][mask].mean()),old_E_mm_column=float(er[mask].mean()),old_E_power_W_m2=float(ep[mask].mean()),TOA_W_m2=float(TOA[s][mask].mean()),illustrative_surface_SW_W_m2=float(sw_surface[s][mask].mean()),fraction_cells_E_gt_TOA=float((ep[mask]>TOA[s][mask]).mean()),fraction_cells_E_gt_surface_SW=float((ep[mask]>sw_surface[s][mask]).mean()),conditional_E_above_surface_SW_km3=float(np.maximum(0,er[mask]-cap[mask]).sum()*AREA/1e6)))
write('unit-power-budget.csv',power)
# old W139 exact required artificial cooling terms from published diagnostic.
old139=json.load(open('w139-hydro/audit-summary.json'))
(P/'forcing-comparison.json').write_text(json.dumps(dict(source_sha256=sha(C),old_full_year_P_km3=float(x['precip'].sum()*AREA/1e6),old_full_year_ocean_E_km3=float(x['ocean_E'].sum()*AREA/1e6),old_full_year_land_E_km3=float(x['land_E'].sum()*AREA/1e6),mean_input_TOA_W_m2=float(TOA.mean()),old_full_year_E_power_W_m2={str(days):float((x['land_E']+x['ocean_E']).sum(0).mean()*LV/(4*days*86400)) for days in [14.,91.25]},W139_external_cooling={k:{q:v[q] for q in ['annual_cap_heat_W_m2_globalmean','annual_relaxation_heat_W_m2_globalmean','annual_vapor_delta_km3']} for k,v in old139['cases'].items()},fixed_2D_legacy_time_note='128 model steps per season, old equation not physical seconds; both conversions conditional'),indent=2))
# Exact W109 target centers and old country geometry; pick nearest majority land cell to fixed centers.
tree=ast.parse(Path('w136-hydro/source/W109-build-global-climate.py').read_text())
targets=next(ast.literal_eval(t.value) for t in tree.body if isinstance(t,ast.Assign) and any(isinstance(k,ast.Name) and k.id=='targets' for k in t.targets))
def xyz(lo,la):
 lo,la=np.broadcast_arrays(np.radians(lo),np.radians(la));return np.stack([np.cos(la)*np.cos(lo),np.cos(la)*np.sin(lo),np.sin(la)],axis=-1)
Q=xyz(X,Y)
samples=[]
def near(name,lo,la,mask):
 dist=2*R*np.arcsin(np.clip(np.linalg.norm(Q-xyz(lo,la),axis=-1)/2,0,1));i=int(np.argmin(np.where(mask,dist,np.inf)));samples.append((name,i))
for key,n,lo,la,rad,spec in targets:near(key,lo,la,L>=.95)
owner=np.load('w121-recovered/ecology-source/territorial-allocation-candidate.npz')['territorial_index_candidate'].ravel();pr=x['precip'].reshape(4,-1).sum(0)
for k in range(175,180):
 i=np.flatnonzero(owner==k);ci=(i//3000//5)*600+(i%3000//5);uniq=np.unique(ci);eligible=uniq[L.ravel()[uniq]>=.95]
 if len(eligible)==0:eligible=uniq[L.ravel()[uniq]>=.5]
 if len(eligible)==0:eligible=uniq
 med=np.median(pr[ci]);idx=eligible[np.argmin(np.abs(pr[eligible]-med))];samples.append((f'P{k-32}',int(idx))) # P143..147
near('ocean_equatorial',-140,0,O>=.95);near('ocean_midlatitude',-35,45,O>=.95);near('ocean_arabia',50,15,O>=.95);near('ocean_polar',0,70,O>=.95)
samples.append(('W138_worst_cell',91970))
a=np.array([i for n,i in samples]);M=len(a);lf=L.ravel()[a];of=O.ravel()[a];jf=J.ravel()[a]
def col(k):return x[k].reshape(4,-1)[:,a].T
# Hstrict mean land height, not old climate altitude correction; two-layer surface pressure illustrative.
native=np.fromfile('w121-recovered/terrain-base/Hstrict-z.bin','<i2').reshape(1500,3000);land=np.fromfile('w121-recovered/terrain-base/Hstrict-land.bin','u1').astype(bool).reshape(1500,3000)
height=np.where(land,native,0).reshape(H,5,W,5).mean((1,3))/np.maximum(L,1e-12);h=height.ravel()[a]*lf
T0=col('temperature')[:,0];Ts0=(col('land_temperature')[:,0]*lf+col('sea_temperature')[:,0]*(1-lf))
ps=100000*np.exp(-g*np.maximum(h,0)/(RD*np.maximum(Ts0+273.15,210.)))
D1=.3*ps/g;D2=.6*ps/g;p1=.85*ps;p2=.4*ps;p_top=.1*ps
rows=[]
for n,(name,i) in enumerate(samples):
 yy,xx=divmod(i,W)
 rows.append(dict(sample=name,coarse_index=i,lat=float(lat[yy]),lon=float(lon[xx]),land_fraction=float(lf[n]),ocean_fraction=float(of[n]),height_weighted_land_m=float(h[n]),surface_pressure_assumed_Pa=float(ps[n]),lower_dry_mass_kg_m2=float(D1[n]),upper_dry_mass_kg_m2=float(D2[n]),lower_mid_pressure_Pa=float(p1[n]),upper_mid_pressure_Pa=float(p2[n]),omitted_top_dry_mass_kg_m2=float(p_top[n]/g),old_annual_P_mm=float(pr[i]),old_annual_E_mm=float((x['land_E']+x['ocean_E']).reshape(4,-1)[:,i].sum())))
write('representative-columns.csv',rows)
# Saturation over liquid; no ice microphysics in isolated energy tests. Never clip T in energy state.
def es(T):return 611.2*np.exp(17.67*np.clip(T,-80,60)/(np.clip(T,-80,60)+243.5))
def qsat(T,p):return .622*es(T)/np.maximum(p-es(T),1e-8)
def temp(H,V,D):return (H-LV*V)/(D*CD+CV*V)
def adjust(H,V,D,p):
 t=temp(H,V,D);cond=V>D*qsat(t,p);oldH=H.copy();oldV=V.copy()
 # saturated condensate exports liquid sensible enthalpy; bracket only physically supported temperatures.
 if np.any(cond):
  ii=np.where(cond)[0];mass=V[ii];ht=H[ii];dry=D[ii];pressure=p[ii];lo=t[ii].copy();hi=np.full(len(ii),60.)
  def f(T):
   v=np.minimum(mass,dry*qsat(T,pressure))
   return (dry*CD+mass*CL)*T+v*(LV+(CV-CL)*T)-ht
  if np.any(f(hi)<0) or np.any(lo>60):raise RuntimeError('saturation root outside physical test bounds; no hidden cap')
  for j in range(32):
   mid=(lo+hi)*.5;sel=f(mid)>0;hi=np.where(sel,mid,hi);lo=np.where(sel,lo,mid)
  tf=(lo+hi)*.5;v=np.minimum(mass,dry*qsat(tf,pressure));rain=mass-v;hp=rain*CL*tf
  V[ii]=v;H[ii]=ht-hp
 pfall=oldV-V;hp=oldH-H
 return H,V,pfall,hp,float(np.max(np.maximum(0,V-D*qsat(temp(H,V,D),p))))
# isolated column: surface+2 dry layers, finite surface water and sensible/latent enthalpy.
# Ocean water inventory 10m, soil base heat capacity 0.5m; neither actual ocean dynamics nor reservoir supply.
class ColumnFailure(RuntimeError):
 def __init__(self,detail,rows):super().__init__(str(detail));self.detail=detail;self.rows=rows
def simulate(name,days,hours):
 dt=hours*3600;steps=round(days*24/hours);dt=days*86400/steps
 Cs=.5*1600*800*lf;water_cap=100*lf+10000*(1-lf)
 W0=np.minimum(water_cap, (x['final_soil_mm_cell'].ravel()[a]/np.maximum(lf,1e-12))*lf+10000*(1-lf))
 W0=np.maximum(W0,1.);water=W0.copy()
 surface=(Cs+water*CL)*Ts0;surface_ref=Ts0-5
 lowerT=Ts0-3;upperT=Ts0-25
 v1=.6*D1*qsat(lowerT,p1);v2=.4*D2*qsat(upperT,p2)
 h1=(D1*CD+CV*v1)*lowerT+LV*v1;h2=(D2*CD+CV*v2)*upperT+LV*v2
 Eold=col('land_E')+col('ocean_E');Pold=col('precip');winds=np.hypot(col('wind_e'),col('wind_n'))
 allrows=[];maxerr=0.;maxheat=0.;maxsup=0.;maxWatWeight=0.;minT=100.;maxT=-100.
 for s in range(4):
  wstart=water+v1+v2;hstart=surface+h1+h2
  acc={k:np.zeros(M) for k in ['E_old_demand','E_actual','E_humidity_limit','E_energy_limit','P_local_condensation','runoff','SW_absorbed_J','OLR_J','runoff_enthalpy_J','surface_evap_enthalpy_J','surface_sensible_J','vertical_mixing_mass_kg']}
  t1sum=np.zeros(M);t2sum=np.zeros(M);tssum=np.zeros(M)
  for step in range(steps):
   Ts=surface/(Cs+water*CL);T1=temp(h1,v1,D1);T2=temp(h2,v2,D2)
   bad=(np.abs(Ts)>100)|(T1>60)|(T2>60)|(T1<-80)|(T2<-80)
   if np.any(bad):
    ii=int(np.flatnonzero(bad)[0]);raise ColumnFailure(dict(reason='temperature outside validated column domain; no hidden heat cap',season=s,step=step,elapsed_days_in_season=step*dt/86400,sample=samples[ii][0],surface_T_C=float(Ts[ii]),lower_T_C=float(T1[ii]),upper_T_C=float(T2[ii]),completed_rows=len(allrows)),allrows)
   S=SIG*(Ts+273.15)**4;A=.75*SIG*(T1+273.15)**4;B=.5*SIG*(T2+273.15)**4
   Qs=-S+A+.25*B+sw_surface[s].ravel()[a]
   Q1=.75*(S+B)-2*A+.6*sw_air[s].ravel()[a]
   Q2=.5*(.25*S+A)-2*B+.4*sw_air[s].ravel()[a]
   OLR=.5*(.25*S+A)+B
   # finite sensible exchange; no imposed T relaxation or artificial cooling.
   sens=8*(Ts-T1);vertical=1.5*(T1-T2);Qs-=sens;Q1+=sens-vertical;Q2+=vertical
   # actual legacy seasonal evaporation as upper requested amount, aerodynamic humidity and heat constraints.
   demand=Eold[:,s]/steps;rho=ps/(RD*np.maximum(Ts+273.15,190.));qdef=np.maximum(0,qsat(Ts,ps)-v1/D1)
   humid=rho*.0012*np.maximum(winds[:,s],.1)*qdef*dt
   hv=LV+CV*Ts
   # permit finite release of initial surface heat down to Ts_ref, not an external energy subsidy.
   ene=np.maximum(0,(surface+Qs*dt-(Cs+water*CL)*surface_ref)/np.maximum(hv-CL*surface_ref,1e5))
   ev=np.minimum.reduce([demand,humid,ene,water])
   energy_ev=ev*hv
   water-=ev;surface+=Qs*dt-energy_ev;v1+=ev;h1+=Q1*dt+energy_ev;h2+=Q2*dt
   # equal dry mass exchange; vapor and associated enthalpy move conservatively in both directions.
   T1=temp(h1,v1,D1);T2=temp(h2,v2,D2);mix=np.minimum(D1,D2)*(1-np.exp(-dt/(2*86400)))
   m12=np.minimum(v1,mix*v1/D1);m21=np.minimum(v2,mix*v2/D2)
   hv12=m12*(LV+CV*T1);hv21=m21*(LV+CV*T2);dry=mix*CD*(T1-T2)
   v1+=m21-m12;v2+=m12-m21;h1+=hv21-hv12-dry;h2+=hv12-hv21+dry
   h1,v1,r1,ph1,ss1=adjust(h1,v1,D1,p1);h2,v2,r2,ph2,ss2=adjust(h2,v2,D2,p2)
   rain=r1+r2;water+=rain;surface+=ph1+ph2
   overflow=np.maximum(0,water-water_cap);ts=surface/(Cs+water*CL);rh=overflow*CL*ts;water-=overflow;surface-=rh
   tin=temp(h1,v1,D1);tup=temp(h2,v2,D2);tse=surface/(Cs+water*CL)
   maxsup=max(maxsup,ss1,ss2);maxWatWeight=max(maxWatWeight,float(np.max((v1+v2)*g/ps)))
   minT=min(minT,float(min(tin.min(),tup.min(),tse.min())));maxT=max(maxT,float(max(tin.max(),tup.max(),tse.max())))
   for k,v in [('E_old_demand',demand),('E_actual',ev),('E_humidity_limit',humid),('E_energy_limit',ene),('P_local_condensation',rain),('runoff',overflow),('SW_absorbed_J',(sw_surface[s]+sw_air[s]).ravel()[a]*dt),('OLR_J',OLR*dt),('runoff_enthalpy_J',rh),('surface_evap_enthalpy_J',energy_ev),('surface_sensible_J',sens*dt),('vertical_mixing_mass_kg',mix)]:acc[k]+=v
   t1sum+=tin;t2sum+=tup;tssum+=tse
  wd=water+v1+v2-wstart;hd=surface+h1+h2-hstart
  werr=wd+acc['runoff'];herr=hd-(acc['SW_absorbed_J']-acc['OLR_J']-acc['runoff_enthalpy_J'])
  maxerr=max(maxerr,float(max(abs(werr))));maxheat=max(maxheat,float(max(abs(herr))))
  for n,(key,i) in enumerate(samples):
   allrows.append(dict(scenario=name,days_per_season=days,step_hours=dt/3600,sample=key,season=s,old_P_mm=float(Pold[n,s]),old_E_mm=float(Eold[n,s]),**{k:float(v[n]) for k,v in acc.items()},surface_water_end_mm=float(water[n]),vapor_lower_end_mm=float(v1[n]),vapor_upper_end_mm=float(v2[n]),mean_surface_T_C=float(tssum[n]/steps),mean_lower_T_C=float(t1sum[n]/steps),mean_upper_T_C=float(t2sum[n]/steps),whole_water_delta_mm=float(wd[n]),water_residual_mm=float(werr[n]),energy_delta_J_m2=float(hd[n]),energy_residual_J_m2=float(herr[n])))
  print(name,s,'max water err',maxerr,'energy err',maxheat,flush=True)
 assert maxerr<1e-6 and maxheat<1.
 return allrows,dict(steps_per_season=steps,dt_seconds=dt,max_water_residual_mm=maxerr,max_energy_residual_J_m2=maxheat,max_post_condensation_excess_mm=maxsup,max_water_weight_fraction_of_assumed_surface_pressure=maxWatWeight,min_state_temperature_C=minT,max_state_temperature_C=maxT,external_temperature_cap_used=False)
allrows=[];validation={}
for name,days,hours in [('physical14d_3h',14,3),('physical14d_1p5h',14,1.5),('comparison91p25d_3h',91.25,3),('comparison91p25d_1p5h',91.25,1.5)]:
 try:
  r,q=simulate(name,days,hours);allrows+=r;validation[name]=q
 except ColumnFailure as e:
  allrows+=e.rows;validation[name]=dict(failed=e.detail,complete=False)
  print(name,'FAILED',e,flush=True)
 except RuntimeError as e:
  validation[name]=dict(failed=str(e),complete=False)
  print(name,'FAILED',e,flush=True)
 if allrows:write('column-seasonal-budget.csv',allrows)
 (P/'validation.json').write_text(json.dumps(dict(source_sha256=sha(C),source_area_count=len(samples),parameters=dict(solar_constant_W_m2=TSI,atmos_reflect=.25,transmission=.65,lower_LW_emissivity=.75,upper_LW_emissivity=.5,bulk_evap_coefficient=.0012,sensible_W_m2_K=8,vertical_sensible_W_m2_K=1.5,dry_exchange_tau_days=2,soil_base_heat_capacity_J_m2_K=.5*1600*800,ocean_initial_slab_water_mm=10000,land_water_cap_mm=100,evap_thermal_guard_initial_minus_K=5),scenarios=validation,scope='isolated hydrostatic dry-mass approximate layers, fixed p by initial dry column, no horizontal wind/water transfer; not global climate or supply',country_ids_unchanged=True),indent=2))
