"""Audit independently saved case outputs; no pass by absence."""
import pathlib,json,numpy as np
root=pathlib.Path('.')
jobs=json.load(open('matrix.json'));rows={x['key']:x for x in [json.load(open(f)) for f in sorted(root.glob('parts/*.json'))]}
refs={r['case']:r['WRF'] for r in json.load(open('R10-matched-ground.json')) if r['n']==80 and r['dtcap']==2.5}
g=json.load(open('GATES-FROZEN.json'));checks=[];comparison=[]
def check(name,ok,value=None,limit=None):
 checks.append(dict(name=name,pass_=bool(ok),value=value,limit=limit))
def pair(a,b,kind):
 if a not in rows or b not in rows:return
 x,y=rows[a],rows[b];d=abs(x['ground_total']-y['ground_total']);limit=max(g['ground_grid_abs_floor_kg_m2'],g['ground_grid_relative_max']*abs(y['ground_total']))
 ok=x['completed'] and y['completed'] and d<=limit
 check(kind+'_'+a+'_'+b,ok,d,limit);comparison.append(dict(kind=kind,a=a,b=b,ground_a=x['ground_total'],ground_b=y['ground_total'],difference=d,limit=limit,passed=ok))
for j in jobs:
 key=j['key']
 if key not in rows:check(key+'_available',False,None,'completed file');continue
 r=rows[key];s=np.array(r['adaptive_stats']);e=np.array(r['adaptive_err']);n=r['n']
 check(key+'_completed',r['completed'] and abs(r['time_s']-1800)<1e-9,r['time_s'],1800)
 for k in ('water','energy','number','rime','rime_volume'):
  check(key+'_'+k,r[k+'_relative']<=1e-10,r[k+'_relative'],1e-10)
 check(key+'_overflow',r['overflow_kg']<=g['overflow_mass_relative_max']*r['initial_water'],r['overflow_kg'],g['overflow_mass_relative_max']*r['initial_water'])
 if j['adaptive_tol']>0 and j['collision_mode']!=3:
  check(key+'_count_balance',np.all(s[:,0]==s[:,1]+s[:,2]),float(np.max(np.abs(s[:,0]-s[:,1]-s[:,2]))),0.)
  check(key+'_error',s[:,5].max()<=j['adaptive_tol'] and e.max()<=j['adaptive_tol'],float(max(s[:,5].max(),e.max())),j['adaptive_tol'])
  check(key+'_time_coverage',r['completed'] and np.max(np.abs(s[:,8]-r['time_s']))<=1e-7,float(np.max(np.abs(s[:,8]-r['time_s']))),1e-7)
  check(key+'_no_min_step_failure',s[:,9].sum()==0,float(s[:,9].sum()),0.)
  check(key+'_finite',np.isfinite(s).all() and np.isfinite(e).all())
  if r['case']=='mixed_seeded':check(key+'_actual_rejections',s[:,2].sum()>0,float(s[:,2].sum()),'>0 (challenging mixed controller exercised)')
 if r['case'] in refs and j['collision_mode']!=3:
  d=abs(r['ground_total']-refs[r['case']])
  check(key+'_WSM6_model_comparison',r['completed'] and d<=.05,d,.05)
for i in (0,3):
 pair(f'case-{i:03}',f'case-{i+1:03}','adaptive_tol')
 pair(f'case-{i+1:03}',f'case-{i+2:03}','adaptive_tol')
for i in range(3):pair(f'case-{i:03}',f'case-{i+3:03}','outer_dt')
pair('case-006','case-007','fixed_inner')
pair('case-002','case-007','adaptive_vs_fine_fixed')
pair('case-010','case-016','dry_tol')
pair('case-013','case-017','warm_tol')
if 'case-008' in rows and 'case-009' in rows:
 a,b=rows['case-008'],rows['case-009']
 keys=['hist','profile','state','overflow','interval_edges','collision-ledgers']
 with np.load('parts/case-008.npz') as x,np.load('parts/case-009.npz') as y:
  for k in keys:check('disabled_exact_'+k,np.array_equal(x['case-008-'+k],y['case-009-'+k]))
if 'case-006' in rows:
 old=next(r for r in json.load(open('R17-column-results.json')) if r['key']=='case-025')
 new=rows['case-006']
 check('R17_fixed_replay_ground',abs(old['ground_total']-new['ground_total'])<=1e-12,abs(old['ground_total']-new['ground_total']),1e-12)
if pathlib.Path('rollback-test.json').exists():
 for name,ok in json.load(open('rollback-test.json'))['checks'].items():check('forced_rejection_'+name,ok)
else:check('forced_rejection_evidence',False)
# Physical validation and global integration remain separate, expressly unresolved.
for name in ('reference_collection_efficiency','observed_ice_habit_kinetics','unbounded_spectrum','complete_global_coupling'):
 check(name,False,None,'independent physical qualification')
out=dict(completed=sum(r['completed'] for r in rows.values()),available=len(rows),planned=len(jobs),passed=sum(c['pass_'] for c in checks),failed=sum(not c['pass_'] for c in checks),checks=checks,comparisons=comparison)
pathlib.Path('audit-results.json').write_text(json.dumps(out,indent=2)+'\n')
print(out['available'],out['completed'],out['passed'],out['failed'],flush=True)
for c in comparison:print(c,flush=True)
