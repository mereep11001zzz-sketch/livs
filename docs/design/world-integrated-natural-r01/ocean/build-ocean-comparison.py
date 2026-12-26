#!/usr/bin/env python3
"""W109: extract exact W53 field solver and W54 diagnostic ocean equations from frozen source.
W54 air adjustment is supplied to separate W109 climate pass; no claim of calibrated dynamics."""
import argparse,hashlib,json,math,time
from pathlib import Path
import numpy as np
from scipy import sparse,ndimage
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--work',type=Path,required=True);p.add_argument('--mode',choices=['new','old','both','L'],default='both');a=p.parse_args()
s=a.source;o=a.out;o.mkdir(parents=True,exist_ok=True);a.work.mkdir(parents=True,exist_ok=True)
def sha(x):return hashlib.sha256(x).hexdigest()
def arraysha(x):return sha(x.tobytes())
def save(n,x):(o/n).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
S=read=np.load(s/'elevation-candidate.npz');old={k:S[k] for k in S.files}
er=json.loads((s/'elevation-review.json').read_text())
assert arraysha(old['height_m'])==er['integer_grid_sha256']=='95440513468b98adff1e760bd03559bb6891e94e68645fde585afb4a484df131'
new={k:v.copy() for k,v in old.items()}
i=np.load(s/'island-patch.npz');rr0,rr1,cc0,cc1=i['crop']
for k in new: new[k][rr0:rr1,cc0:cc1]=i[k]
patch=np.load(s/'terrain-C-patch.npz')
for k,j in [('height_m','height_m'),('landmask','new_land'),('oceanmask','new_ocean')]:new[k][patch['rows'],patch['cols']]=patch[j]
top=np.load(s/'combined-land-topology.npz');assert np.array_equal(new['landmask'],top['landmask']) and np.array_equal(new['oceanmask'],top['largest_ocean_4near'])
assert not (new['landmask']&new['oceanmask']).any()
assert (new['height_m'][new['landmask']]>0).all() and (new['height_m'][new['oceanmask']]<0).all()
wsrc=(s/'build-climate.py').read_text()
wscript=wsrc.split('# exact source fractions in aligned 5 x 5 cells, never replace masks or topology by majority.')[1].split('# Conservative vapor, soil and snow ledgers;')[0]
osrc=(s/'build-ocean.py').read_text()
ostart=osrc.index("H,W=c['ocean_fraction'].shape")
oend=osrc.index('# Paired sensitivity calculation:')
oscript=osrc[ostart:oend]
def model(z,tag):
  t=time.time();print(tag,'start',flush=True)
  env=dict(np=np,ndimage=ndimage,cKDTree=cKDTree,R=1250.,H=1500,W=3000,z=z,land=z['landmask'],ocean=z['oceanmask'],water=~(z['landmask']|z['oceanmask']))
  exec(compile(wscript,'W53 exact seasonal-fields','exec'),env)
  c={k:np.stack([f[j] for f in env['fields']]) for k,j in [('wind_e','u'),('wind_n','v'),('temperature','T')]}
  c.update(land_fraction=env['L'],ocean_fraction=env['O'],inland_fraction=env['J'])
  print(tag,'wind done',flush=True)
  e=dict(np=np,sparse=sparse,ndimage=ndimage,cKDTree=cKDTree,splu=splu,R=1250.,z=z,c=c)
  # W54 source unchanged; extra progress prints after LU and thermal loop do not affect values.
  script=oscript.replace('solver=splu(A)','solver=splu(A);print("W54 LU complete",flush=True)').replace('for yr in range(3):','for yr in range(3):\n    print("W54 heat cycle",yr,flush=True)')
  exec(compile(script,'W54 exact closed ocean diagnostic','exec'),e)
  wet=e['wet'];sol=e['sol'];delta=e['delta'];oa=e['ocean_adj'];la=e['land_adj']
  fx=np.stack([f['fx'] for f in sol]);fy=np.stack([f['fy'] for f in sol]);sst=np.stack(e['sst']);control=np.stack(e['base'])
  checks={'ocean_fraction_exact':bool(np.array_equal(e['coverage'],c['ocean_fraction'])),'full_water_active':bool(np.all(e['coverage'][wet]==1)),'land_cross_face_zero':bool(np.all(fx[:,~e['uxmask']]==0) and np.all(fy[:,~e['uymask']]==0)),'finite':bool(all(np.isfinite(x).all() for x in [fx,fy,sst,control,oa,la])),'delta_equals_sst_minus_control':bool(np.array_equal(delta,sst-control)),'sst_unresolved_delta_zero':bool(np.all(delta[:,~wet]==0)),'flux_divergence_ok':max(f['net_div'] for f in sol)<1e-10,'linear_solve_ok':max(f['linear_residual'] for f in sol)<1e-7,'paired_advective_heat_residual_ok':e['heaterr']<1e-8}
  # Delta on unresolved cells is explicitly zero per original source; control and SST may differ only there by roundoff.
  checks['delta_equals_sst_minus_control']=bool(np.array_equal(delta[:,wet],(sst-control)[:,wet]))
  assert all(checks.values()),checks
  report={'tag':tag,'native_ocean_cells':int(z['oceanmask'].sum()),'native_land_cells':int(z['landmask'].sum()),'resolved_full_ocean_cells':int(wet.sum()),'resolved_native_equivalent_cells':int(wet.sum()*25),'resolved_percent_ocean':float(wet.sum()*25/z['oceanmask'].sum()*100),'active_vertices':int(e['n']),'four_seasons_linear_residual':[f['linear_residual'] for f in sol],'max_flux_divergence':max(f['net_div'] for f in sol),'paired_advective_heat_residual_max':e['heaterr'],'sst_delta_min_max_C_by_season':[[float(d[wet].min()),float(d[wet].max())] for d in delta],'sst_delta_rms_C_by_season':[float(np.sqrt(np.mean(d[wet]**2))) for d in delta],'source_wind_hash':sha(c['wind_e'].tobytes()+c['wind_n'].tobytes()),'source_height_hash':arraysha(z['height_m']),'source_land_hash':arraysha(z['landmask']),'source_ocean_hash':arraysha(z['oceanmask']),'result_hash':sha(fx.tobytes()+fy.tobytes()),'full_resolution_adjustment_hashes':{'ocean_air_adjustment':arraysha(oa),'land_air_adjustment':arraysha(la)},'checks':checks,'wall_s':round(time.time()-t,2)}
  save(tag+'-review.json',report)
  np.savez_compressed(a.work/(tag+'-ocean-current-candidate.npz'),wet=wet,vertex=e['vertex'],fx=fx,fy=fy,u=np.stack([f['u'] for f in sol]),v=np.stack([f['v'] for f in sol]),sst=sst,sst_control=control,sst_delta=delta,ocean_air_adjustment=oa,land_air_adjustment=la)
  if tag in ['new','L']:
    # Exact double adjustment fields stored in four season-specific files; f32 flux/temp for diagnostics only.
    np.savez_compressed(o/'wet-mask.npz',wet=wet,vertex=e['vertex'],ocean_fraction=c['ocean_fraction'],land_fraction=c['land_fraction'])
    for j in range(4):
      np.savez_compressed(o/f'ocean-season-{j}.npz',ocean_air_adjustment=oa[j],land_air_adjustment=la[j],fx=fx[j].astype('f4'),fy=fy[j].astype('f4'),sst=sst[j].astype('f4'),sst_control=control[j].astype('f4'),sst_delta=delta[j].astype('f4'))
    # Verify downstream precision exact; diagnostic flux quantization residual separately measured.
    oa2=np.stack([np.load(o/f'ocean-season-{j}.npz')['ocean_air_adjustment'] for j in range(4)])
    la2=np.stack([np.load(o/f'ocean-season-{j}.npz')['land_air_adjustment'] for j in range(4)])
    assert np.array_equal(oa2,oa) and np.array_equal(la2,la)
    report['exact_seasonal_adjustment_readback']=True
    f32err=[]
    for j in range(4):
      f=np.load(o/f'ocean-season-{j}.npz');x=f['fx'].astype('f8');y=f['fy'].astype('f8');f32err.append(float(np.max(np.abs(np.roll(x,-1,1)-x+y[:-1]-y[1:]))))
    report['diagnostic_float32_flux_divergence_max']=max(f32err)
    save(tag+'-review.json',report)
  print(tag,'done',report,flush=True)
  return report
if a.mode=='L':
  local=np.load(s/'L-from-C-height-patch.npz');candidate={k:v.copy() for k,v in new.items()};candidate['height_m'].flat[local['cell_id']]=local['height_m'];assert np.count_nonzero(candidate['height_m']!=new['height_m'])==len(local['cell_id']);assert (candidate['height_m'][candidate['landmask']]>0).all() and (candidate['height_m'][candidate['oceanmask']]<0).all();model(candidate,'L')
if a.mode in ['both','new']:model(new,'new')
if a.mode in ['both','old']:model(old,'old')
save('source-manifest.json',{'fixed_commit':'8b298edab8733e044cf81ce68df84f2ab5e67f0c','sha256':{f.name:sha(f.read_bytes()) for f in s.iterdir() if f.is_file() and not f.name.endswith('.tmp')},'source_files':{'elevation-candidate.npz':'world-elevation-r01/elevation-candidate.npz','elevation-review.json':'world-elevation-r01/elevation-review.json','build-climate.py':'world-climate-r01/build-climate.py','build-ocean.py':'world-ocean-r01/build-ocean.py','ocean-review.json':'world-ocean-r01/ocean-review.json','island-patch.npz':'world-minashiro-r01/island-patch.npz','terrain-C-patch.npz':'world-restored-region-comparison-r01/terrain/terrain-C-patch.npz','combined-land-topology.npz':'world-coastline-repair-r01/global/combined-land-topology.npz','L-from-C-height-patch.npz':'WORLD109 local L terrain output (same delivery; not fixed base commit)'},'native_world_radius_km':1250,'coarse_shape':[300,600],'source_scripts_exact_extract':True})
