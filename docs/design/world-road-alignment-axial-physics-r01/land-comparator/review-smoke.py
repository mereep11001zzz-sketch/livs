import pathlib, numpy as np, hashlib, json, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=pathlib.Path(__file__).parent; Q=P/'LL-4d'; f=np.load(Q/'MOST.00000.npz'); s=np.load(Q/'snapshots/MOST_SNAP.00000.npz'); m=np.load(P/'T21-remap.npz')
w=m['weights']; l=m['binary_land']; z=m['smoke_height']; sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert np.array_equal(f['time'],np.arange(1,5)*144-1) and np.array_equal(s['time'],f['time'])
assert all(np.all(np.isfinite(f[k])) for k in f.files) and all(np.all(np.isfinite(s[k])) for k in s.files)
assert np.array_equal(f['lsm'],np.broadcast_to(l,(4,32,64))) and np.array_equal(s['lsm'],f['lsm'])
assert np.max(abs(f['grnz']/9.80665-z))<.002
g=f['sg'][-1]/9.80665; err=g-z; a=(f['pr']*w).sum(axis=(1,2))*86400*1000
# pr unit m/s; W118 regular mode uses water depth equivalents.
def avg(x):return (x*w).sum(axis=(-2,-1))
j={'status':'actual 4-day land input smoke; not climate validation','src_ExoPlaSim':'3.4.2 GPLv2-or-later','binary_sha256':sha(Q/'most_plasim_t21_l10_p1.x'),'raw_time_steps':f['time'].tolist(),'snapshot_time_steps':s['time'].tolist(),'all_finite':True,'accepted_mask_exact':True,'accepted_ground_height_max_error_m':float(np.max(abs(f['grnz']/9.80665-z))),'spectral_height_min_max_m':[float(g.min()),float(g.max())],'spectral_height_RMSE_m':float(np.sqrt(avg(err**2))),'spectral_negative_ocean_land_cells':[int(((l==0)&(g<0)).sum()),int(((l==1)&(g<0)).sum())],'spectral_ocean_max_m':float(g[l==0].max()),'daily_global_P_mm':a.tolist(),'total_P_mm':float(a.sum()),'daily_global_T2m_C':(avg(f['tas'])-273.15).tolist(),'daily_global_PW_kg_m2':avg(f['prw']).tolist(),'daily_global_wind_max_m_s':np.hypot(f['ua'],f['va']).max(axis=(1,2,3)).tolist(),'files_sha256':{p.name:sha(p) for p in [Q/'MOST.00000.npz',Q/'MOST_SNAP.00000',Q/'MOST_DIAG.00000',Q/'MOST_REST.00000',Q/'snapshots/MOST_SNAP.00000.npz',P/'N032_surf_0169.sra']}}
(P/'land-smoke-review.json').write_text(json.dumps(j,indent=2))
np.savez_compressed(P/'land-smoke-core.npz',**{k:f[k] for k in ['time','lat','lon','lev','lsm','sg','grnz','tas','pr','prw','ps','ua','va','hus']})
# Actual input/output map, periodic roll to familiar -180..180, Gaussian latitude bands drawn true projected sin(lat).
fig,axes=plt.subplots(2,2,figsize=(13,8),layout='constrained')
for ax,title,data,cm,v0,v1 in zip(axes.ravel(),['Exact conservative land fraction','Binary land input accepted exactly','Input land-only elevation (m)','Actual spectral fitted terrain (m)'],[m['land_fraction'],f['lsm'][-1],z,g],['Blues','Blues','terrain','terrain'],[0,0,0,-450],[1,1,4800,4800]):
 im=ax.pcolormesh(np.linspace(-180-360/128,180-360/128,65),m['sinlat_edges'],np.roll(data,32,axis=1),cmap=cm,vmin=v0,vmax=v1,shading='flat');ax.set_title(title);ax.set_yticks(np.sin(np.radians(np.arange(-60,61,30))),np.arange(-60,61,30));fig.colorbar(im,ax=ax,shrink=.7)
fig.suptitle('LIVS WORLD119 | actual ExoPlaSim T21 land-boundary smoke')
fig.savefig(P/'LIVS-WORLD119-land-smoke.png',dpi=140)
print(json.dumps(j,indent=2))
