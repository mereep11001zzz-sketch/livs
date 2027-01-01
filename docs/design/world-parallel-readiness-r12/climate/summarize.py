import json,math
from pathlib import Path
P=Path(__file__).parent;T=json.load(open(P/'DYNAMIC-GATES.json'))['thresholds'];rows=[json.load(open(p)) for p in sorted(P.glob('NUM-*.json'))];pressure=[json.load(open(p)) for p in sorted(P.glob('PRESSURE-[2345]-*.json'))];checks=[];diag=[];geom=[]
def ck(case,k,v,t,ok):checks.append(dict(case=case,metric=k,observed=v,threshold=t,passed=bool(ok)))
metrics=[('height_relative','finest_height_relative'),('velocity_relative','finest_velocity_relative'),('pv_relative','finest_pv_relative'),('mass_relative','mass_relative'),('energy_dynamic_relative','energy_relative'),('potential_enstrophy_relative','potential_enstrophy_relative'),('vorticity_integral_relative','vorticity_integral_relative')]
for r in rows:
 case=f"{r['case']}/{r['candidate']}/{r['radius_m']}/{r['level']}/{r['nmult']}/{r['control']}"
 if not r['completed']:ck(case,'completed',False,True,False);continue
 if r['control']:continue
 for k,t in metrics:
  if r['level']<4 and t.startswith('finest'):continue
  v=r[k];ck(case,k,v,T[t],v<=T[t])
 ck(case,'positive_and_tangent',[r['minimum_depth_m'],r['tangent_velocity_max']],[0,1e-10],r['minimum_depth_m']>0 and r['tangent_velocity_max']<1e-10)
for name in ('wave_B','wave_C'):
 for c in ('R12','R12Q'):
  a=[next((r for r in rows if r['candidate']==c and r['case']==name and r['radius_m']==1250000 and r['level']==l and r['nmult']==1 and r['control'] is None),None) for l in (2,3,4)]
  if any(r is None or not r['completed'] for r in a):continue
  for k,t in metrics[:3]:
   v=[r[k] for r in a];orders=[math.log2(x/y) for x,y in zip(v,v[1:])];ck(name+'/'+c+'/convergence',k,dict(values=v,orders=orders),dict(finest=T[t],min_order=T['minimum_space_order']),v[-1]<T[t] and min(orders)>T['minimum_space_order'])
  for estimator in ['legacy','gauss','least_squares']:
   v=[r['pv_estimators'][estimator] for r in a];orders=[math.log2(x/y) for x,y in zip(v,v[1:])];diag.append(dict(case=name,dynamics=c,estimator=estimator,values=v,orders=orders,unchanged_reference_threshold_ok=v[-1]<T['finest_pv_relative'] and min(orders)>T['minimum_space_order'],scope='same-state independent comparator, not adopted PV evaluator'))
a=[r for r in rows if r['candidate']=='R12' and r['case']=='wave_B' and r['radius_m']==1250000 and r['level']==3];base=next(r for r in a if r['control'] is None and r['nmult']==1)
for r in a:
 if r['control']:
  v=r['velocity_relative']/base['velocity_relative'];ck('control/'+r['control'],'velocity_error_multiplier',v,T['control_error_multiplier'],v>T['control_error_multiplier'])
 if r['nmult']==2:
  v=abs(r['velocity_relative']-base['velocity_relative']);ck('half_dt','velocity_delta',v,.005,v<.005)
high=[r for r in rows if r['candidate']=='R12' and r['case']=='wave_B' and r['level']==5 and r.get('completed')]
if high:
 fine=next(r for r in rows if r['candidate']=='R12' and r['case']=='wave_B' and r['radius_m']==1250000 and r['level']==4 and r['control'] is None)
 for k,t in metrics[:3]:
  v=[fine[k],high[0][k]];order=math.log2(v[0]/v[1]);ck('wave_B/R12/extra_level5_diagnostic',k,dict(values=v,order=order),dict(finest=T[t],min_order=T['minimum_space_order']),v[-1]<T[t] and order>T['minimum_space_order'])
for r in pressure:
 g=r['geometry']
 if 'solver_info' in g:geom.append(dict(candidate=r['candidate'],level=r['level'],residual=g['dual_relative_residual'],threshold=1e-8,passed=g['solver_info']==0 and g['dual_relative_residual']<=1e-8))
 for t in r['checks']:
  if t['field']=='adjoint_work':geom.append(dict(candidate=r['candidate'],level=r['level'],depth=t['depth'],normal=t['normalized_residual'],negative=t['sign_negative_residual'],scope='sign control separation, no newly fitted threshold',passed=t['sign_negative_residual']>t['normalized_residual']))
out=dict(scope='R12 independent pressure consistency and solve, nonlinear SW limited diagnostics',global_qualified=False,f06_qualified_rows_produced=0,actual_supply_rows=0,production_authorization=False,new_skill_recognized=0,prior_history_preserved=True,livs_attempted=len(rows),livs_completed=sum(r['completed'] for r in rows),reference_cases_new=0,reference_cases_prior_locked=15,checks=checks,passed=sum(r['passed'] for r in checks),failed=sum(not r['passed'] for r in checks),pressure_geometry_checks=geom,pressure_diagnostics=pressure,same_state_pv_diagnostics=diag,remaining=['high-resolution height convergence, coupled pressure/divergence/cell-average consistency, geometry precomputation budget','full independent 3D moist atmosphere, ocean/ice/annual climate, F06'])
(P/'TRACK-SUMMARY.json').write_text(json.dumps(out,indent=2)+'\n')
