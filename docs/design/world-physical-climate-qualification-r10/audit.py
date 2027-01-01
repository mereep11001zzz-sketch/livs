"""Audit archived results without external package. Numerical pass != global acceptance."""
import json, numpy as np
from pathlib import Path
root=Path(__file__).resolve().parent
def get(n):return json.load(open(root/n))
g=get('GATES-FROZEN.json');m=get('mixed-results.json');c=get('mixed-constant-results.json');w=get('wsm6-results.json');r=get('radiation-results.json');a=get('adaptive-results.json');k=get('reference-checks.json');u=get('micro-radiation-results.json')
checks={}
def check(name,condition):checks[name]=bool(condition)
allm=m['rows']+c['rows']
check('80_column_cases',len(allm)==80)
check('water',all(x['max_water_relative']<=g['water_relative_max'] for x in allm))
check('enthalpy_water_PE',all(x['max_energy_relative']<=g['enthalpy_plus_water_PE_relative_max'] for x in allm))
check('nonnegative',all(x['minmass']>=-g['negative_mass_tolerance_kg_m2'] for x in allm))
loc=m['local_controls']
check('seeded_WBF',all(x['final'][3]>x['initial'][3] and x['final'][1]<x['initial'][1] for x in loc if x['seed']>0 and x['RH_water']==1.))
check('supercooled_liquid_persists',all(x['final'][1]==x['initial'][1] and x['final'][3]==0 for x in loc if x['seed']==0 and x['RH_water']==1.))
check('local_H',max(x['H_abs_error'] for x in loc)<1e-8)
check('local_water',max(x['water_abs_error'] for x in loc)<1e-12)
fine={x['case']:x for x in m['rows'] if x['n']==80 and x['dtcap']==2.5}
check('clear_no_precip',fine['clear']['ground_total']==0)
check('cold_snow_sublimates',fine['dry_snow']['ledger']['snow_sub']>fine['cold_snow']['ledger']['snow_sub'])
check('cold_snow_ground',fine['cold_snow']['ground'][4]>0 and fine['cold_snow']['ground'][2]==0)
check('warm_nose_melt',fine['warm_nose_snow']['ledger']['melt']>0 and fine['warm_nose_snow']['ground'][2]>0 and fine['warm_nose_snow']['ground'][4]==0)
check('homogeneous_freeze',fine['homogeneous_cold']['ledger']['freeze']>0 and fine['homogeneous_cold']['final_phase'][1]<1e-10)
check('actual_WSM6_40',len(w)==40 and all(x.get('status')=='executed' and x['finite'] for x in w))
check('moment_quadrature_54',len(k['moment'])==54 and k['quad_max']<1e-10)
check('R09_unchanged_4',len(k['regression'])==4 and k['r09_all_exact'])
check('official_allsky_7008',sum(x['values'] for x in r['official'])==7008 and all(x['all_within'] for x in r['official']))
check('radiation_heating_ledger',r['max_energy_closure']<=g['radiation_energy_relative_max'])
check('micro_to_radiation_24',len(u)==24 and all(x['enthalpy_relative_error']<=g['radiation_energy_relative_max'] for x in u))
check('cloud_comparison_48',len(r['rows'])==48)
check('latent_36',len(get('phase-latent-results.json')['latent'])==36 and get('phase-latent-results.json')['max_error']<1e-10)
def convergence(rows):
 out=[]
 for case in sorted(set(x['case'] for x in rows)):
  rr={(x['n'],x['dtcap']):x['ground_total'] for x in rows if x['case']==case};d=abs(rr[80,5]-rr[80,2.5]);dx=abs(rr[80,10]-rr[160,10]);s=g['convergence_screen'];rel=(rr[80,2.5]<=.1 or d/rr[80,2.5]<=.1) and (rr[160,10]<=.1 or dx/rr[160,10]<=.1)
  out.append(dict(case=case,dt_abs=d,grid_abs=dx,pass_screen=bool(d<=s['fine_dt_ground_absolute_kg_m2'] and dx<=s['fine_grid_ground_absolute_kg_m2'] and rel)))
 return out
def screen(x):
 s=g['reduced_allsky_screen'];return max(x['rmse'][:2])<=s['boundary_rmse_W_m2'] and max(x['max_abs'][:2])<=s['boundary_max_W_m2'] and abs(x['mean_absorption_bias'])<=s['column_absorption_bias_W_m2']
con=convergence(m['rows']);con0=convergence(c['rows'])
check('fixed_screen_moment',all(x['pass_screen'] for x in con))
screen_results=[dict(**x,passes=screen(x)) for x in r['comparisons']+a]
summary=dict(checks=checks,passed=sum(checks.values()),total=len(checks),moment_convergence=con,constant_convergence=con0,allsky_screen=screen_results,max_water=max(x['max_water_relative'] for x in allm),max_energy=max(x['max_energy_relative'] for x in allm),max_WSM6_water_residual=max(x['water_relative'] for x in w),max_micro_radiation_H=max(x['enthalpy_relative_error'] for x in u),production_authorized=False,global_climate='NOT_RETESTED / previous FAIL')
assert all(checks.values()),checks
(root/'audit-results.json').write_text(json.dumps(summary,indent=2)+'\n')
print('Audit',sum(checks.values()),'/',len(checks),'LIMITED',summary['max_water'],summary['max_energy'])
print('Allsky candidates',[(x['key'],x['passes']) for x in screen_results])
print('Constant convergence',[(x['case'],x['pass_screen']) for x in con0])
