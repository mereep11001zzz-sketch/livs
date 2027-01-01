import json,numpy as np
from pathlib import Path
P=json.load(open('GATES-FROZEN.json'))
rows=json.load(open('column-results.json'));matrix=json.load(open('matrix.json'));local=json.load(open('local-results.json'));refs=json.load(open('reference-results.json'))
prior=json.load(open('R14-column-results.json'));wref={r['case']:r['WRF'] for r in json.load(open('R10-matched-ground.json')) if r['n']==80 and r['dtcap']==2.5}
checks=[]
def test(name,ok,**other):checks.append(dict(name=name,passed=bool(ok),**other))
def get(case,vap,collision=0,settle=-1,n=80,B=48,dt=2.5):
 return next(r for r in rows if r['case']==case and r['vapor_mode']==vap and r['collision_mode']==collision and r['settle_mode']==settle and r['n']==n and r['B']==B and r['dtcap']==dt)
test('matrix_complete',len(rows)==len(matrix),expected=len(matrix),actual=len(rows))
for r in rows:
 test(r['key']+'_duration',r['completed'] and r['time_s']==1800,actual=r['time_s'],reason=r['reason'])
 test(r['key']+'_five_ledgers',max(r[k] for k in ['water_relative','energy_relative','number_relative','rime_relative','rime_volume_relative'])<1e-10,actual=max(r[k] for k in ['water_relative','energy_relative','number_relative','rime_relative','rime_volume_relative']))
 test(r['key']+'_domain',r['overflow_kg']/r['initial_water']<=P['overflow_mass_relative_max'],actual=r['overflow_kg']/r['initial_water'])
 if r['vapor_mode']>0:
  test(r['key']+'_local_saturation',max(x[3] for x in r['vapor_diagnostics'])<=1e-10,actual=max(x[3] for x in r['vapor_diagnostics']))
 # signed vapor ledger matches phase resolved diagnostics, distinct from activation
 v=sum(d[7]-d[8] for d in r['vapor_diagnostics'])
 test(r['key']+'_phase_transfer_reconcile',abs(v-r['ledger'][7])<1e-9,absolute_error=abs(v-r['ledger'][7]))
for i,r in enumerate(local+refs):
 if r.get('passed') is not None:test('local_or_ref_%03d'%i,r['passed'],kind=r['name'])
# exact R14 matched baseline comparisons
for c,idx in [('dry_snow',55),('mixed_seeded',56),('cold_snow',53)]:
 a=get(c,0,3);p=next(r for r in prior if r['key']==f'case-{idx:03}')
 assert p['case']==c and p['collision_mode']==3
 test('R14_replay_'+c,abs(a['ground_total']-p['ground_total'])<1e-12,actual=a['ground_total'],expected=p['ground_total'])
comp=[]
for c in wref:
 p=next(r for r in prior if r['case']==c and r['mode']==1 and r['n']==80 and r['B']==48 and r['dtcap']==2.5 and r['collision_mode']==0 and r['shape']==('bounded' if c in ['cold_snow','warm_nose_snow','dry_snow'] else 'gamma') and r['habit']=='column_8elements')
 row=dict(case=c,R14=p['ground_total'],WRF=wref[c])
 for v in (2,4,5):
  try:a=get(c,v)
  except StopIteration:continue
  err=abs(a['ground_total']-wref[c]);row[f'R15_v{v}']=a['ground_total'];row[f'err_v{v}']=err
  test(f'ground_{c}_v{v}',err<=P['ground_reference_abs_kg_m2'],actual=a['ground_total'],reference=wref[c],error=err)
 comp.append(row)
conv=[]
for r in rows:
 if r['vapor_mode'] not in (2,4,5) or r['collision_mode'] or r['settle_mode']!=-1 or (r['n'],r['B'],r['dtcap'])==(80,48,2.5):continue
 a=get(r['case'],r['vapor_mode']);err=abs(r['ground_total']-a['ground_total']);tol=max(P['ground_grid_abs_floor_kg_m2'],P['ground_grid_relative_max']*abs(a['ground_total']))
 x=dict(case=r['case'],vapor_mode=r['vapor_mode'],key=r['key'],n=r['n'],B=r['B'],dtcap=r['dtcap'],ground=r['ground_total'],base=a['ground_total'],error=err,tolerance=tol)
 conv.append(x);test('convergence_'+r['key'],err<=tol,**x)
for mode in (1,2,3,4):
 a=next(r for r in refs if r.get('X')==14.9 and r['mode']==mode)
 test('Field_summary_compatibility_mode'+str(mode),a['within'],actual=a['combined'],scope='within published sensitivity span, not independent validation')
cross=json.load(open('crossing-results.json'))
for k,r in enumerate(cross):
 test('crossing_phasewide_water_'+str(k),r['phase_wide']['water_error']<1e-12,actual=r['phase_wide']['water_error'])
 test('crossing_split_counterexample_'+str(k),r['double_count_reproduced'],extra=r['extra_transfer'],scope='counterexample reproduced, split approach not adopted')
# R14 and unresolved physics gates not silently bypassed
test('independent_ice_habit_and_rime_capacitance',False,reason='raw particle measurements not obtained; sphere/aggregate surrogates')
test('kinetic_attachment_Kohler_and_nucleation',False,reason='continuum approximation without surface kinetics, aerosol chemistry')
test('original_unbounded_spectrum_domain',False,reason='R14 genuine initial overflow preserved; bounded cases do not validate tail')
test('warm_rain_collection_physics',False,reason='R14 constant efficiency and velocity dispersion retained')
test('mixed_phase_simultaneous_coupled_exchange',False,reason='four sequential groups; timestep check still required')
spec=json.load(open('spectral-results.json'))
for B in (32,48,64,96):
 t=[r for r in spec if r['B']==B]
 # exploratory number and mass both 3% of initial total (R14 moment gate reused, not observational)
 e=max(max(r['number_abs_error'],r['mass_abs_error']) for r in t)
 test(f'spectral_fixed_reservoir_exploratory_B{B}',e<=.03,actual=e,scope='initial-total absolute fraction; diagnostic only')
test('global_coupled_climate',False,reason='not rerun; prior R06 physical qualification failed')
json.dump(comp,open('comparison.json','w'),indent=2)
json.dump(conv,open('convergence.json','w'),indent=2)
# Height/time exposure proxy from saved output, not residence trajectories.
ar=np.load('column-profiles.npz');out=[]
for r in rows:
 if r['case']!='dry_snow' or r['collision_mode']!=3:continue
 h=ar[r['key']+'-hist'];pr=ar[r['key']+'-profile'];t=h[:,0]
 ice=h[:,4]+h[:,5];exposure=float(np.trapezoid(ice,t))
 out.append(dict(key=r['key'],vapor_mode=r['vapor_mode'],settle_mode=r['settle_mode'],ground=r['ground_total'],ice_mass_time_kg_s_m2=exposure,net_transfer=r['ledger'][7],snow_vapor_return=r['vapor_diagnostics'][4][8] if r['vapor_mode']!=5 else None,small_ice_vapor_return=r['vapor_diagnostics'][3][8] if r['vapor_mode']!=5 else None,all_ice_vapor_return=r['vapor_diagnostics'][3][8]+r['vapor_diagnostics'][4][8],snow_bound_diffusional=r['vapor_diagnostics'][4][5],snow_bound_other=r['vapor_diagnostics'][4][6]))
json.dump(out,open('dry-factorial.json','w'),indent=2)
res=dict(passed=sum(r['passed'] for r in checks),failed=sum(not r['passed'] for r in checks),checks=checks,adopted=False)
json.dump(res,open('audit-results.json','w'),indent=2)
print('pass',res['passed'],'fail',res['failed'],'checks',len(checks))
print('failed:',[r['name'] for r in checks if not r['passed']])
print('comparison',comp);print('dry',out);print('convergence',conv)
