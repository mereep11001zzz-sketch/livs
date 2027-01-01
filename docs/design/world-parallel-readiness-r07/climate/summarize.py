"""Diagnostic-only summary. Frozen R04 bounds applied to 10x horizon; no qualification."""
import json
from pathlib import Path
P=Path(__file__).parent
load=lambda f:json.loads((P/f).read_text())
T=load('DYNAMIC-GATES.json')['thresholds']
groups={};checks=[]
for name in ['HIGH','LOCAL-IMPROVEMENT','INDEPENDENT']:
 rows=load(name+'-RESULTS.json')['runs'];groups[name]={'attempted':len(rows),'completed':sum(bool(r.get('completed',True)) for r in rows)}
 for r in rows:
  if name=='INDEPENDENT':
   vals={'independent_pv_relative':(r['independent_pv_relative'],T['finest_pv_relative']), 'energy_derivative_relative':(r['energy_derivative_relative'],None),'negative_energy_derivative_relative':(r['negative_energy_derivative_relative'],None), 'base_height_relative':(r['base_result']['height_relative'],T['finest_height_relative']), 'base_velocity_relative':(r['base_result']['velocity_relative'],T['finest_velocity_relative']), 'rhs_pv_relative':(r['rhs_pv_relative'],T['finest_pv_relative'])}
  elif not r.get('completed',True): continue
  else:
   vals={k:(r[k],T[t]) for k,t in [('height_relative','finest_height_relative'),('velocity_relative','finest_velocity_relative'),('pv_relative','finest_pv_relative'),('mass_relative','mass_relative'),('energy_dynamic_relative','energy_relative'),('potential_enstrophy_relative','potential_enstrophy_relative'),('vorticity_integral_relative','vorticity_integral_relative')]}
  for k,(v,t) in vals.items():
   checks.append(dict(group=name,case=r['case'],radius_m=r['radius_m'],level=r['level'],variant=r.get('variant'),metric=k,observed=v,diagnostic_threshold=t,passed=None if t is None else v<=t))
 for name2 in ['passed','failed','unthresholded']: groups[name][name2]=sum(c['group']==name and c['passed'] is {'passed':True,'failed':False,'unthresholded':None}[name2] for c in checks)
s={'scope':'R07 A local spherical rotating shallow-water analytic research, 10x horizon diagnostic only','global_qualified':False,'f06_qualified_rows_produced':0,'actual_supply_rows':0,'production_authorization':False,'new_skill_recognized':0,'prior_failures_preserved':True,'groups':groups,'checks':checks,'remaining':['2562-cell moving height error remains above 2.5%','higher mesh is a diagnostic, not replacement of frozen level-4 gate','full compressible multilayer and atmosphere-ocean-ice annual climate not run','global climate F06 and implementation inputs remain blocked']}
(P/'TRACK-SUMMARY.json').write_text(json.dumps(s,indent=2)+'\n')
