"""Run pinned upstream pyRTE-RRTMGP against RFMIP. Research-only inputs remain external."""
import os,sys,json,time,hashlib
from pathlib import Path
import numpy as np,xarray as xr
from pyrte_rrtmgp import rte
from pyrte_rrtmgp.rrtmgp import GasOptics
from pyrte_rrtmgp.tests import RFMIP_GAS_MAPPING,ERROR_TOLERANCE
ROOT=Path(__file__).resolve().parent
R=ROOT/'reference'
assert ERROR_TOLERANCE==7e-4
def input_data():
    a=xr.load_dataset(R/'inputs.nc',decode_cf=False)
    a=a.rename_vars({v:k for k,v in RFMIP_GAS_MAPPING.items()})
    for k in RFMIP_GAS_MAPPING:
        # Same original conversion used in pinned official test.
        if hasattr(a[k],'units'):a[k]*=float(a[k].units)
        a[k].attrs['units']='1'
    return a
def coarsen(a,n):
    if n==60:return a.copy(deep=True),np.arange(61)
    assert 60%n==0
    idx=np.arange(0,61,60//n);p=a.pres_level.values.astype(float);dp=np.diff(p,axis=-1)
    # Preserve pressure-weighted average temperature and H2O/O3 mole fraction.
    # Exact interface temperatures kept. Not identical to a full-column layer model.
    b=a.drop_dims(['layer','level']).copy(deep=True)
    pnew=p[:,idx];b['pres_level']=(('site','level'),pnew)
    b['pres_layer']=(('site','layer'),.5*(pnew[:,1:]+pnew[:,:-1]))
    b['temp_level']=(('expt','site','level'),a.temp_level.values[:,:,idx])
    for name in ['temp_layer','h2o','o3']:
        v=a[name].values.astype(float)
        avg=np.stack([np.sum(v[:,:,i:j]*dp[:,i:j],axis=-1)/np.sum(dp[:,i:j],axis=-1) for i,j in zip(idx[:-1],idx[1:])],axis=-1)
        b[name]=(a[name].dims,avg);b[name].attrs=a[name].attrs
        assert np.max(abs(np.sum(avg*np.diff(pnew,axis=-1),axis=-1)-np.sum(v*dp,axis=-1)))<1e-5
    for name in ['pres_level','pres_layer','temp_level']:b[name].attrs=a[name].attrs
    return b,idx
def run(kind,gpoints,n,batch=3,label=""):
    g=GasOptics(file_path=str(R/f'rrtmgp-gas-{kind}-g{gpoints}.nc'))
    a,idx=coarsen(input_data(),n)
    a['pres_level']=np.maximum(a.pres_level,g.press_min)
    ups=[];downs=[];t0=time.perf_counter()
    for i in range(0,a.sizes['expt'],batch):
        c=a.isel(expt=slice(i,i+batch)).copy(deep=True)
        g.compute(c)
        fl=c.rte.solve(add_to_input=False)
        for key,coll in [(kind+'_flux_up',ups),(kind+'_flux_down',downs)]:
            z=np.array(fl[key].transpose('expt','site','level').values)
            assert np.isfinite(z).all()
            coll.append(z)
        print(kind,gpoints,n,i,'done',round(time.perf_counter()-t0,3),flush=True)
    up,down=np.concatenate(ups),np.concatenate(downs);elapsed=time.perf_counter()-t0
    assert up.shape==(18,100,n+1) and down.shape==up.shape
    path=ROOT/f'flux-{kind}{gpoints}-{n}{label}.npz'
    np.savez_compressed(path,up=up,down=down,idx=idx)
    rec={'kind':kind,'gpoints':gpoints,'layers':n,'batch':batch,'shape':list(up.shape),'elapsed_compute_s':elapsed,'seconds_per_column':elapsed/1800,'pressure_min_Pa':float(g.press_min),'output':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    (ROOT/f'run-{kind}{gpoints}-{n}{label}.json').write_text(json.dumps(rec,indent=2)+'\n')
    print('complete',json.dumps(rec),flush=True)
if __name__=='__main__':
    run(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]) if len(sys.argv)>4 else 3,sys.argv[5] if len(sys.argv)>5 else '')
