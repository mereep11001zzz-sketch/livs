"""Prescribed-temperature surface boundary *requirements*, not climate/energy solution.
At actual old W109 seasonal temperatures, diagnose source needed to support prescribed E."""
import csv,numpy as np,json
from pathlib import Path
P=Path('w140-hydro');x=np.load('w137-hydro/source/climate-candidate.npz');c=list(csv.DictReader(open(P/'representative-columns.csv')));a=np.array([int(q['coarse_index']) for q in c]);L=x['land_fraction'].ravel()[a];O=x['ocean_fraction'].ravel()[a];J=x['inland_fraction'].ravel()[a];p=np.array([float(q['surface_pressure_assumed_Pa']) for q in c])
def col(k):return x[k].reshape(4,-1)[:,a].T
lat=np.radians(np.array([float(q['lat']) for q in c]));TOA=[]
for center in [0,14,28,42]:
 vals=[]
 for day in range(center-7,center+7):
  delta=np.radians(23.4)*np.sin(2*np.pi*day/56);hour=np.arccos(np.clip(-np.tan(lat)*np.tan(delta),-1,1));vals.append(np.maximum(0,(hour*np.sin(lat)*np.sin(delta)+np.cos(lat)*np.cos(delta)*np.sin(hour))/np.pi))
 TOA.append(1361*np.mean(vals,axis=0))
TOA=np.stack(TOA,axis=1);SW=TOA*.75*.65*(1-(.18*L+.07*(O+J))[:,None])
Ts=col('land_temperature')*L[:,None]+col('sea_temperature')*(1-L[:,None]);Tl=Ts-3;Tu=Ts-25;SIG=5.670374419e-8
S=SIG*(Ts+273.15)**4;A=.75*SIG*(Tl+273.15)**4;B=.5*SIG*(Tu+273.15)**4
net=SW-S+A+.25*B-8*(Ts-Tl)
oldE=col('land_E')+col('ocean_E');oldP=col('precip');wind=np.hypot(col('wind_e'),col('wind_n'))
LV=2.5e6;CV=1850.;CL=4186.;RD=287.05
def q(T,p):
 e=611.2*np.exp(17.67*np.clip(T,-80,60)/(np.clip(T,-80,60)+243.5));return .622*e/(p-e)
humidity=.6*q(Tl,.85*p[:,None]);bulk= p[:,None]/(RD*np.maximum(Ts+273.15,190))*.0012*np.maximum(wind,.1)*np.maximum(0,q(Ts,p[:,None])-humidity)
latency=LV+(CV-CL)*Ts
rows=[]
for days in [14.,91.25]:
 sec=days*86400;old_power=oldE*latency/sec
 # Assume incoming condensate liquid at lower-layer air T; rain sensible modifies surface energy.
 precip_sensible=oldP*CL*(Tl-Ts)/sec
 external=old_power-net-precip_sensible
 energy_bound=np.maximum(0,net+precip_sensible)*sec/latency
 humidity_bound=bulk*sec
 available=np.minimum(oldE,np.minimum(energy_bound,humidity_bound))
 for i,key in enumerate(c):
  for s in range(4):
   rows.append(dict(sample=key['sample'],season=s,days_per_season=days,old_surface_T_C=Ts[i,s],old_E_mm=oldE[i,s],old_P_mm=oldP[i,s],old_E_latent_W_m2=old_power[i,s],surface_net_SW_LW_sensible_W_m2=net[i,s],precip_sensible_W_m2=precip_sensible[i,s],required_external_surface_heat_W_m2=external[i,s],zero_external_energy_and_humidity_E_limit_mm=available[i,s],required_net_column_vapor_import_mm_assuming_zero_storage=oldP[i,s]-oldE[i,s],scope='fixed reference T, illustrative grey radiation, prescribed actual P/E; not computed weather or real heat flux'))
with (P/'fixed-temperature-boundary-requirement.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
