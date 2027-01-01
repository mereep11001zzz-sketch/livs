"""Predefine adaptive interfaces around imposed cloud and fixed 72-layer reference.
No fitting to flux; same n for all profiles, each column may have its own interface pressure.
"""
import numpy as np,json,xarray as xr
from run_cloud_radiation import custom_input,solve,boundaries
from pyrte_rrtmgp.tests import RFMIP_GAS_MAPPING
def adaptive(a,rows,n):
 b=a.drop_dims(['layer','level']).copy(deep=True);indices=[]
 for row in rows:
  k=row['layer']
  # Allocate other cells proportionate to available layers; preserve cloud interval exactly.
  left=max(1,min(n-2,round((n-1)*k/71)));right=n-1-left
  idx=np.r_[np.linspace(0,k,left+1).round().astype(int),np.linspace(k+1,72,right+1).round().astype(int)]
  assert len(idx)==n+1 and np.all(np.diff(idx)>0)
  indices.append(idx)
 idx=np.array(indices);p=a.pres_level.values;dp=abs(np.diff(p,axis=-1));pnew=np.take_along_axis(p,idx,axis=1)
 b['pres_level']=(('column','level'),pnew);b['pres_layer']=(('column','layer'),.5*(pnew[:,1:]+pnew[:,:-1]));b['temp_level']=(('column','level'),np.take_along_axis(a.temp_level.values,idx,axis=1))
 for k in ['temp_layer','h2o','o3']:
  v=a[k].values;b[k]=(a[k].dims,np.array([[np.sum(v[j,s:e]*dp[j,s:e])/np.sum(dp[j,s:e]) for s,e in zip(ix[:-1],ix[1:])] for j,ix in enumerate(idx)]))
 for path,r in [('lwp','rel'),('iwp','rei')]:
  w=a[path].values;v=a[r].values
  wn=np.array([[w[j,s:e].sum() for s,e in zip(ix[:-1],ix[1:])] for j,ix in enumerate(idx)])
  su=np.array([[(w[j,s:e]*v[j,s:e]).sum() for s,e in zip(ix[:-1],ix[1:])] for j,ix in enumerate(idx)])
  b[path]=(a[path].dims,wn);b[r]=(a[r].dims,np.divide(su,wn,out=np.zeros_like(wn),where=wn>0))
  assert np.allclose(wn.sum(axis=-1),w.sum(axis=-1),atol=1e-12,rtol=0)
 return b,idx
if __name__=='__main__':
 a,rows=custom_input()
 for k in RFMIP_GAS_MAPPING:
  if k not in a:a[k]=0.
 out=[]
 for kind,gpts,n in [('lw',128,36),('lw',128,24),('lw',128,12),('sw',112,24),('sw',112,12),('sw',112,6)]:
  full=np.load('cloud-'+('lw256' if kind=='lw' else 'sw224')+'-72.npz')['flux']
  b,idx=adaptive(a,rows,n);f=solve(b,kind,gpts);d=boundaries(f)-boundaries(full)
  key=f'{kind}{gpts}-{n}-adaptive'
  np.savez_compressed('cloud-'+key+'.npz',flux=f,idx=idx,lwp=b.lwp.values,iwp=b.iwp.values,rel=b.rel.values,rei=b.rei.values,p=b.pres_level.values,T=b.temp_layer.values)
  row=dict(key=key,rmse=np.sqrt(np.mean(d*d,axis=0)).tolist(),max_abs=np.max(abs(d),axis=0).tolist(),mean_absorption_bias=float(np.mean(d[:,2])))
  print(row,flush=True);out.append(row)
 json.dump(out,open('adaptive-results.json','w'),indent=2)
