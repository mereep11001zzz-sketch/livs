import json,math
from pathlib import Path
P=Path(__file__).parent;T=json.load(open(P/'DYNAMIC-GATES.json'))['thresholds'];groups={};checks=[]
def ck(g,case,k,v,t,ok):checks.append(dict(group=g,case=case,metric=k,observed=v,threshold=t,passed=bool(ok)))
metric=[('height_relative','finest_height_relative'),('velocity_relative','finest_velocity_relative'),('pv_relative','finest_pv_relative'),('mass_relative','mass_relative'),('energy_dynamic_relative','energy_relative'),('potential_enstrophy_relative','potential_enstrophy_relative'),('vorticity_integral_relative','vorticity_integral_relative')]
for f in sorted(P.glob('NUM-*.json'))+sorted(P.glob('REFINED-[zh]*.json'))+[P/'LEAKAGE-RESULTS.json']:
 r=json.load(open(f));g=f.stem;groups[g]=dict(attempted=len(r),completed=sum(x.get('completed',True) for x in r))
 for x in r:
  case=x['candidate']+'/'+x['case']
  if not x.get('completed',True):ck(g,case,'completed',False,True,False);continue
  if x.get('control'):continue
  for k,t in metric:
   if x['level']<4 and t.startswith('finest'):continue
   v=x[k];ck(g,case,k,v,T[t],v<=T[t])
for name in ('zonal_wave','heldout_wave'):
 for candidate in ('R07','R08','R09-geometry1200'):
  a=[next(r for r in json.load(open(P/f'{"REFINED" if candidate=="R09-geometry1200" else "NUM"}-{name}-{i}-1250000.json')) if r['candidate']==candidate and r['nmult']==1 and r['control'] is None) for i in (2,3,4)]
  for k,t in metric[:3]:
   v=[r[k] for r in a];orders=[math.log2(x/y) for x,y in zip(v,v[1:])];ck('convergence',name+'/'+candidate,k,dict(values=v,orders=orders),dict(order=T['minimum_space_order'],finest=T[t]),min(orders)>T['minimum_space_order'] and v[-1]<T[t])
r=json.load(open(P/'NUM-zonal_wave-3-1250000.json'));base=next(x for x in r if x['candidate']=='R08' and x['control'] is None and x['nmult']==1)
for x in r:
 if x['control']:
  v=x['velocity_relative']/base['velocity_relative'];ck('negative_control',x['control'],'velocity_error_multiplier',v,T['control_error_multiplier'],v>T['control_error_multiplier'])
 if x['nmult']==2:
  v=abs(x['velocity_relative']-base['velocity_relative']);ck('temporal','half dt','velocity difference',v,.005,v<.005)
ref=json.load(open(P/'REFERENCE-COMPARISON.json'));summary=dict(scope='Independent nonlinear axisymmetric spectral reference versus LIVS spherical 2D solver; limited test, no qualification',global_qualified=False,f06_qualified_rows_produced=0,actual_supply_rows=0,production_authorization=False,new_skill_recognized=0,prior_history_preserved=True,groups=groups,checks=checks,passed=sum(x['passed'] for x in checks),failed=sum(not x['passed'] for x in checks),reference_cases=8,reference_diagnostics=ref,remaining=['published independent nonaxisymmetric benchmark and verified legacy model runtime','geometry precomputation scaling, alternative nonlinear non-axisymmetric meshes and cost isolation','compressible moist atmosphere, ocean/ice coupled annual climate and F06'])
(P/'TRACK-SUMMARY.json').write_text(json.dumps(summary,indent=2)+'\n')
