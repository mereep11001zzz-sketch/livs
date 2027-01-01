"""One-way radiation on actual R10 moist column snapshots with explicit synthetic upper extension.
Radiation increments applied to enthalpy for 60 s; no feedback integration or proposed global climate."""
import json
import numpy as np,xarray as xr
from mixed_column import fixture,ent,temp,G,RD,RV
from run_cloud_radiation import solve,profiles
from pyrte_rrtmgp.tests import RFMIP_GAS_MAPPING
A=np.load('mixed-profiles.npz')
N=80;UP=32
cases=['warm_cloud','supercooled_unseeded','mixed_seeded','cold_snow','warm_nose_snow','homogeneous_cold']
rows=[];states=[];temps=[];plevs=[];tlevs=[];h2os=[];o3s=[];lwp=[];iwp=[]
for case in cases:
 f=fixture(N,case);md=f['md'];dz=f['dz'];p=f['p']
 for j in [0,5,15,30]:
  pr=A[f'{case}-80-2.5-prof'][j];w=pr[:5]*md;T=pr[5];states.append((md,w,T))
  # original pressure geometry for lower column; synthetic extension, not a calibrated upper atmosphere.
  pl=np.r_[100000*np.exp(-np.arange(N+1)*dz/8500), np.geomspace(100000*np.exp(-N*dz/8500),10.,UP+1)[1:]]
  pm=.5*(pl[1:]+pl[:-1]);zup=-8500*np.log(pm[N:]/100000)
  Tu=np.maximum(210.,T[-1]-.006*(zup-f['z'][-1]));tl=np.r_[T,Tu]
  lev=np.r_[tl[0],(tl[1:]+tl[:-1])*.5,tl[-1]]
  rv=np.r_[pr[0],np.maximum(2e-6,pr[0,-1]*np.exp(-(zup-f['z'][-1])/2000))]
  ozone=profiles(1);oz=np.interp(pm,ozone.pres_layer.values[0,::-1],ozone.o3.values[0,::-1])
  temps.append(tl);plevs.append(pl);tlevs.append(lev);h2os.append(rv*RV/RD);o3s.append(oz)
  lwp.append(np.r_[1000*w[1],np.zeros(UP)]);iwp.append(np.r_[1000*w[3],np.zeros(UP)])
  rows.append(dict(case=case,time_s=j*60,liquid_path_g_m2=float(w[1].sum()*1000),ice_path_g_m2=float(w[3].sum()*1000),rain_path_excluded_g_m2=float(w[2].sum()*1000),snow_path_excluded_g_m2=float(w[4].sum()*1000)))
p=np.array(plevs)
a=xr.Dataset(dict(pres_level=(('column','level'),p),pres_layer=(('column','layer'),.5*(p[:,:-1]+p[:,1:])),temp_level=(('column','level'),np.array(tlevs)),temp_layer=(('column','layer'),np.array(temps)),surface_temperature=(('column',),np.array(temps)[:,0]),h2o=(('column','layer'),np.array(h2os)),o3=(('column','layer'),np.array(o3s)),lwp=(('column','layer'),np.array(lwp)),iwp=(('column','layer'),np.array(iwp))))
a['rel']=xr.where(a.lwp>0,12.,0.);a['rei']=xr.where(a.iwp>0,60.,0.)
for k,v in dict(co2=348e-6,ch4=1650e-9,n2o=306e-9,n2=.7808,o2=.2095,co=0.).items():a[k]=v
for k in RFMIP_GAS_MAPPING:
 if k not in a:a[k]=0.
fc={};b=a.copy(deep=True)
for k in ['lwp','iwp','rel','rei']:b[k]=xr.zeros_like(b[k])
for kind,gpts in [('lw',256),('sw',224)]:
 fc[kind]=solve(a,kind,gpts);fc[kind+'clear']=solve(b,kind,gpts)
net=sum(fc[k][0]-fc[k][1] for k in ['lw','sw']);q=-np.diff(net,axis=-1);qclear=-np.diff(sum(fc[k][0]-fc[k][1] for k in ['lwclear','swclear']),axis=-1)
for j,(row,(md,w,T)) in enumerate(zip(rows,states)):
 H=ent(md,w,T);H1=H+60*q[j,:N];T1=temp(md,w,H1)
 err=abs((ent(md,w,T1)-H).sum()-60*(net[j,0]-net[j,N]))/max(abs(H).sum(),1.)
 row.update(dict(cloud_LW_TOA_up=float(fc['lw'][0,j,-1]-fc['lwclear'][0,j,-1]),cloud_SW_TOA_up=float(fc['sw'][0,j,-1]-fc['swclear'][0,j,-1]),cloud_SW_surface_down=float(fc['sw'][1,j,0]-fc['swclear'][1,j,0]),cloud_LW_surface_down=float(fc['lw'][1,j,0]-fc['lwclear'][1,j,0]),low_column_absorption_W_m2=float(q[j,:N].sum()),cloud_low_column_delta_W_m2=float((q[j,:N]-qclear[j,:N]).sum()),enthalpy_relative_error=float(err),max_abs_deltaT_60s=float(abs(T1-T).max())))
 print(row,flush=True)
np.savez_compressed('micro-radiation-flux.npz',**fc,p=p,T=a.temp_layer.values,h2o=a.h2o.values,o3=a.o3.values,lwp=a.lwp.values,iwp=a.iwp.values,rel=a.rel.values,rei=a.rei.values,q=q,qclear=qclear)
json.dump(rows,open('micro-radiation-results.json','w'),indent=2)
