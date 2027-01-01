"""Pinned pyRTE-RRTMGP actual cloudy gas+cloud solver, official all-sky and controlled cloud cases."""
import json,time
import numpy as np,xarray as xr
from pathlib import Path
from pyrte_rrtmgp import rte
from pyrte_rrtmgp.rrtmgp import GasOptics, CloudOptics
from pyrte_rrtmgp.examples import compute_RCE_profiles,compute_RCE_clouds
R=Path('reference')
def profiles(n=24):
 a=compute_RCE_profiles(300,n,72)
 for k,v in dict(co2=348e-6,ch4=1650e-9,n2o=306e-9,n2=.7808,o2=.2095,co=0.).items():a[k]=v
 return a
def solve(a,kind,gpts,mu=.86):
 cl=CloudOptics(file_path=str(R/f'rrtmgp-clouds-{kind}-bnd.nc'))
 g=GasOptics(file_path=str(R/f'rrtmgp-gas-{kind}-g{gpts}.nc'))
 if kind=='lw':c=cl.compute(a,problem_type=rte.OpticsTypes.ABSORPTION)
 else:c=cl.compute(a)
 o=g.compute(a,add_to_input=False)
 if kind=='lw':o['surface_emissivity']=.98
 else:
  o['surface_albedo_direct']=.06;o['surface_albedo_diffuse']=.06;o['mu0']=mu
 f=c.rte.add_to(o,delta_scale=kind=='sw').rte.solve(add_to_input=False)
 return np.stack([f[k].transpose('column','level').values for k in (kind+'_flux_up',kind+'_flux_down')])
def official(kind,gpts):
 a=profiles();cl=CloudOptics(file_path=str(R/f'rrtmgp-clouds-{kind}-bnd.nc'))
 a=a.merge(compute_RCE_clouds(cl,a.pres_layer,a.temp_layer))
 t=time.perf_counter();f=solve(a,kind,gpts)
 ref=xr.load_dataset(R/f'rrtmgp-allsky-{kind}-no-aerosols.nc',decode_cf=False)
 r=np.stack([ref[kind+'_flux_up'].T.values,ref[kind+'_flux_dn'].T.values])
 assert f.shape==r.shape
 np.savez_compressed(f'official-{kind}{gpts}.npz',flux=f,ref=r,lwp=a.lwp.values,iwp=a.iwp.values,rel=a.rel.values,rei=a.rei.values,p=a.pres_level.values,T=a.temp_layer.values)
 tol=.0007 if kind=='lw' else 1e-7
 return dict(kind=kind,gpoints=gpts,shape=list(f.shape),elapsed_s=time.perf_counter()-t,rmse=float(np.sqrt(np.mean((f-r)**2))),max_error=float(np.max(abs(f-r))),all_within=bool(np.allclose(f,r,atol=tol,rtol=1e-5)),values=f.size)
def custom_input():
 # One layer, identical temperature/pressure/gas profile; equal path vs phase, size and height.
 rows=[]
 for target in [285.,265.,230.]:
  for path in [0.,20.,100.,300.]:
   for fraction in ([0.] if path==0 else [0.,.5,1.] if target==265 else ([0.] if target==285 else [1.])):
    for rel,rei in ([(12.,60.)] if path==0 else [(8.,30.),(12.,60.),(18.,100.)]):
     rows.append(dict(target_T=target,path_g_m2=path,ice_fraction=fraction,rel_um=rel,rei_um=rei))
 a=profiles(len(rows));c=np.zeros_like(a.temp_layer);i=c.copy();rad=c.copy();diam=c.copy()
 for j,row in enumerate(rows):
  k=int(np.argmin(abs(a.temp_layer.values[j]-row['target_T'])));row['layer']=k;row['T']=float(a.temp_layer.values[j,k]);row['p']=float(a.pres_layer.values[j,k])
  c[j,k]=row['path_g_m2']*(1-row['ice_fraction']);i[j,k]=row['path_g_m2']*row['ice_fraction'];rad[j,k]=row['rel_um'] if c[j,k]>0 else 0;diam[j,k]=row['rei_um'] if i[j,k]>0 else 0
 for k,v in [('lwp',c),('iwp',i),('rel',rad),('rei',diam)]:a[k]=(a.temp_layer.dims,v)
 return a,rows
def coarsen(a,n):
 if n==72:return a.copy(deep=True),np.arange(73)
 idx=np.arange(0,73,72//n);p=a.pres_level.values;dp=abs(np.diff(p,axis=-1));b=a.drop_dims(['layer','level']).copy(deep=True)
 pnew=p[:,idx];b['pres_level']=(('column','level'),pnew);b['pres_layer']=(('column','layer'),.5*(pnew[:,1:]+pnew[:,:-1]));b['temp_level']=(('column','level'),a.temp_level.values[:,idx])
 for k in ['temp_layer','h2o','o3']:
  v=a[k].values;b[k]=(a[k].dims,np.stack([np.sum(v[:,s:e]*dp[:,s:e],axis=-1)/np.sum(dp[:,s:e],axis=-1) for s,e in zip(idx[:-1],idx[1:])],axis=-1))
 for path,r in [('lwp','rel'),('iwp','rei')]:
  w=a[path].values;v=a[r].values;wnew=np.stack([w[:,s:e].sum(axis=-1) for s,e in zip(idx[:-1],idx[1:])],axis=-1);sums=np.stack([(w[:,s:e]*v[:,s:e]).sum(axis=-1) for s,e in zip(idx[:-1],idx[1:])],axis=-1)
  b[path]=(a[path].dims,wnew);b[r]=(a[r].dims,np.divide(sums,wnew,out=np.zeros_like(wnew),where=wnew>0))
  assert np.allclose(wnew.sum(axis=-1),w.sum(axis=-1),atol=1e-12,rtol=0)
 return b,idx
def boundaries(f):
 # data bottom -> top: net up; absorbed in layer = divergence negative.
 net=f[0]-f[1];return np.stack([f[0,:,-1],f[1,:,0],net[:,0]-net[:,-1]],axis=-1)
if __name__=='__main__':
 official_rows=[official('lw',256),official('sw',224)]
 print('official',official_rows,flush=True)
 from pyrte_rrtmgp.tests import RFMIP_GAS_MAPPING
 a,rows=custom_input();results={};baseline={};compare=[];closure=0
 for k in RFMIP_GAS_MAPPING:
  if k not in a:a[k]=0.
 for kind,gp,n in [('lw',256,72),('sw',224,72),('lw',128,72),('sw',112,72),('lw',128,36),('sw',112,12),('sw',112,6)]:
  b,idx=coarsen(a,n);f=solve(b,kind,gp);net=f[0]-f[1];heat=-np.diff(net,axis=-1);cl=np.max(abs(heat.sum(axis=-1)-(net[:,0]-net[:,-1])))/max(np.max(abs(f)),1);closure=max(closure,float(cl));key=f'{kind}{gp}-{n}'
  vals=boundaries(f);results[key]=vals.tolist();np.savez_compressed('cloud-'+key+'.npz',flux=f,idx=idx,heat=heat,lwp=b.lwp.values,iwp=b.iwp.values,rel=b.rel.values,rei=b.rei.values,p=b.pres_level.values,T=b.temp_layer.values)
  if kind not in baseline:baseline[kind]=vals
  d=vals-baseline[kind];compare.append(dict(key=key,rmse=np.sqrt(np.mean(d*d,axis=0)).tolist(),max_abs=np.max(abs(d),axis=0).tolist(),mean_absorption_bias=float(np.mean(d[:,2])),closure=float(cl)))
  print(compare[-1],flush=True)
 json.dump(dict(official=official_rows,rows=rows,boundaries=results,comparisons=compare,max_energy_closure=closure,scope="24x72 official and conditional imposed clouds; no overlap prediction, no coupled dynamics"),open('radiation-results.json','w'),indent=2)
