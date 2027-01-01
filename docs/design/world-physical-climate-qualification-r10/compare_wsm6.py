"""Actual WRF v4.5.2 WSM6, unmodified scheme and radar module. Fixed column fixture."""
import numpy as np,json,subprocess
from mixed_column import fixture,F
from pathlib import Path
rows=[];arr={}
Path('wrf-inputs').mkdir(exist_ok=True)
Path('wrf-stdout').mkdir(exist_ok=True)
for case in F['cases']:
 for n,dt in [(40,10),(80,10),(160,10),(80,5),(80,2.5)]:
  f=fixture(n,case);md=f['md'];w=f['w'];r=w/md
  data=np.column_stack([f['T'],f['p'],f['rho'],np.full(n,f['dz']),r.T]);key=f'{case}-{n}-{dt}'
  inp=f'{n} {dt} {int(F["duration_s"]/dt)}\n'+'\n'.join(' '.join(format(v,'.17g') for v in row) for row in data)+'\n'
  Path('wrf-inputs',key+'.txt').write_text(inp)
  try:
   out=subprocess.run(['wrf-build/wsm6'],input=inp,text=True,capture_output=True,check=True,timeout=60)
   Path('wrf-stdout',key+'.txt').write_text(out.stdout+out.stderr)
   lines=out.stdout.splitlines();ix=next(j for j,l in enumerate(lines) if l.startswith('GROUND'));g=np.array([float(v) for v in lines[ix].split()[1:]])
   vals=np.array([[float(v) for v in l.split()] for l in lines[ix+1:] if l.strip()]);assert vals.shape==(n,7)
   wf=vals[:,1:]*md[:,None];error=abs(wf.sum()+g[0]-w.sum())/w.sum()
   row=dict(key=key,n=n,dt=dt,case=case,ground_total=float(g[0]),ground_snow_ice=float(g[1]),ground_graupel=float(g[2]),ground_rain=float(g[0]-g[1]-g[2]),initial_water=float(w.sum()),final_phase=wf.sum(axis=0).tolist(),water_relative=float(error),finite=bool(np.isfinite(vals).all()),status='executed')
   arr[key]=vals
  except Exception as e:row=dict(key=key,status='failed',error=repr(e))
  rows.append(row);print(row,flush=True)
json.dump(rows,open('wsm6-results.json','w'),indent=2);np.savez_compressed('wsm6-profiles.npz',**arr)
