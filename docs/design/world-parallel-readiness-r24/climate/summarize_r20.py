import json,math
from pathlib import Path
P=Path(__file__).parent;T=json.load(open(P/'DYNAMIC-GATES.json'))['thresholds'];rows=[json.load(open(p)) for p in sorted(P.glob('NUM-*.json'))];tend=[json.load(open(p)) for p in sorted(P.glob('TENDENCY-*.json'))];checks=[];geom=[];pvdiag=[]
def ck(case,k,v,t,ok):checks.append(dict(case=case,metric=k,observed=v,threshold=t,passed=bool(ok),representation='cell_mean_distinct_diagnostic'))
metrics=[('height_relative','finest_height_relative'),('velocity_relative','finest_velocity_relative'),('pv_relative','finest_pv_relative'),('mass_relative','mass_relative'),('energy_dynamic_relative','energy_relative'),('potential_enstrophy_relative','potential_enstrophy_relative'),('vorticity_integral_relative','vorticity_integral_relative')]
for r in rows:
 case=f"{r['case']}/{r['candidate']}/{r['radius_m']}/{r['level']}/{r['nmult']}/{r['control']}"
 if not r['completed']:ck(case,'completed',False,True,False);continue
 if r['control']:continue
 for k,t in metrics:
  if r['level']<4 and t.startswith('finest'):continue
  ck(case,k,r[k],T[t],r[k]<=T[t])
 ck(case,'positive_and_tangent',[r['minimum_depth_m'],r['tangent_velocity_max']],[0,1e-10],r['minimum_depth_m']>0 and r['tangent_velocity_max']<1e-10)
 g=r['pressure_geometry'];geom.append(dict(case=case,metric='full_dual_residual',observed=g['dual_relative_residual'],threshold=1e-8,passed=g['solver_info']==0 and g['dual_relative_residual']<=1e-8))
 pvdiag.append(dict(case=case,estimators=r['pv_estimators'],decomposition=r['error_decomposition'],scope='same-state diagnostic, not gate replacement'))
for name in ('wave_B','wave_C'):
 for c in ('R19Q','R20Q','R20B','R20M','R20T'):
  a=[r for r in rows if r.get('completed') and r['case']==name and r['candidate']==c and r['radius_m']==1250000 and not r['control'] and r['nmult']==1];a.sort(key=lambda r:r['level'])
  if len(a)>=3 and [r['level'] for r in a[:3]]==[2,3,4]:
   for k,t in metrics[:3]:
    v=[r[k] for r in a[:3]];orders=[math.log2(x/y) for x,y in zip(v,v[1:])];ck(name+'/'+c+'/convergence',k,dict(levels=[r['level'] for r in a[:3]],values=v,orders=orders),dict(finest=T[t],min_order=T['minimum_space_order']),v[-1]<T[t] and min(orders)>T['minimum_space_order'])
  if len(a)>=4:
   for k,t in metrics[:3]:
    v=[r[k] for r in a[-2:]];order=math.log2(v[0]/v[1]);ck(name+'/'+c+'/extra_level5',k,dict(values=v,order=order),dict(finest=T[t],min_order=T['minimum_space_order']),v[-1]<T[t] and order>T['minimum_space_order'])
for r in rows:
 if r.get('completed') and (r['control'] or r['nmult']==2):
  base=next(x for x in rows if x['candidate']==r['candidate'] and x['case']==r['case'] and x['level']==r['level'] and x['radius_m']==r['radius_m'] and not x['control'] and x['nmult']==1)
  if r['control']:
   v=r['velocity_relative']/base['velocity_relative'];ck('control/'+r['control'],'velocity_error_multiplier',v,T['control_error_multiplier'],v>T['control_error_multiplier'])
  else:
   v=abs(r['velocity_relative']-base['velocity_relative']);ck('half_dt','velocity_delta',v,.005,v<.005)
for r in tend:
 w=r['work'];case=f"{r['candidate']}/{r['level']}"
 # Same R14/R15 sign separation and conservation diagnostics.
 geom.append(dict(case=case,metric='energy_work_sign_control',observed=w['energy_residual'],negative=w['sign_negative_residual'],passed=w['sign_negative_residual']>w['energy_residual']))
 geom.append(dict(case=case,metric='mass_derivative',observed=w['mass_residual'],threshold=T['mass_relative'],passed=w['mass_residual']<=T['mass_relative']))
 # Separate numerical identity check; 1e-8 inherited algebra solve target, not changed physical gate.
 for k in ['energy_residual','weighted_symmetry','idempotence']:
  v=w[k];geom.append(dict(case=case,metric=k,observed=v,threshold=1e-8,passed=v<=1e-8))
 for d in r['checks']:
  v=d['pressure_discrete_curl_relative_to_total'];geom.append(dict(case=case+'/'+d['case'],metric='pressure_curl_null_identity',observed=v,threshold=1e-8,passed=v<=1e-8,scope='algebraic identity diagnostic (not physical gate)'))
for r in rows:
 if r.get('completed') and not r['control']:
  p=r['pv_transport'];case=f"{r['case']}/{r['candidate']}/{r['level']}/{r['nmult']}"
  for k in ['corrected_enstrophy_tendency_max','relative_work_max','local_step_increase_max']:
   v=p[k];geom.append(dict(case=case,metric=k,observed=v,threshold=1e-8,passed=v<=1e-8))
cache=[json.load(open(p)) for p in sorted(P.glob('PRESSURE-CACHE-CHECK-*.json'))]
for r in cache:
 for k in ['identical_geometry','identical_rhs','tampered_rebuild_equal','geometry_change_invalidates']:
  geom.append(dict(case=f"{r['level']}/cache",metric=k,observed=r[k],threshold=True,passed=r[k]))
ests=[json.load(open(p)) for p in sorted(P.glob('ESTIMATOR-*.json'))]+[json.load(open(p)) for p in sorted(P.glob('TOROIDAL-ESTIMATOR-*.json'))]
for r in ests:
 for d in r['checks']:
  v=d['pressure_curl_dimensionless'];geom.append(dict(case=f"{r['level']}/{d['model']}/{d['case']}",metric='independent_pressure_curl_null',observed=v,threshold=1e-8,passed=v<=1e-8))
  if 'projected_mode_reproduction_residual' in d['vector_geometry']:
   v=d['vector_geometry']['projected_mode_reproduction_residual'];geom.append(dict(case=f"{r['level']}/{d['model']}/{d['case']}",metric='projected_analytic_mode_reproduction',observed=v,threshold=1e-8,passed=v<=1e-8))
out=dict(scope='R20 cubic and projected analytic toroidal circulation with pressure geometry cache; no global qualification',global_qualified=False,f06_qualified_rows_produced=0,actual_supply_rows=0,production_authorization=False,new_skill_recognized=0,prior_history_preserved=True,livs_attempted=len(rows),livs_completed=sum(r['completed'] for r in rows),reference_cases_new=0,reference_cases_prior_locked=15,checks=checks,passed=sum(r['passed'] for r in checks),failed=sum(not r['passed'] for r in checks),geometry_checks=geom,geometry_passed=sum(r['passed'] for r in geom),geometry_failed=sum(not r['passed'] for r in geom),tendency_diagnostics=tend,pressure_cache_diagnostics=cache,independent_estimator_diagnostics=ests,pv_diagnostics=pvdiag,remaining=['high resolution PV and pressure convergence; projected curl and physical transport','3D compressible/moist atmosphere, ocean/ice annual coupled climate; F06'])
(P/'TRACK-SUMMARY.json').write_text(json.dumps(out,indent=2)+'\n')
