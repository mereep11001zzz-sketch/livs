"""Actual RRTMGP gas solver + published Feng et al. 2025 band optical tables.
No clipping of sizes. Published LUT uses gamma a=12 liquid and a=1 rough
solid-column ice, not a measured rimed snow aggregate. Two candidate mappings
for snow area/mass; retain stated sensitivity and excluded mass explicitly.
LW uses absorption-only approximation, as R10; SW uses delta-scaled two-stream.
"""
from pathlib import Path
import numpy as np,xarray as xr,json
from pyrte_rrtmgp import rte
from pyrte_rrtmgp.rrtmgp import GasOptics,CloudOptics
from pyrte_rrtmgp.tests import RFMIP_GAS_MAPPING
from run_cloud_radiation import profiles
from mixed_column import fixture,TR,G,RV,RD
from particle_column import diam
R=Path('reference');GDIR=R/'grips/example_output'
BANDS={'lw':np.array([[10,250],[250,500],[500,630],[630,700],[700,820],[820,980],[980,1080],[1080,1180],[1180,1390],[1390,1480],[1480,1800],[1800,2080],[2080,2250],[2250,2390],[2390,2680],[2680,3250]]),'sw':np.array([[820,2680],[2680,3250],[3250,4000],[4000,4650],[4650,5150],[5150,6150],[6150,7700],[7700,8050],[8050,12850],[12850,16000],[16000,22650],[22650,29000],[29000,38000],[38000,50000]])}
def table(kind,phase):
 fn=next(GDIR.glob(f'band_{phase}_{kind}_*.nc'))
 d=xr.load_dataset(fn,decode_cf=False)
 r=d.re.values.astype(float);ext=d.ext.values.astype(float);sca=ext*d.ssa.values;gg=sca*d.asy.values
 assert np.isfinite(ext).all() and np.all(np.diff(r)>0) and ext.min()>=0 and np.min(sca)>=0 and np.max(sca-ext)<1e-6
 return r,np.stack([ext,sca,gg],axis=-1),fn.name
def coeff(kind,phase,re,wp):
 r,tab,fn=table(kind,phase);v=(wp>0)&(re>=r[0])&(re<=r[-1]);bad=(wp>0)&~v
 out=np.zeros((*wp.shape,len(BANDS[kind]),3))
 for i in range(len(BANDS[kind])):
  for j in range(3):
   out[...,i,j]=np.where(v,np.interp(re,r,tab[:,i,j]),0)*wp # wp g m-2
 return out,np.where(bad,wp,0)
def solve(a,kind,gp,addition):
 gas=GasOptics(file_path=str(R/f'rrtmgp-gas-{kind}-g{gp}.nc'))
 with xr.open_dataset(R/f'rrtmgp-gas-{kind}-g{gp}.nc') as d:assert np.array_equal(d.bnd_limits_wavenumber.values,BANDS[kind])
 o=gas.compute(a,add_to_input=False)
 if kind=='lw':o['surface_emissivity']=.98
 else:o['surface_albedo_direct']=.06;o['surface_albedo_diffuse']=.06;o['mu0']=.86
 cl=CloudOptics(file_path=str(R/f'rrtmgp-clouds-{kind}-bnd.nc'))
 c=cl.compute(a,problem_type=rte.OpticsTypes.ABSORPTION) if kind=='lw' else cl.compute(a)
 # Sum both cloud and precip before delta scaling, no multiple delta-scaling.
 # LUT mass extinction in m²/g, path g/m²; absorption-only LW ext-sca.
 ext,sca,gs=np.moveaxis(addition,-1,0);ext=ext.transpose(1,2,0);sca=sca.transpose(1,2,0);gs=gs.transpose(1,2,0)
 if kind=='lw':c['tau']+=xr.DataArray(ext-sca,dims=('layer','bnd','column'))
 else:
  ct=c.tau.values.copy();cs=ct*c.ssa.values;cg=cs*c.g.values
  all_t=ct+ext;all_s=cs+sca;all_g=cg+gs
  c['tau'].values[:]=all_t;c['ssa'].values[:]=np.divide(all_s,all_t,out=np.zeros_like(all_t),where=all_t>0);c['g'].values[:]=np.divide(all_g,all_s,out=np.zeros_like(all_s),where=all_s>0)
 f=c.rte.add_to(o,delta_scale=kind=='sw').rte.solve(add_to_input=False)
 return np.stack([f[k].transpose('column','level').values for k in (kind+'_flux_up',kind+'_flux_down')])
# 1. Imposed equal path, same T and gas, compare size and phase; radii are explicitly optical effective radii.
rows=[]
for kind in ['rain','snow']:
 for path in [0.,20.,100.,300.,1000.]:
  for re in [10.,100.,300.,800.]:
   rows.append(dict(species=kind,path_g_m2=path,re_um=re))
a=profiles(len(rows))
for k in RFMIP_GAS_MAPPING:
 if k not in a:a[k]=0.
p=np.zeros_like(a.temp_layer.values);r=p.copy();s=p.copy();sr=p.copy()
for j,row in enumerate(rows):
 k=int(np.argmin(abs(a.temp_layer.values[j]-265.)));row['layer']=k
 if row['species']=='rain':p[j,k]=row['path_g_m2'];r[j,k]=row['re_um']
 else:s[j,k]=row['path_g_m2'];sr[j,k]=row['re_um']
for k in ['lwp','iwp','rel','rei']:a[k]=xr.zeros_like(a.temp_layer)
data={}
for kind,gp in [('lw',256),('sw',224)]:
 c1,b1=coeff(kind,'liq',r,p);c2,b2=coeff(kind,'ice',sr,s);assert not b1.any() and not b2.any()
 f=solve(a,kind,gp,c1+c2);clear=solve(a,kind,gp,np.zeros_like(c1))
 data[kind]=f;data[kind+'_clear']=clear
 for i,row in enumerate(rows):
  row[kind]=dict(surface_down=float(f[1,i,0]),TOA_up=float(f[0,i,-1]),delta_surface_down=float(f[1,i,0]-clear[1,i,0]),delta_TOA_up=float(f[0,i,-1]-clear[0,i,-1]),tau_max=float((c1+c2)[i,...,0].max()),closure=float(abs(np.diff(f[0,i]-f[1,i]).sum()-((f[0,i,-1]-f[1,i,-1])-(f[0,i,0]-f[1,i,0])))))
np.savez_compressed('imposed-precip-flux.npz',**data)
# 2. Actual R10 snapshots, use retained R10 gas/temperature/ cloud optical state precisely.
A=np.load('prev/restored/micro-radiation-flux.npz');P=np.load('prev/restored/mixed-profiles.npz');old=json.load(open('prev/restored/micro-radiation-results.json'))
N=80;shape=A['T'].shape
pp=A['p'];T=A['T'];lev=np.concatenate([T[:,:1],(T[:,1:]+T[:,:-1])/2,T[:,-1:]],axis=1)
a=xr.Dataset(dict(pres_level=(('column','level'),pp),pres_layer=(('column','layer'),.5*(pp[:,:-1]+pp[:,1:])),temp_level=(('column','level'),lev),temp_layer=(('column','layer'),T),surface_temperature=(('column',),T[:,0]),h2o=(('column','layer'),A['h2o']),o3=(('column','layer'),A['o3'])))
for k in ['lwp','iwp','rel','rei']:a[k]=(a.temp_layer.dims,A[k])
for k,v in dict(co2=348e-6,ch4=1650e-9,n2o=306e-9,n2=.7808,o2=.2095,co=0.).items():a[k]=v
for k in RFMIP_GAS_MAPPING:
 if k not in a:a[k]=0.
rw=np.zeros(shape);sw=rw.copy();rr=rw.copy();sr=rw.copy()
for j,o in enumerate(old):
 c=o['case'];t=o['time_s'];f=fixture(N,c);pr=P[f'{c}-80-2.5-prof'][t//60];rho=f['rho'];n0s=2e6*np.clip(np.exp(.12*(TR-pr[5])),1,1e11/2e6)
 rw[j,:N]=1000*pr[2]*f['md'];sw[j,:N]=1000*pr[4]*f['md']
 rr[j,:N]=1.5e6*(pr[2]*rho/(np.pi*1000*8e6))**.25
 sr[j,:N]=1.5e6*(pr[4]*rho/(np.pi*100*n0s))**.25
 # sr is geometric area-weighted radius, not RRTMGP optical diameter.
out=[];flux={}
for kind,gp in [('lw',256),('sw',224)]:
 base=np.zeros((*shape,len(BANDS[kind]),3));fc=solve(a,kind,gp,base)
 oldf=A[kind];diff=float(np.max(abs(fc-oldf)));assert diff<1e-8,(kind,diff)
 flux[kind+'_baseline']=fc
 for mapping,factor in [('porous_area',100/917),('geometric_radius_sensitivity',1.)]:
  c1,b1=coeff(kind,'liq',rr,rw);c2,b2=coeff(kind,'ice',sr*factor,sw)
  f=solve(a,kind,gp,c1+c2);flux[kind+'_'+mapping]=f
  for j,o in enumerate(old):
   entry=dict(kind=kind,mapping=mapping,case=o['case'],time_s=o['time_s'],rain_path_g=float(rw[j].sum()),snow_path_g=float(sw[j].sum()),excluded_rain_g=float(b1[j].sum()),excluded_snow_g=float(b2[j].sum()),supported=bool(b1[j].sum()+b2[j].sum()<.0001),baseline_max_abs_W_m2=diff,delta_surface_down=float(f[1,j,0]-fc[1,j,0]),delta_TOA_up=float(f[0,j,-1]-fc[0,j,-1]),delta_column_heating=float(((f[0,j,0]-f[1,j,0])-(f[0,j,-1]-f[1,j,-1]))-((fc[0,j,0]-fc[1,j,0])-(fc[0,j,-1]-fc[1,j,-1]))))
   out.append(entry)
np.savez_compressed('snapshot-precip-flux.npz',**flux,rain_path=rw,snow_path=sw,rain_re=rr,snow_geometric_re=sr,p=pp,T=T)
json.dump(dict(imposed=rows,snapshots=out,scope='Actual RRTMGP absorption LW/two-stream SW; published band tables; ice solid column proxy, no prognostic actual habit; unsupported mass omitted and reported, never clipped; no coupled time integration'),open('precip-radiation-results.json','w'),indent=2)
print('imposed',len(rows),'snapshot rows',len(out),'supported',sum(x['supported'] for x in out))
for o in out:
 if o['case']=='cold_snow' and o['time_s']==0:print(o)
