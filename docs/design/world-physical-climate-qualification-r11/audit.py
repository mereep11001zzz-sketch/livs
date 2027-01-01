"""Recompute checks from saved results and arrays; failed model gates not hidden."""
import json,math,numpy as np
from pathlib import Path
P=Path(__file__).resolve().parent
load=lambda name:json.load(open(P/name))
c=load('GATES-FROZEN.json');r=load('guarded-results.json');p=load('particle-controls.json');o=load('optical-controls.json');f=load('precip-radiation-results.json');ref=load('R10-matched-ground.json')
checks=[]
def rec(name,passed,actual,limit):checks.append(dict(name=name,status='PASS' if passed else 'FAIL',actual=actual,criterion=limit))
def limited(name,value,lim):rec(name,value<=lim,value,lim)
rec('guarded planned cases',len(r)==52,len(r),52)
lim=[x for x in r if x['completed']];fail=[x for x in r if not x['completed']]
limited('water closure executed complete',max(x['water_relative'] for x in lim),c['water_relative_max'])
limited('energy closure executed complete',max(x['energy_relative'] for x in lim),c['energy_relative_max'])
rec('all mean size-domain cases complete',not fail,len(fail),0)
A=np.load(P/'guarded-profiles.npz');finite=all(np.isfinite(A[x['key']+'-prof']).all() and A[x['key']+'-prof'][:,:10,:].min()>=0 for x in r)
rec('saved mass/number finite nonnegative',finite,len(r),'all')
rec('failure states preserved',all(x['failure'] and len(A[x['key']+'-time'])==len(A[x['key']+'-prof']) for x in fail),len(fail),'every failed case')
local=p['local'];limited('constant kernel analytic',max(x.get('relative',0) for x in local),c['constant_kernel_relative_max'])
limited('constant kernel independent ODE',max(x.get('ode_error',0) for x in local),c['constant_kernel_relative_max'])
limited('riming temperature latent',max(x.get('temperature_error',0) for x in local),c['latent_temperature_abs_K'])
limited('riming mass',max(x.get('water_error',0) for x in local),1e-12)
limited('riming collector count unchanged',max(x.get('collector_count_error',0) for x in local),1e-12)
sort=[x for x in p['sorting'] if x['bins']==1600]
limited('ballistic sectional mass absolute',max(abs(x['section_mass']-x['ref_mass']) for x in sort),.0001)
limited('ballistic sectional number absolute',max(abs(x['section_number']-x['ref_number']) for x in sort),.0001)
rec('same-speed number transport physical',all(abs(x['same_speed_number']-x['ref_number'])<=.01 for x in sort),max(abs(x['same_speed_number']-x['ref_number']) for x in sort),.01)
limited('Mie independent SciPy',max(x['relative'] for x in o['mie_checks']),c['mie_scipy_relative_max'])
s={(x['phase'],x['lambda_um'],x['L_um'],x['n']):x for x in o['spectral']}
quad=max(abs(x['ext_m2kg']-s[k[:-1]+(64,)]['ext_m2kg'])/x['ext_m2kg'] for k,x in s.items() if k[-1]==128)
limited('PSD mass extinction 64/128 convergence',quad,c['optical_quadrature_relative_max'])
rec('Mie scattering <= extinction',all(x['sca_m2kg']<=x['ext_m2kg']*(1+1e-8) and x['sca_m2kg']>=0 and abs(x['asym'])<=1 for x in o['spectral']),len(o['spectral']),'all')
limited('R10 cloud-only flux reproduced',max(x['baseline_max_abs_W_m2'] for x in f['snapshots']),1e-8)
limited('imposed radiative flux-divergence closure',max(x[k]['closure'] for x in f['imposed'] for k in ['sw','lw']),1e-8)
limited('clear no added radiation',max(abs(x[k][v]) for x in f['imposed'] if x['path_g_m2']==0 for k in ['sw','lw'] for v in ['delta_surface_down','delta_TOA_up']),1e-8)
rec('no unsupported mass in porous area mapping',all(x['supported'] for x in f['snapshots'] if x['mapping']=='porous_area'),sum(not x['supported'] for x in f['snapshots'] if x['mapping']=='porous_area'),0)
rec('geometric radius mapping full coverage',all(x['supported'] for x in f['snapshots'] if x['mapping']=='geometric_radius_sensitivity'),sum(not x['supported'] for x in f['snapshots'] if x['mapping']=='geometric_radius_sensitivity'),0)
# Matched reference comparison: partial duration never substitute as a 30 min answer.
compare=[]
for x in r:
 if x['n']==80 and x['dtcap']==2.5 and x['scale']==1 and not x['disabled']:
  b=next(y for y in ref if y['case']==x['case'] and y['n']==80 and y['dtcap']==2.5)
  compare.append(dict(case=x['case'],method=x['method'],R10_constant=b['R10_constant'],R10_moment=b['R10_moment'],WRF=b['WRF'],R11=x['ground_total'] if x['completed'] else None,time_s=x['time_s'],ground_error=abs(x['ground_total']-b['WRF']) if x['completed'] else None,pass_ref=x['completed'] and abs(x['ground_total']-b['WRF'])<=c['ground_reference_abs_kg_m2']))
rec('all reference cases agree',all(x['pass_ref'] for x in compare),sum(not x['pass_ref'] for x in compare),0)
grid=[]
for case in sorted({x['case'] for x in r}):
 a=next(x for x in r if x['case']==case and x['method']=='mono' and x['n']==80 and x['dtcap']==2.5);b=next(x for x in r if x['case']==case and x['method']=='mono' and x['n']==160)
 tol=max(c['ground_grid_abs_floor_kg_m2'],c['ground_grid_relative_max']*abs(b['ground_total']))
 grid.append(dict(case=case,complete=a['completed'] and b['completed'],delta=abs(a['ground_total']-b['ground_total']) if a['completed'] and b['completed'] else None,tolerance=tol,passed=a['completed'] and b['completed'] and abs(a['ground_total']-b['ground_total'])<=tol))
rec('all grid comparison cases',all(x['passed'] for x in grid),sum(not x['passed'] for x in grid),0)
out=dict(checks=checks,complete=len(lim),failed=len(fail),reference_compare=compare,grid=grid,passed=sum(x['status']=='PASS' for x in checks),failed_gates=sum(x['status']=='FAIL' for x in checks),global_status='FAIL inherited R06; no global run')
print(json.dumps(out,indent=2))
(P/'audit-results.json').write_text(json.dumps(out,indent=2)+'\n')
