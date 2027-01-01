import json,math
from pathlib import Path
P=Path(__file__).parent;T=json.load(open(P/'DYNAMIC-GATES.json'))['thresholds'];rows=[json.load(open(p)) for p in sorted(P.glob('NUM-*.json'))];pressure=[json.load(open(p)) for p in sorted(P.glob('PRESSURE-[2345]-*.json'))];checks=[];pvdiag=[];geom=[];raw=[]
def ck(case,k,v,t,ok,representation):checks.append(dict(case=case,metric=k,observed=v,threshold=t,passed=bool(ok),representation=representation))
metrics=[('height_relative','finest_height_relative'),('velocity_relative','finest_velocity_relative'),('pv_relative','finest_pv_relative'),('mass_relative','mass_relative'),('energy_dynamic_relative','energy_relative'),('potential_enstrophy_relative','potential_enstrophy_relative'),('vorticity_integral_relative','vorticity_integral_relative')]
for r in rows:
 rep='point' if r['candidate']=='R13P' else 'cell_mean_distinct_diagnostic';case=f"{r['case']}/{r['candidate']}/{r['radius_m']}/{r['level']}/{r['nmult']}/{r['control']}"
 if not r['completed']:ck(case,'completed',False,True,False,rep);continue
 if r['control']:continue
 for k,t in metrics:
  if r['level']<4 and t.startswith('finest'):continue
  v=r[k];ck(case,k,v,T[t],v<=T[t],rep)
 ck(case,'positive_and_tangent',[r['minimum_depth_m'],r['tangent_velocity_max']],[0,1e-10],r['minimum_depth_m']>0 and r['tangent_velocity_max']<1e-10,rep)
 if rep!='point':raw.append(dict(case=case,level=r['level'],height_relative=r['raw_mean_vs_point_height_relative'],velocity_relative=r['raw_mean_vs_point_velocity_relative'],reference_mean_vs_point_height_m=r['reference_mean_vs_point_height_m'],reference_mean_vs_point_velocity_m_s=r['reference_mean_vs_point_velocity_m_s'],scope='raw means against point reference, not point-state solver qualification'))
for name in ('wave_B','wave_C'):
 for c in ('R13P','R13A','R13L'):
  rep='point' if c=='R13P' else 'cell_mean_distinct_diagnostic';levels=(3,4) if c=='R13L' else (2,3,4);a=[next((r for r in rows if r['candidate']==c and r['case']==name and r['radius_m']==1250000 and r['level']==l and r['nmult']==1 and r['control'] is None),None) for l in levels]
  if any(r is None or not r['completed'] for r in a):continue
  for k,t in metrics[:3]:
   v=[r[k] for r in a];orders=[math.log2(x/y) for x,y in zip(v,v[1:])];ck(name+'/'+c+'/convergence',k,dict(values=v,orders=orders,levels=levels),dict(finest=T[t],min_order=T['minimum_space_order']),v[-1]<T[t] and min(orders)>T['minimum_space_order'],rep)
  for est in ['legacy','gauss','least_squares']:
   v=[r['pv_estimators'][est] for r in a];orders=[math.log2(x/y) for x,y in zip(v,v[1:])];pvdiag.append(dict(case=name,dynamics=c,estimator=est,levels=levels,values=v,orders=orders,unchanged_threshold_diagnostic=v[-1]<T['finest_pv_relative'] and min(orders)>T['minimum_space_order'],scope='same-state PV comparator; mean reference uses circulation/mean h'))
  if rep!='point':
   for k,t in [('raw_mean_vs_point_height_relative','finest_height_relative'),('raw_mean_vs_point_velocity_relative','finest_velocity_relative')]:
    v=[r[k] for r in a];orders=[math.log2(x/y) for x,y in zip(v,v[1:])];raw.append(dict(case=name,dynamics=c,metric=k,levels=levels,values=v,orders=orders,unchanged_threshold_diagnostic=v[-1]<T[t] and min(orders)>T['minimum_space_order'],scope='raw mean against point reference, not replacement point-state gate'))
a=[r for r in rows if r['candidate']=='R13A' and r['case']=='wave_B' and r['radius_m']==1250000 and r['level']==3];base=next(r for r in a if r['control'] is None and r['nmult']==1)
for r in a:
 if r['control']:
  v=r['velocity_relative']/base['velocity_relative'];ck('control/'+r['control'],'velocity_error_multiplier',v,T['control_error_multiplier'],v>T['control_error_multiplier'],'cell_mean_distinct_diagnostic')
 if r['nmult']==2:
  v=abs(r['velocity_relative']-base['velocity_relative']);ck('half_dt','velocity_delta',v,.005,v<.005,'cell_mean_distinct_diagnostic')
high=[r for r in rows if r['candidate']=='R13A' and r['case']=='wave_B' and r['level']==5 and r.get('completed')]
if high:
 fine=next(r for r in rows if r['candidate']=='R13A' and r['case']=='wave_B' and r['radius_m']==1250000 and r['level']==4 and r['control'] is None)
 for k,t in metrics[:3]:
  v=[fine[k],high[0][k]];order=math.log2(v[0]/v[1]);ck('wave_B/R13A/extra_level5',k,dict(values=v,order=order),dict(finest=T[t],min_order=T['minimum_space_order']),v[-1]<T[t] and order>T['minimum_space_order'],'cell_mean_distinct_diagnostic')
 for k,t in [('raw_mean_vs_point_height_relative','finest_height_relative'),('raw_mean_vs_point_velocity_relative','finest_velocity_relative')]:
  v=[fine[k],high[0][k]];order=math.log2(v[0]/v[1]);raw.append(dict(case='wave_B/R13A/extra_level5',metric=k,values=v,order=order,unchanged_threshold_diagnostic=v[-1]<T[t] and order>T['minimum_space_order'],scope='raw mean against point reference; not point-state gate replacement'))
for r in pressure:
 g=r['geometry']
 if 'solver_info' in g:geom.append(dict(candidate=r['candidate'],level=r['level'],residual=g['dual_relative_residual'],threshold=1e-8,passed=g['solver_info']==0 and g['dual_relative_residual']<=1e-8))
 for t in r['checks']:
  if t['field']=='adjoint_work':geom.append(dict(candidate=r['candidate'],level=r['level'],depth=t['depth'],normal=t['normalized_residual'],negative=t['sign_negative_residual'],scope='sign control separation, no newly fitted threshold',passed=t['sign_negative_residual']>t['normalized_residual']))
quad=json.load(open(P/'QUADRATURE-CHECKS.json'));fast=json.load(open(P/'FAST-REFERENCE-CHECKS.json'));out=dict(scope='R13 point vs cell-average compatible pressure/divergence nonlinear SW limited diagnostics',global_qualified=False,f06_qualified_rows_produced=0,actual_supply_rows=0,production_authorization=False,new_skill_recognized=0,prior_history_preserved=True,livs_attempted=len(rows),livs_completed=sum(r['completed'] for r in rows),reference_cases_new=0,reference_cases_prior_locked=15,checks=checks,passed=sum(r['passed'] for r in checks),failed=sum(not r['passed'] for r in checks),pressure_geometry_checks=geom,pressure_diagnostics=pressure,quadrature_diagnostics=quad,fast_reference_checks=fast,same_state_pv_diagnostics=pvdiag,raw_mean_vs_point_diagnostics=raw,remaining=['point/mean representation mismatch and PV saturation','geometry convergence, high-resolution costs and conservation-compatible pressure/divergence','full independent 3D moist atmosphere, ocean/ice and annual climate, F06'])
(P/'TRACK-SUMMARY.json').write_text(json.dumps(out,indent=2)+'\n')
