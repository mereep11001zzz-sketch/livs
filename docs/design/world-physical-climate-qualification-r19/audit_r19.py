import json,pathlib,numpy as np
p=pathlib.Path('.');checks=[];comparisons=[];diagnostics=[]
def check(name,ok,value=None,limit=None):checks.append(dict(name=name,pass_=bool(ok),value=value,limit=limit))
box=json.load(open('box-results.json'));pivot=json.load(open('pivot-results.json'));moment2=json.load(open('moment2-results.json'));proj=json.load(open('projection-comparison.json'))
for r in box+pivot+moment2:
 k=r['key']
 for key,lim in [('mass_ledger_error',1e-10),('number_ledger_error',1e-10),('negativity',0.),('overflow_mass',1e-9),('N_error',.03),('M2_error',.03)]:
  check(k+'_'+key,r[key]<=lim,r[key],lim)
for r in moment2:
 check(r['key']+'_physical_rep',r['invalid_rep']==0,r['invalid_rep'],0)
 for j,e in enumerate(r['reconstruction_max']):check(r['key']+f'_reconstruct_{j}',e<=1e-10,e,1e-10)
# Distinguish controlled numerical diagnostics from gate results.
def get(rows,g,m,h):return next(x for x in rows if x['grid']==g and x['method']==m and x['dt']==h)
for h in (1.,.5,.25,.125,.0625):
 delayed=get(box,256,2,h);fresh=get(box,256,3,h)
 diagnostics.append(dict(kind='same_two_stages_delayed_vs_fresh',dt=h,delayed_M2=delayed['M2_error'],fresh_M2=fresh['M2_error'],delayed_PSD=delayed['PSD_mass_L1'],fresh_PSD=fresh['PSD_mass_L1']))
for method in (0,1,2,3,4):
 a=get(box,256,method,.125);b=get(box,256,method,.0625)
 diagnostics.append(dict(kind='exact_lattice_time_order',method=method,order_N=float(np.log2(a['N_error']/b['N_error'])),order_PSD=float(np.log2(a['PSD_mass_L1']/b['PSD_mass_L1']))))
for g in (16,32,64,128):
 a=get(box,g,4,.0625);b=get(pivot,g,4,.0625);q=next(x for x in proj if x['key']==a['key']);r=next(x for x in proj if x['key']==b['key'])
 t=next(x for x in moment2 if x['grid']==g and x['dt']==.0625)
 diagnostics.append(dict(kind='aggregation_matched_resolution',grid=g,moving_M2=a['M2_error'],pivot_M2=b['M2_error'],two_point_M2=t['M2_error'],moving_mass_CDF=q['mass_CDF_W1_over_mass_weighted_mean'],pivot_mass_CDF=r['mass_CDF_W1_over_mass_weighted_mean'],two_point_mass_CDF=t['mass_CDF_W1_over_mass_weighted_mean']))
if p.joinpath('rk-controls.json').exists():
 for k,v in json.load(open('rk-controls.json'))['checks'].items():check('rk_control_'+k,v)
else:check('rk_controls_available',False)
jobs=json.load(open('matrix.json'))+[json.load(open('cohort-matrix.json'))]
rows={r['key']:r for r in [json.load(open(f)) for f in list(p.glob('parts/*.json'))+list(p.glob('cohort-parts/*.json'))]}
refs={r['case']:r['WRF'] for r in json.load(open('R10-matched-ground.json')) if r['n']==80 and r['dtcap']==2.5}
for j in jobs:
 k=j['key']
 if k not in rows:check(k+'_available',False,None,'result file');continue
 r=rows[k];s=np.array(r['adaptive_stats']);e=np.array(r['adaptive_err'])
 check(k+'_completed',r['completed'] and abs(r['time_s']-1800)<1e-9,r['time_s'],1800)
 for x in ('water','energy','number','rime','rime_volume'):check(k+'_'+x,r[x+'_relative']<=1e-10,r[x+'_relative'],1e-10)
 check(k+'_overflow',r['overflow_kg']<=1e-9*r['initial_water'],r['overflow_kg'],1e-9*r['initial_water'])
 if r['adaptive_tol']>0:
  check(k+'_controller_counts',np.all(s[:,0]==s[:,1]+s[:,2]),float(np.max(np.abs(s[:,0]-s[:,1]-s[:,2]))),0)
  check(k+'_controller_tol',max(s[:,5].max(),e.max())<=r['adaptive_tol'],float(max(s[:,5].max(),e.max())),r['adaptive_tol'])
  check(k+'_time',r['completed'] and np.max(np.abs(s[:,8]-1800))<=1e-7,float(np.max(np.abs(s[:,8]-1800))),1e-7)
  check(k+'_min_step',s[:,9].sum()==0,float(s[:,9].sum()),0)
  check(k+'_finite_controller',np.isfinite(s).all() and np.isfinite(e).all())
  if r['case']=='mixed_seeded':check(k+'_actual_rejections',s[:,2].sum()>0,float(s[:,2].sum()),'>0')
 if r['case'] in refs:
  diff=abs(r['ground_total']-refs[r['case']]);check(k+'_WSM6_model_comparison',r['completed'] and diff<=.05,diff,.05)
def pair(a,b,kind,gate=True):
 if a not in rows or b not in rows:return
 x,y=rows[a],rows[b];d=abs(x['ground_total']-y['ground_total']);lim=max(.03,.1*abs(y['ground_total']));ok=x['completed'] and y['completed'] and d<=lim
 if gate:check(kind+'_'+a+'_'+b,ok,d,lim)
 comparisons.append(dict(kind=kind,a=a,b=b,ground_a=x['ground_total'],ground_b=y['ground_total'],difference=d,limit=lim,within_threshold=bool(ok),gate=gate))
pair('case-000','case-001','scheme_same_step',False)
pair('case-001','case-002','RK_fixed')
pair('case-002','case-003','RK_fixed')
pair('case-004','case-005','RK_adaptive_tol')
pair('case-005','case-006','RK_outer_dt')
pair('case-005','case-003','RK_adaptive_vs_fine_fixed')
pair('case-000','case-010','cohort_sensitivity')
# Record unqualified processes independently of numerical checks.
for k in ('actual_collection_kernel','physical_ice_habit_and_kinetics','unbounded_initial_spectrum','full_coupled_global_climate'):check(k,False,None,'not independently qualified')
local=[c for c in checks if c['name'].startswith(('g','p','m2g')) and not c['name'].startswith('physical')]
out=dict(box_cases=len(box),pivot_cases=len(pivot),moment2_cases=len(moment2),columns_available=len(rows),columns_completed=sum(r['completed'] for r in rows.values()),columns_planned=len(jobs),passed=sum(c['pass_'] for c in checks),failed=sum(not c['pass_'] for c in checks),local_checks=len(local),local_pass=sum(c['pass_'] for c in local),local_fail=sum(not c['pass_'] for c in local),comparisons=comparisons,diagnostics=diagnostics,checks=checks)
p.joinpath('audit-results.json').write_text(json.dumps(out,indent=2)+'\n')
print({k:v for k,v in out.items() if not isinstance(v,list)})
for x in comparisons:print(x)
