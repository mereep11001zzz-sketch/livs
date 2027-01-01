import json,numpy as np,math
P=json.load(open('GATES-FROZEN.json'));mat=json.load(open('matrix-complete.json'));rows=json.load(open('all-column-results.json'));prior=json.load(open('R16-column-results.json'))
local=json.load(open('local-controls.json'));box=json.load(open('constant-box-results.json'));adapt=json.load(open('adaptive-box-results.json'));wide=json.load(open('adaptive-box-wide-results.json'))
wref={r['case']:r['WRF'] for r in json.load(open('R10-matched-ground.json')) if r['n']==80 and r['dtcap']==2.5}
checks=[]
def test(name,ok,**kw):checks.append(dict(name=name,passed=bool(ok),**kw))
def get(c='mixed_seeded',s=2,dt=2.5,K=1,cdt=0.):
 return next(r for r in rows if r['case']==c and r['collision_scheme']==s and r['dtcap']==dt and r['cohorts']==K and r['collision_dt']==cdt)
def tryget(*a,**k):
 try:return get(*a,**k)
 except StopIteration:return None
test('matrix_complete',len(rows)==len(mat),expected=len(mat),actual=len(rows))
ar=np.load('all-column-profiles.npz')
for r in rows:
 key=r['key'];test(key+'_duration',r['completed'] and r['time_s']==1800,actual=r['time_s'],reason=r['reason'])
 err=max(r[k] for k in ('water_relative','energy_relative','number_relative','rime_relative','rime_volume_relative'))
 test(key+'_ledger',err<1e-10,actual=err);test(key+'_domain',r['overflow_kg']/r['initial_water']<=P['overflow_mass_relative_max'],actual=r['overflow_kg']/r['initial_water'])
 test(key+'_trace',max(r['machine_trace_mass'],r['machine_trace_rime'],r['machine_trace_rime_volume'])<1e-28,actual=r['machine_trace_mass'])
 if r['collision_scheme']!=0:
  d=np.array(r['collision_diagnostics']);viol=r['collision_viol'];tol=max(1.,d[:,0].sum())*1e-10
  # raw -> available -> accepted events, phase-specific and heat mass.
  check=np.all(d[:,0]+tol>=d[:,1]) and np.all(d[:,1]+tol>=d[:,2]) and abs(d[:,2].sum()-r['ledger'][3])<=tol and abs((d[:,0]-d[:,2]).sum()-r['ledger'][12])<=tol
  test(key+'_split_event_ledger',check,actual=d.tolist(),tolerance=tol)
  test(key+'_heat_ledger',d[1,3]+1e-9>=d[1,4] and d[1,4]+1e-9>=d[1,5] and abs(d[1,5]-r['ledger'][4])<1e-9 and viol[1]<=1e-12,actual=d[1].tolist(),max_violation=viol[1])
  test(key+'_parent_availability',viol[0]<=1e-12,actual=viol[0])
  # Check height/time cumulative raw, avail, final for monotonic totals
  ch=ar[key+'-collision-ledgers']
  test(key+'_height_time_monotonic',np.min(np.diff(ch[:,:,:,:6],axis=0))>=-1e-12,shape=list(ch.shape))
 j=r['jointstats'];test(key+'_joint_solver',j[3]==0 and j[2]<1e-11 and j[4]<1e-11,stats=j)
# R16 source replay, only compensating ledger and diagnostics should not change solution
a=tryget(s=0);p=next(r for r in prior if r['key']=='case-051')
if a:test('R16_exact_replay',abs(a['ground_total']-p['ground_total'])<1e-12,actual=a['ground_total'],reference=p['ground_total'])
a=tryget(s=1);b=tryget(s=0)
if a and b:test('legacy_diagnostic_same_ground',abs(a['ground_total']-b['ground_total'])<1e-12,actual=a['ground_total'],reference=b['ground_total'])
a=tryget(s=2,dt=.625,K=2);p=next(r for r in prior if r['key']=='case-056')
if a:
 test('R16_fine_K2_matched_ground',abs(a['ground_total']-p['ground_total'])<1e-9,actual=a['ground_total'],reference=p['ground_total'])
 test('R16_fine_K2_compensated_ledger',max(a[k] for k in ('water_relative','energy_relative','number_relative','rime_relative','rime_volume_relative'))<1e-10,actual=a['number_relative'],R16=p['number_relative'])
for i,x in enumerate(local):test('local_'+str(i)+'_'+x['test'],x['passed'])
for i,x in enumerate(box):
 test('constant_mass_'+str(i),x['pass_mass']);test('constant_NM2_'+str(i),x['pass_N_M2'],scheme=x['scheme'],dt=x['dt'],end=x['end'],N=x['N_error'],M2=x['M2_error'])
for x in adapt+wide:
 test(f'adaptive_{x["scheme"]}_{x["tolerance"]}_'+('wide' if x in wide else 'normal'),x['completed'] and x['mass_error']<1e-10 and max(x['N_error'],x['M2_error'])<=.03 and x['max_accepted_indicator']<=x['tolerance'],actual=x)
# Numerical convergence: compare outer time changes at fixed inner collision limit.
time=[]
for s in (2,3,4):
 for K in (1,2):
  for inner in (0.,.625,.3125):
   z=[r for r in rows if r['case']=='mixed_seeded' and r['cohorts']==K and r['collision_scheme']==s and r['collision_dt']==inner]
   if inner>0 and K==1:
    z.extend(r for r in rows if r['case']=='mixed_seeded' and r['cohorts']==K and r['collision_scheme']==s and r['collision_dt']==0. and r['dtcap']<=inner)
   z=sorted(z,key=lambda x:-x['dtcap'])
   for i in range(1,len(z)):
    a,b=z[i-1:i+1];err=abs(a['ground_total']-b['ground_total']);tol=max(P['ground_grid_abs_floor_kg_m2'],P['ground_grid_relative_max']*abs(b['ground_total']))
    q=dict(scheme=s,K=K,inner=inner,coarse_dt=a['dtcap'],fine_dt=b['dtcap'],ground_a=a['ground_total'],ground_b=b['ground_total'],error=err,tolerance=tol,keys=[a['key'],b['key']])
    time.append(q);test('outer_'+a['key']+'_'+b['key'],err<=tol,**q)
inner=[]
for s in (3,4):
 for dt in (2.5,1.25):
  z=sorted([r for r in rows if r['case']=='mixed_seeded' and r['cohorts']==1 and r['collision_scheme']==s and r['dtcap']==dt],key=lambda x:-(x['collision_dt'] if x['collision_dt'] else dt))
  for i in range(1,len(z)):
   a,b=z[i-1:i+1];err=abs(a['ground_total']-b['ground_total']);tol=max(.03,.1*abs(b['ground_total']))
   q=dict(scheme=s,outer=dt,inner_a=a['collision_dt'] or dt,inner_b=b['collision_dt'] or dt,ground_a=a['ground_total'],ground_b=b['ground_total'],error=err,tolerance=tol,keys=[a['key'],b['key']])
   inner.append(q);test('inner_'+a['key']+'_'+b['key'],err<=tol,**q)
comp=[]
for r in rows:
 if r['dtcap']==2.5 and r['cohorts']==1 and r['collision_dt']==0 and r['collision_scheme']>=2:
  ref=wref[r['case']];err=abs(r['ground_total']-ref)
  comp.append(dict(case=r['case'],scheme=r['collision_scheme'],ground=r['ground_total'],reference=ref,error=err))
  test('ground_'+r['key'],err<=P['ground_reference_abs_kg_m2'],actual=r['ground_total'],reference=ref)
# Unresolved physical qualifications not silently passed.
for reason in ('independent_collection_kernel','actual_ice_habit_and_surface_kinetics','unbounded_initial_spectrum','full_column_adaptive_error_controller','full_coupled_global_climate'):
 test(reason,False,scope='R17 numerical candidate only')
json.dump(time,open('outer-convergence.json','w'),indent=2);json.dump(inner,open('inner-convergence.json','w'),indent=2);json.dump(comp,open('ground-reference.json','w'),indent=2)
# phase split summaries, no inference from heat capacity time integral alone
lim=[]
for r in rows:
 if r['collision_scheme']==0:continue
 d=np.array(r['collision_diagnostics']);ch=ar[r['key']+'-collision-ledgers'];f=max(0.,d[:,0].sum()-d[:,1].sum())
 lim.append(dict(key=r['key'],case=r['case'],scheme=r['collision_scheme'],dt=r['dtcap'],K=r['cohorts'],inner=r['collision_dt'],ground=r['ground_total'],raw_events=d[:,0].sum(),availability_events=d[:,1].sum(),final_events=d[:,2].sum(),availability_rejected_fraction=f/max(d[:,0].sum(),1e-30),thermal_rejected_events=d[:,1].sum()-d[:,2].sum(),cross_raw_mass=d[1,3],cross_availability_mass=d[1,4],cross_final_mass=d[1,5],cross_heat_mass_rejected=d[1,4]-d[1,5],phase_sums=d.tolist(),max_cell_cumulative_heat_mass_rejected=float(np.max(ch[-1,:,1,4]-ch[-1,:,1,5])),number_relative=r['number_relative'],rime_relative=r['rime_relative']))
json.dump(lim,open('limiter-summary.json','w'),indent=2)
out=dict(passed=sum(r['passed'] for r in checks),failed=sum(not r['passed'] for r in checks),checks=checks,adopted=False)
json.dump(out,open('audit-results.json','w'),indent=2)
print('PASS',out['passed'],'FAIL',out['failed'],'checks',len(checks));print('FAILED',[x['name'] for x in checks if not x['passed']])
