import json,math
from pathlib import Path
P=Path(__file__).parent;T=json.load(open(P/'DYNAMIC-GATES.json'))['thresholds'];rows=[json.load(open(p)) for p in sorted(P.glob('NUM-*.json'))];pressure=[json.load(open(p)) for p in sorted(P.glob('PRESSURE-[45]-*.json'))];vector=[json.load(open(p)) for p in sorted(P.glob('VECTOR-CHECK-*.json'))];checks=[];pvdiag=[];geom=[];raw=[]
def ck(case,k,v,t,ok):checks.append(dict(case=case,metric=k,observed=v,threshold=t,passed=bool(ok),representation='cell_mean_distinct_diagnostic'))
metrics=[('height_relative','finest_height_relative'),('velocity_relative','finest_velocity_relative'),('pv_relative','finest_pv_relative'),('mass_relative','mass_relative'),('energy_dynamic_relative','energy_relative'),('potential_enstrophy_relative','potential_enstrophy_relative'),('vorticity_integral_relative','vorticity_integral_relative')]
for r in rows:
 case=f"{r['case']}/{r['candidate']}/{r['radius_m']}/{r['level']}/{r['nmult']}/{r['control']}"
 if not r['completed']:ck(case,'completed',False,True,False);continue
 if r['control']:continue
 for k,t in metrics:
  if r['level']<4 and t.startswith('finest'):continue
  v=r[k];ck(case,k,v,T[t],v<=T[t])
 ck(case,'positive_and_tangent',[r['minimum_depth_m'],r['tangent_velocity_max']],[0,1e-10],r['minimum_depth_m']>0 and r['tangent_velocity_max']<1e-10)
 raw.append(dict(case=case,level=r['level'],height_relative=r['raw_mean_vs_point_height_relative'],velocity_relative=r['raw_mean_vs_point_velocity_relative'],reference_mean_vs_point_height_m=r['reference_mean_vs_point_height_m'],scope='raw mean vs point, no replacement point-state gate'))
for name in ('wave_B','wave_C'):
 for c in ('R14D','R14V','R14F'):
  a=[next((r for r in rows if r['candidate']==c and r['case']==name and r['radius_m']==1250000 and r['level']==l and r['nmult']==1 and r['control'] is None),None) for l in (2,3,4)]
  if any(r is None or not r['completed'] for r in a):continue
  for k,t in metrics[:3]:
   v=[r[k] for r in a];orders=[math.log2(x/y) for x,y in zip(v,v[1:])];ck(name+'/'+c+'/convergence',k,dict(values=v,orders=orders),dict(finest=T[t],min_order=T['minimum_space_order']),v[-1]<T[t] and min(orders)>T['minimum_space_order'])
  for est in ['legacy','gauss','vector','least_squares']:
   v=[r['pv_estimators'][est] for r in a];orders=[math.log2(x/y) for x,y in zip(v,v[1:])];pvdiag.append(dict(case=name,dynamics=c,estimator=est,values=v,orders=orders,unchanged_threshold_diagnostic=v[-1]<T['finest_pv_relative'] and min(orders)>T['minimum_space_order'],scope='same-state PV comparator, not physical gate replacement'))
  for k,t in [('raw_mean_vs_point_height_relative','finest_height_relative'),('raw_mean_vs_point_velocity_relative','finest_velocity_relative')]:
   v=[r[k] for r in a];orders=[math.log2(x/y) for x,y in zip(v,v[1:])];raw.append(dict(case=name,dynamics=c,metric=k,values=v,orders=orders,unchanged_threshold_diagnostic=v[-1]<T[t] and min(orders)>T['minimum_space_order'],scope='raw mean vs point, not point-state gate replacement'))
a=[r for r in rows if r['candidate']=='R14V' and r['case']=='wave_B' and r['radius_m']==1250000 and r['level']==3];base=next(r for r in a if r['control'] is None and r['nmult']==1)
for r in a:
 if r['control']:
  v=r['velocity_relative']/base['velocity_relative'];ck('control/'+r['control'],'velocity_error_multiplier',v,T['control_error_multiplier'],v>T['control_error_multiplier'])
 if r['nmult']==2:
  v=abs(r['velocity_relative']-base['velocity_relative']);ck('half_dt','velocity_delta',v,.005,v<.005)
high=[r for r in rows if r['candidate']=='R14V' and r['case']=='wave_B' and r['level']==5 and r.get('completed')]
if high:
 fine=next(r for r in rows if r['candidate']=='R14V' and r['case']=='wave_B' and r['level']==4 and r['radius_m']==1250000 and r['control'] is None)
 for k,t in metrics[:3]:
  v=[fine[k],high[0][k]];order=math.log2(v[0]/v[1]);ck('wave_B/R14V/extra_level5',k,dict(values=v,order=order),dict(finest=T[t],min_order=T['minimum_space_order']),v[-1]<T[t] and order>T['minimum_space_order'])
 for k,t in [('raw_mean_vs_point_height_relative','finest_height_relative'),('raw_mean_vs_point_velocity_relative','finest_velocity_relative')]:
  v=[fine[k],high[0][k]];order=math.log2(v[0]/v[1]);raw.append(dict(case='wave_B/R14V/extra_level5',metric=k,values=v,order=order,unchanged_threshold_diagnostic=v[-1]<T[t] and order>T['minimum_space_order'],scope='raw mean vs point, not point-state gate replacement'))
for r in pressure:
 g=r['geometry'];geom.append(dict(candidate=r['candidate'],level=r['level'],metric='full_dual_residual',observed=g['dual_relative_residual'],threshold=1e-8,passed=g['solver_info']==0 and g['dual_relative_residual']<=1e-8))
 for t in r['checks']:
  if t['field']=='adjoint_work':geom.append(dict(candidate=r['candidate'],level=r['level'],depth=t['depth'],normal=t['normalized_residual'],negative=t['sign_negative_residual'],scope='sign-control separation, diagnostic',passed=t['sign_negative_residual']>t['normalized_residual']))
for v in vector:
 for t in v['checks']:
  if 'sign_control_relative' in t:geom.append(dict(level=v['level'],case=t['case'],normal=t['vector_circ_relative'],negative=t['sign_control_relative'],scope='independent edge sign-control separation, diagnostic',passed=t['sign_control_relative']>t['vector_circ_relative']))
  if t['case']=='energy_actual_rhs':geom.append(dict(level=v['level'],case=t['case'],vector_normal=t['vector_normal'],normal=t['residual'],negative=t['sign_negative_residual'],scope='energy sign-control separation, diagnostic',passed=t['sign_negative_residual']>t['residual']))
refs={name:json.load(open(P/f'PV-REFERENCE-{name}.json')) for name in ('wave_B','wave_C')};out=dict(scope='R14 mean-compatible vector circulation/pressure and Schur conditioning; not full atmosphere',global_qualified=False,f06_qualified_rows_produced=0,actual_supply_rows=0,production_authorization=False,new_skill_recognized=0,prior_history_preserved=True,livs_attempted=len(rows),livs_completed=sum(r['completed'] for r in rows),reference_cases_new=0,reference_cases_prior_locked=15,checks=checks,passed=sum(r['passed'] for r in checks),failed=sum(not r['passed'] for r in checks),geometry_checks=geom,pressure_diagnostics=pressure,vector_diagnostics=vector,pv_reference_diagnostics=refs,same_state_pv_diagnostics=pvdiag,raw_mean_vs_point_diagnostics=raw,remaining=['high-resolution PV and Schur convergence; vector normal pressure compatibility','3D compressible/moist atmosphere, ocean/ice and annual climate; F06'])
(P/'TRACK-SUMMARY.json').write_text(json.dumps(out,indent=2)+'\n')
