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
 for c in ('R26P',):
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
independent=[json.load(open(p)) for p in sorted(P.glob("INDEPENDENT-MODES-*.json"))]
for r in independent:
 p=json.load(open(P/f"INDEPENDENT-COST-{r['level']}-{r['candidate']}.json")).get('pressure_geometry')
 if p is not None:geom.append(dict(case=f"independent/{r['candidate']}/L{r['level']}",metric='full_dual_residual',observed=p['dual_relative_residual'],threshold=1e-8,passed=p['solver_info']==0 and p['dual_relative_residual']<=1e-8,scope='geometry only; no full high integration'))

replacement=[json.load(open(p)) for p in sorted(P.glob("REPLACEMENT-CHECK-*.json"))]
for r in replacement:
 for k in ['pressure_mass_adjoint','mapping_relative']:
  v=r[k];geom.append(dict(case=f"replacement/L{r['level']}",metric=k,observed=v,threshold=1e-8,passed=v<=1e-8))
 geom.append(dict(case=f"replacement/L{r['level']}",metric='rank_preserved',observed=r['rank_new'],threshold=r['rank_old'],passed=r['rank_new']==r['rank_old']))
 geom.append(dict(case=f"replacement/L{r['level']}",metric='adjoint_sign_control',observed=r['pressure_mass_adjoint'],negative=r['sign_negative'],passed=r['sign_negative']>r['pressure_mass_adjoint']))
 for x in r['rows']:
  v=x['new_pressure_null'];geom.append(dict(case=f"replacement/L{r['level']}/degree{x['degree']}",metric='new_pressure_null',observed=v,threshold=1e-8,passed=v<=1e-8))
oper=[json.load(open(p)) for p in sorted(P.glob('PV-OPERATOR-*.json'))]
for r in oper:
 for k in ['adjoint_relative','linear_projection_relative','energy_relative','enstrophy_relative','mass_relative','analytic_update_relative_difference']:
  v=r[k];geom.append(dict(case=f"{r['level']}/PV-OPERATOR",metric=k,observed=v,threshold=1e-8,passed=v<=1e-8))
 geom.append(dict(case=f"{r['level']}/PV-OPERATOR",metric='adjoint_sign_control',observed=r['adjoint_relative'],negative=r['adjoint_sign_negative'],passed=r['adjoint_sign_negative']>r['adjoint_relative']))
probe=json.load(open(P/'REFINEMENT-PROBE.json'))
for k,v in probe['synthetic'].items():geom.append(dict(case='synthetic_direct_block',metric=k,observed=v,threshold=1e-8,passed=v<=1e-8))
v=probe['actual_forced_restart']['dual_relative_residual'];geom.append(dict(case='actual_forced_restart',metric='full_dual_residual',observed=v,threshold=1e-8,passed=v<=1e-8 and probe['actual_forced_restart']['solver_info']==0))
geom.append(dict(case='actual_forced_restart',metric='same_sparse_structure',observed=probe['same_sparse_structure'],threshold=True,passed=probe['same_sparse_structure']))
v=probe['actual_F_relative'];geom.append(dict(case='actual_forced_restart',metric='F_relative_vs_normal',observed=v,threshold=1e-8,passed=v<=1e-8,scope='diagnostic numerical consistency only'))
hp=json.load(open(P/'HIGH-PRESSURE-DIAG.json')) if (P/'HIGH-PRESSURE-DIAG.json').exists() else None
readback=json.load(open(P/'HIGH-PRESSURE-READBACK.json')) if (P/'HIGH-PRESSURE-READBACK.json').exists() else None
if hp:
 d=hp['diag'];v=d['dual_relative_residual'];geom.append(dict(case='high_pressure_standalone',metric='full_dual_residual',observed=v,threshold=1e-8,passed=v<=1e-8 and d['solver_info']==0))
if readback:
 for k in ['same_sparse_structure','same_moments']:geom.append(dict(case='high_pressure_readback',metric=k,observed=readback[k],threshold=True,passed=readback[k]))
 v=readback['new']['row_sum_max'];geom.append(dict(case='high_pressure_readback',metric='row_sum_max',observed=v,threshold=1e-12,passed=v<=1e-12))
high_status=json.load(open(P/"HIGH-STATUS.json")) if (P/"HIGH-STATUS.json").exists() else None
unverified=[] if not high_status or high_status.get("completed") else [high_status]
out=dict(scope='R26 true residual Schur refinement of rank-preserving gradient replacement; no global qualification',global_qualified=False,f06_qualified_rows_produced=0,actual_supply_rows=0,production_authorization=False,new_skill_recognized=0,prior_history_preserved=True,livs_attempted=len(rows)+len(unverified),livs_completed=sum(r['completed'] for r in rows),unverified=unverified,reference_cases_new=0,reference_cases_prior_locked=15,checks=checks,passed=sum(r['passed'] for r in checks),failed=sum(not r['passed'] for r in checks),geometry_checks=geom,geometry_passed=sum(r['passed'] for r in geom),geometry_failed=sum(not r['passed'] for r in geom),tendency_diagnostics=tend,independent_modes=independent,replacement_checks=replacement,refinement_probe=probe,high_pressure=hp,high_pressure_readback=readback,pv_operator_diagnostics=oper,pv_diagnostics=pvdiag,remaining=['high resolution PV/pressure convergence; local transport residual and added solve cost','3D compressible/moist atmosphere, ocean/ice annual coupled climate; F06'])
(P/'TRACK-SUMMARY.json').write_text(json.dumps(out,indent=2)+'\n')
