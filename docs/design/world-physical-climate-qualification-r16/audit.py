import json,numpy as np
P=json.load(open('GATES-FROZEN.json'));m=json.load(open('matrix-complete.json'));rows=json.load(open('all-column-results.json'));previous=json.load(open('R15-column-results.json'))
spec=json.load(open('local-spectrum-results.json'));fixed=json.load(open('local-fixed-capacity-results.json'));weighted=json.load(open('local-weighted-results.json'));controls=json.load(open('cohort-control-results.json'));parcels=json.load(open('mixed-parcel-results.json'))
wref={r['case']:r['WRF'] for r in json.load(open('R10-matched-ground.json')) if r['n']==80 and r['dtcap']==2.5}
checks=[]
def test(name,ok,**other):checks.append(dict(name=name,passed=bool(ok),**other))
def get(case,K=1,dt=2.5,B=48,n=80,temporal=0,collision=0,shape=None):
 if shape is None:shape='bounded' if case in ['cold_snow','warm_nose_snow','dry_snow'] else 'gamma'
 return next(r for r in rows if r['case']==case and r['cohorts']==K and r['B']==B and r['dtcap']==dt and r['n']==n and r['temporal_mode']==temporal and r['collision_mode']==collision and r['shape']==shape)
def try_get(*a,**kw):
 try:return get(*a,**kw)
 except StopIteration:return None
test('all_matrix_results',len(rows)==len(m),expected=len(m),actual=len(rows))
for j in m:
 test('matrix_row_'+j['key'],any(x['key']==j['key'] for x in rows))
ar=np.load('all-column-profiles.npz')
for r in rows:
 key=r['key'];expected_stop=r['case']=='dry_snow' and r['shape']=='gamma'
 test(key+'_duration',r['time_s']==0 and r['reason']=='initial unresolved mass' if expected_stop else r['completed'] and r['time_s']==1800,actual=r['time_s'],reason=r['reason'],expected_stop=expected_stop)
 errs=[r[k] for k in ['water_relative','energy_relative','number_relative','rime_relative','rime_volume_relative']]
 test(key+'_ledgers',max(errs)<1e-10,actual=max(errs))
 overflow=r['overflow_kg']/r['initial_water']
 test(key+'_physical_domain',overflow>P['overflow_mass_relative_max'] if expected_stop else overflow<=P['overflow_mass_relative_max'],actual=overflow,expected_stop=expected_stop)
 test(key+'_numerical_trace',r['machine_trace_mass']<1e-28 and r['machine_trace_rime']<1e-28 and r['machine_trace_rime_volume']<1e-28,actual=r['machine_trace_mass'])
 X=ar[key+'-state'];b=ar[key+'-interval_edges'];K=r['cohorts'];n=X[:,:,:,0];mm=np.divide(X[:,:,:,1],n,out=np.zeros_like(n),where=n>0);upper=np.repeat(b,K);lower=np.repeat(np.r_[0.,b[:-1]],K)
 active=(n>0)&(X[:,:,:,1]>0)
 # permit max endpoint tolerance already declared; any material outside is invalid.
 bad=np.sum(active&((mm>upper*(1+1e-12))|(mm<lower*(1-1e-12))))
 test(key+'_cohort_bounds',bad==0 and np.min(X)>=-1e-10 and np.all(X[:,:,:,2]<=X[:,:,:,1]+1e-13),violations=int(bad),active=int(active.sum()))
 diag=r['vapor_diagnostics'];v=sum(d[7]-d[8] for d in diag)
 test(key+'_vapor_ledger',abs(v-r['ledger'][7])<1e-8,absolute_error=abs(v-r['ledger'][7]))
 if r['temporal_mode']==2:
  j=r['jointstats'];test(key+'_joint_solver',j[3]==0 and j[2]<1e-11 and j[4]<1e-11,stats=j)
 else:test(key+'_sequential_saturation',max(x[3] for x in diag)<1e-10,actual=max(x[3] for x in diag))
# R15 identical physical controls
for c in ['warm_cloud','mixed_seeded','cold_snow','warm_nose_snow','dry_snow','homogeneous_cold']:
 p=next(r for r in previous if r['case']==c and r['vapor_mode']==5 and r['collision_mode']==0 and r['dtcap']==2.5)
 a=try_get(c)
 if a:test('R15_base_replay_'+c,abs(a['ground_total']-p['ground_total'])<1e-12,actual=a['ground_total'],prior=p['ground_total'])
# local test aggregates use initial total error <=3% as R15 exploratory gate
summ=[]
for testtype in ('single','oscillation'):
 for B in (32,48,64,96,192,384):
  for K in (1,2,4,8):
   z=[r for r in (spec if B<=96 else fixed) if r['test']==testtype and r['B']==B and r['K']==K]
   if not z:continue
   N=max(r['number_abs_error'] for r in z);M=max(r['mass_abs_error'] for r in z);m2=max(r['M2_relative'] for r in z);ledger=max(r['number_ledger'] for r in z)
   summ.append(dict(test=testtype,B=B,K=K,slots=B*K,Nerror=N,Merror=M,M2error=m2,ledger=ledger,rows=len(z)))
   test(f'{testtype}_B{B}_K{K}',max(N,M)<=.03 and ledger<1e-10,number=N,mass=M,ledger=ledger)
weighted_summary=[]
for typ in ('single','oscillation'):
 for B in (32,48,64,96):
  for K in (1,2,4,8):
   z=[r for r in weighted if r['test']==typ and r['B']==B and r['K']==K]
   N=max(r['number_abs_error'] for r in z);M=max(r['mass_abs_error'] for r in z);m2=max(r['M2_relative'] for r in z);ledger=max(r['number_ledger'] for r in z)
   q=dict(test=typ,B=B,K=K,Nerror=N,Merror=M,M2error=m2,ledger=ledger)
   weighted_summary.append(q);test(f'weighted_{typ}_B{B}_K{K}',max(N,M)<=.03 and ledger<1e-10,**q)
json.dump(weighted_summary,open('weighted-summary.json','w'),indent=2)
for j,r in enumerate(controls):test(f'cohort_control_{j}_{r["name"]}',r['passed'])
# Local temporal solver vs simultaneous reference ODE. Gate worst 3% initial phase mass.
parcel_summary=[]
for mode in (0,1,2):
 for dt in (10.,5.,2.5,1.25):
  z=[r for r in parcels if r['mode']==mode and r['dt']==dt];err=max(r['max_error'] for r in z);water=max(r['water_error'] for r in z)
  q=dict(mode=mode,dt=dt,error=err,water=water,count=len(z),completed=sum(r['completed'] for r in z))
  parcel_summary.append(q);test(f'parcel_mode{mode}_dt{dt}',err<=.03 and water<1e-12 and all(r['completed'] for r in z),**q)
# Times and capacity comparisons with matched conditions (not ground fitting).
conv=[]
for c in ['mixed_seeded','dry_snow']:
 for K in (1,2,4):
  for temporal in (0,1,2):
   z=sorted([r for r in rows if r['case']==c and r['cohorts']==K and r['temporal_mode']==temporal and r['B']==48 and r['collision_mode']==0],key=lambda x:-x['dtcap'])
   for i in range(1,len(z)):
    a=z[i-1];b=z[i];err=abs(a['ground_total']-b['ground_total']);tol=max(.03,.1*abs(b['ground_total']))
    q=dict(case=c,K=K,temporal=temporal,coarse=a['dtcap'],fine=b['dtcap'],coarse_ground=a['ground_total'],fine_ground=b['ground_total'],error=err,relative_to_fine=err/max(abs(b['ground_total']),1e-30),tolerance=tol,coarse_disappearance=sum(x[2] for x in a['vapor_diagnostics']),fine_disappearance=sum(x[2] for x in b['vapor_diagnostics']))
    conv.append(q);test('time_'+a['key']+'_'+b['key'],a['completed'] and b['completed'] and err<=tol,**q)
# Isolate collisions from numerical condensation and fallout.
for c in ('mixed_seeded','dry_snow'):
 z=sorted([r for r in rows if r['case']==c and r['cohorts']==2 and r['temporal_mode']==2 and r['collision_mode']==3 and r['B']==48 and (c!='dry_snow' or r['shape']!='gamma')],key=lambda x:-x['dtcap'])
 for i in range(1,len(z)):
  a=z[i-1];b=z[i];err=abs(a['ground_total']-b['ground_total']);tol=max(.03,.1*abs(b['ground_total']))
  q=dict(case=c,K=2,temporal=2,collision=3,coarse=a['dtcap'],fine=b['dtcap'],coarse_ground=a['ground_total'],fine_ground=b['ground_total'],error=err,relative_to_fine=err/max(abs(b['ground_total']),1e-30),tolerance=tol,coarse_disappearance=sum(x[2] for x in a['vapor_diagnostics']),fine_disappearance=sum(x[2] for x in b['vapor_diagnostics']))
  conv.append(q);test('collision_free_time_'+a['key']+'_'+b['key'],a['completed'] and b['completed'] and err<=tol,**q)
comp=[]
for c in wref:
 a=try_get(c)
 if not a:continue
 q=dict(case=c,WRF=wref[c],K1=a['ground_total'])
 for K in (2,4):
  for tm in (0,2):
   r=try_get(c,K=K,temporal=tm)
   if r:
    q[f'K{K}_mode{tm}']=r['ground_total']
    test(f'ground_{c}_K{K}_T{tm}',abs(r['ground_total']-wref[c])<=P['ground_reference_abs_kg_m2'] and r['completed'],actual=r['ground_total'],reference=wref[c])
 comp.append(q)
perf=json.load(open('performance-control.json'))
if len(perf)==2:
 a,b=perf
 test('trace_sparse_matched_180s',a['completed'] and b['completed'] and abs(a['ground_total']-b['ground_total'])<1e-6 and abs(a['ledger'][7]-b['ledger'][7])<1e-6,ground_diff=abs(a['ground_total']-b['ground_total']),vapor_diff=abs(a['ledger'][7]-b['ledger'][7]),timing_ratio=b['wall_seconds']/a['wall_seconds'],scope='one short contended CPU benchmark, not production performance')
witness=json.load(open('collision-limit-witness.json'))
for i,r in enumerate(witness):
 test(f'collision_limiter_witness_{i}',r['passed'],actual=r['actual_compiled'],ordered_arithmetic=r['ordered_formula'],scope='compiled existing kernel witness reproduced; not a fix validation')
test('collision_count_thermal_ordering',False,scope='existing kernel multiplies thermal demand factor into already count-limited events; direct witness retained')
# Preserve unresolved R15 gates.
for reason in ['habit_resolved_capacitance_and_ventilation','surface_kinetics_activation_and_Kohler','collection_kernel_warm_rain','unbounded_initial_tail_in_domain','full_coupled_global_climate']:
 test(reason,False,scope='not resolved by R16')
json.dump(summ,open('spectral-summary.json','w'),indent=2)
json.dump(parcel_summary,open('parcel-summary.json','w'),indent=2)
json.dump(conv,open('time-convergence.json','w'),indent=2)
json.dump(comp,open('ground-comparison.json','w'),indent=2)
res=dict(passed=sum(r['passed'] for r in checks),failed=sum(not r['passed'] for r in checks),checks=checks,adopted=False)
json.dump(res,open('audit-results.json','w'),indent=2)
print('PASS',res['passed'],'FAIL',res['failed'],'checks',len(checks));print('FAILED',[r['name'] for r in checks if not r['passed']])
