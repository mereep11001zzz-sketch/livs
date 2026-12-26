import pathlib, numpy as np, hashlib, json, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=pathlib.Path(__file__).parent
z=np.fromfile(P.parent/'w119-terrain-k5/work/K.bin','<i2').reshape(1500,3000)
L=np.fromfile(P.parent/'w119-terrain-k5/work/land.bin','u1').reshape(z.shape).astype(bool)
native=np.where(L,z,0)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
out={}; fig,ax=plt.subplots(2,3,figsize=(14,8),layout='constrained')
for row,n in enumerate((32,64)):
 R=P/f'N{n:03}';Q=R/'LL-1d';m=np.load(R/'T21-remap.npz'); f=np.load(Q/'MOST.00000.npz'); s=np.load(Q/'snapshots/MOST_SNAP.00000.npz')
 w=m['weights']; l=m['binary_land']; h=m['smoke_height'];g=f['sg'][-1]/9.80665;err=g-h
 assert np.array_equal(f['time'],[143]) and np.array_equal(s['time'],f['time'])
 assert all(np.isfinite(f[k]).all() for k in f.files) and all(np.isfinite(s[k]).all() for k in s.files)
 assert np.array_equal(f['lsm'][0],l) and np.array_equal(s['lsm'],f['lsm'])
 assert np.max(abs(f['grnz']/9.80665-h))<.002
 def avg(x):return (x*w).sum(axis=(-2,-1))
 # same native grid comparison via conservative intersection mapping (piecewise constant coarse fields).
 t=m['sinlat_edges']; se=1-2*np.arange(1501)/1500
 A=np.maximum(0,np.minimum(t[:-1,None],se[None,:-1])-np.maximum(t[1:,None],se[None,1:]))
 x=-180+np.arange(3001)*.12; lon=m['longitude']; d=360/(2*n)
 B=np.zeros((2*n,3000))
 for k in [-360,0,360]:
    B+=np.maximum(0,np.minimum(lon[:,None]+d/2,x[None,1:]+k)-np.maximum(lon[:,None]-d/2,x[None,:-1]+k))
 # Integral of squared differences of piecewise constant model versus native cell values, rather than averaging before error.
 def common_rmse(y):
    return float(np.sqrt(max(0,avg(y**2)+(native.astype(float)**2).mean()-2*avg(y*m['whole_cell_mean_height']))))
 rec=(A.T@g@B)/(2/1500*.12)
 assert abs(rec.mean()-avg(g))<1e-10
 o=dict(model_grid=[n,2*n],time_steps=f['time'].tolist(),snapshot_time_steps=s['time'].tolist(),all_fields_finite=True,land_mask_exact=True,ground_height_max_error_m=float(np.max(abs(f['grnz']/9.80665-h))),spectral_min_m=float(g.min()),spectral_max_m=float(g.max()),spectral_fit_RMSE_m=float(np.sqrt(avg(err**2))),spectral_ocean_max_m=float(g[l==0].max()),spectral_ocean_RMSE_m=float(np.sqrt(avg(np.where(l==0,g**2,0))/avg(1-l))),spectral_negative_land_cells=int(((l==1)&(g<0)).sum()),spectral_negative_ocean_cells=int(((l==0)&(g<0)).sum()),spectral_negative_land_area_fraction=float(avg((l==1)&(g<0))),spectral_ocean_above100m_area_fraction=float(avg((l==0)&(g>100))),native_common_input_RMSE_m=common_rmse(h),native_common_spectral_RMSE_m=common_rmse(g),daily_global_P_mm=float(avg(f['pr'][0])*86400*1000),daily_global_T2m_C=float(avg(f['tas'][0])-273.15),daily_global_PW_kg_m2=float(avg(f['prw'][0])),binary_sha256=sha(Q/f'most_plasim_t{21 if n==32 else 42}_l10_p1.x'),files_sha256={str(p.relative_to(Q)):sha(p) for p in [Q/'MOST.00000.npz',Q/'MOST_SNAP.00000',Q/'MOST_DIAG.00000',Q/'MOST_REST.00000',Q/'snapshots/MOST_SNAP.00000.npz']})
 out[str(n)]=o
 np.savez_compressed(R/'actual-core.npz',**{k:f[k] for k in ['time','lat','lon','lsm','sg','grnz','tas','pr','prw','ps']})
 for a, title, data, cmap, lo, hi in zip(ax[row],['Input grid / m','Actual spectral grid / m','Spectral − input / m'],[h,g,err],['terrain','terrain','RdBu_r'],[-500,-500,-1500],[6500,6500,1500]):
    im=a.pcolormesh(np.linspace(-180-d/2,180-d/2,2*n+1),t,np.roll(data,n,axis=1),cmap=cmap,vmin=lo,vmax=hi,shading='flat')
    a.set_title(f'T{21 if n==32 else 42} | {title}'); a.set_yticks(np.sin(np.radians(np.arange(-60,61,30))),np.arange(-60,61,30));fig.colorbar(im,ax=a,shrink=.7)
fig.suptitle('LIVS WORLD120 | matched K5 terrain, actual ExoPlaSim resolution comparison')
fig.savefig(P/'LIVS-WORLD120-resolution.png',dpi=140)
(P/'resolution-review.json').write_text(json.dumps({'status':'actual matched 1-day input comparison, no climate adoption','native_K5_SHA256':hashlib.sha256(z.tobytes()).hexdigest(),'T21_T42':out},indent=2))
print(json.dumps(out,indent=2))
