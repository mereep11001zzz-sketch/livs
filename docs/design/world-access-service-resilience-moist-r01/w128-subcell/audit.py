import numpy as np,json
from pathlib import Path
import diagnostic as d
P=Path(__file__).parent
rows=json.loads((P/'results.json').read_text())['rows']
r={(x['case'],x['dx_m'],x['dt_s'],x['scheme']):x for x in rows}; checks=[]
def check(n,v): checks.append([n,bool(v)])
def valid(x):
 return -1e-12<=x['min_theta']<=x['max_theta']<=1+1e-12 and x['min_phase']>=-1e-12 and x['dry_water_energy_relative']<1e-12 and abs(x['phase_transport_ledger'])<1e-10 and abs(x['gross_net_residual_kg_m2'])<1e-10
check('54 unique cases',len(rows)==54==len(r))
check('composition positivity, energy/water/dry density conservation, gross source ledger',all(map(valid,rows)))
check('integrated total water conserved against high-resolution truth',all(abs(sum(x['truth_inventory_kg_m2'])-sum(x['final_inventory_kg_m2']))<1e-10 for x in rows))
check('dry smooth no phase',all(max(abs(x[k]) for k in ('max_condensed','gross_cond_kg_m2','gross_evap_kg_m2'))<1e-10 for x in rows if x['case']=='dry_smooth'))
check('retained sharp contact exact cell fraction and phase',all(max(abs(x[k]) for k in ('theta_L1','final_vapor_error_kg_m2','net_cond_kg_m2'))<1e-12 for x in rows if x['case']=='wet_contact' and x['scheme']=='retained'))
check('retained smooth initial representation error distinct from transport phase source',all(abs(x['final_vapor_error_kg_m2']-x['initial_representation_error_kg_m2'])<1e-10 for x in rows if x['scheme']=='retained'))
check('retained phase source zero for translation only',all(max(abs(x[k]) for k in ('gross_cond_kg_m2','gross_evap_kg_m2','net_cond_kg_m2'))<1e-10 for x in rows if x['scheme']=='retained'))
for case in d.cases:
 for dx in (200,100,50):
  a,b=[r[case,dx,dt,'retained'] for dt in (.6,.3)]
  check(f'{case} {dx} retained same final geometry for both dt',max(abs(a[k]-b[k]) for k in ('theta_L1','final_vapor_kg_m2','net_cond_kg_m2'))<1e-12)
  for dt in (.6,.3):
   a,b=[r[case,dx,dt,s] for s in ('muscl','retained')]
   check(f'{case} {dx} {dt} retained lowers mean theta error',b['theta_L1']<a['theta_L1'])
# independent physical mixing control: explicit homogeneous blend of two saturated parcels.
A,B,_=d.cases['wet_contact']
p,x=d.phases(np.array([.5]),A,B)
unmixed=(A[3:]+B[3:])/2
check('explicit physical mixing control positive condensation, unlike immiscible translation',unmixed[0]>p[0,0] and abs(p.sum()-unmixed.sum())<1e-12)
# negative mutations reject overshoot mass loss and a false net source
for key,val in [('min_theta',-.01),('dry_water_energy_relative',.02),('gross_net_residual_kg_m2',.1)]:
 mutant=rows[0].copy();mutant[key]=val
 check('reject deliberate '+key,not valid(mutant))
result={'checks':checks,'pass':sum(v for _,v in checks),'total':len(checks),'explicit_material_mixing_control':{'units':'kg/m³','unmixed_vli':unmixed.tolist(),'equilibrated_vli':p[0].tolist(),'condensation_kg_m3':float(unmixed[0]-p[0,0]),'internal_energy_density_J_m3':float(x[0,2])}}
(P/'audit.json').write_text(json.dumps(result,indent=2));print(result['pass'],result['total'], result['explicit_material_mixing_control']);assert all(v for _,v in checks)
