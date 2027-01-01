import json,math
from pathlib import Path
P=Path(__file__).parent;T=json.load(open(P/'DYNAMIC-GATES.json'))['thresholds'];checks=[];rows=[json.load(open(p)) for p in sorted(P.glob('NUM-*.json'))]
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
for name in ('wave_A','wave_B'):
 for c in ('R07','R09'):
  a=[next(r for r in rows if r['candidate']==c and r['case']==name and r['radius_m']==1250000 and r['level']==l and r['nmult']==1 and r['control'] is None) for l in (2,3,4)]
  for k,t in metrics[:3]:
   v=[r[k] for r in a];orders=[math.log2(x/y) for x,y in zip(v,v[1:])];ck(name+'/'+c+'/convergence',k,dict(values=v,orders=orders),dict(finest=T[t],min_order=T['minimum_space_order']),v[-1]<T[t] and min(orders)>T['minimum_space_order'])
a=[r for r in rows if r['candidate']=='R09' and r['case']=='wave_A' and r['radius_m']==1250000 and r['level']==3];base=next(r for r in a if r['control'] is None and r['nmult']==1)
for r in a:
 if r['control']:
  v=r['velocity_relative']/base['velocity_relative'];ck('control/'+r['control'],'velocity_error_multiplier',v,T['control_error_multiplier'],v>T['control_error_multiplier'])
 if r['nmult']==2:
  v=abs(r['velocity_relative']-base['velocity_relative']);ck('half_dt','velocity_delta',v,.005,v<.005)
ref=json.load(open(P/'REFERENCE-COMPARISON.json'));out=dict(scope='independent nonaxisymmetric smooth nonlinear spherical shallow-water; no full atmosphere',global_qualified=False,f06_qualified_rows_produced=0,actual_supply_rows=0,production_authorization=False,new_skill_recognized=0,prior_history_preserved=True,livs_attempted=len(rows),livs_completed=sum(r['completed'] for r in rows),reference_cases=len(ref['comparisons']),checks=checks,passed=sum(r['passed'] for r in checks),failed=sum(not r['passed'] for r in checks),reference_diagnostics=ref,remaining=['strong/shock/wet-dry and published instability reference execution','PV convergence and computational cost at large mesh','3D compressible moist atmosphere; ocean/ice and annual climate; F06 and actual runtime'])
(P/'TRACK-SUMMARY.json').write_text(json.dumps(out,indent=2)+'\n')
