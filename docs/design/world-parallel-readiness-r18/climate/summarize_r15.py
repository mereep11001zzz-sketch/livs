import json,math
from pathlib import Path
P=Path(__file__).parent;T=json.load(open(P/'DYNAMIC-GATES.json'))['thresholds'];rows=[json.load(open(p)) for p in sorted(P.glob('NUM-*.json'))];off=[json.load(open(p)) for p in sorted(P.glob('OFFGRID-*.json'))];checks=[];geom=[];pvdiag=[]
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
 pvdiag.append(dict(case=case,estimators=r['pv_estimators'],decomposition=r['error_decomposition'],scope='same-state diagnostic not gate replacement'))
for name in ('wave_B','wave_C'):
 for c in ('R15Q','R15C'):
  a=[r for r in rows if r.get('completed') and r['case']==name and r['candidate']==c and r['radius_m']==1250000 and not r['control'] and r['nmult']==1];a.sort(key=lambda r:r['level'])
  if len(a)>=3:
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
for a in off:
 for r in a['checks']:
  if 'sign_negative_edge_relative' in r:geom.append(dict(level=a['level'],case=r['field'],candidate=r['candidate'],metric='edge_sign_negative',normal=r['edge_relative'],negative=r['sign_negative_edge_relative'],passed=r['sign_negative_edge_relative']>r['edge_relative']))
  geom.append(dict(level=a['level'],case=r['field'],candidate=r['candidate'],metric='closed_sum_relative',observed=r['closed_sum_relative'],threshold=1e-12,passed=r['closed_sum_relative']<1e-12))
out=dict(scope='R15 geometry-only local circulation and split Schur storage; actual mean-state shallow-water integration, separate off-grid/noise diagnostics; no global qualification',global_qualified=False,f06_qualified_rows_produced=0,actual_supply_rows=0,production_authorization=False,new_skill_recognized=0,prior_history_preserved=True,livs_attempted=len(rows),livs_completed=sum(r['completed'] for r in rows),reference_cases_new=0,reference_cases_prior_locked=15,checks=checks,passed=sum(r['passed'] for r in checks),failed=sum(not r['passed'] for r in checks),geometry_checks=geom,geometry_passed=sum(r['passed'] for r in geom),geometry_failed=sum(not r['passed'] for r in geom),offgrid=off,tendency_diagnostics=[json.load(open(p)) for p in sorted(P.glob('TENDENCY-*.json'))],pv_diagnostics=pvdiag,remaining=['verify high resolution PV and pressure convergence; vector normal pressure compatibility','3D compressible/moist atmosphere, ocean/ice annual coupled climate; F06'])
(P/'TRACK-SUMMARY.json').write_text(json.dumps(out,indent=2)+'\n')
