import glob,json,math
from pathlib import Path
P=Path(__file__).parent;T=json.load(open(P/'DYNAMIC-GATES.json'))['thresholds'];checks=[];groups={}
metric=[('height_relative','finest_height_relative'),('velocity_relative','finest_velocity_relative'),('pv_relative','finest_pv_relative'),('mass_relative','mass_relative'),('energy_dynamic_relative','energy_relative'),('potential_enstrophy_relative','potential_enstrophy_relative'),('vorticity_integral_relative','vorticity_integral_relative')]
def ck(group,case,metric,value,threshold,passed):checks.append(dict(group=group,case=case,metric=metric,observed=value,threshold=threshold,passed=bool(passed)))
for f in sorted(P.glob('NUM-*.json'))+sorted(P.glob('MOMENT-*-*.json'))+[P/'HELDOUT-RESULTS.json']:
 if 'COST' in f.name:continue
 r=json.load(open(f));g=f.stem;groups[g]={'attempted':len(r),'completed':sum(x['completed'] for x in r)}
 for x in r:
  case=x['candidate']+'/'+x['case'];
  if not x['completed']:ck(g,case,'completed',False,True,False);continue
  if x.get('control'):continue
  # At levels 2 and 3 only conservation thresholds apply (not final accuracy acceptance).
  for k,t in metric:
   if x['level']<4 and t.startswith('finest'):continue
   v=x[k];ck(g,case,k,v,T[t],v<=T[t])
  if x['case']=='rest':
   v=max(x['height_absolute_m'],x['velocity_absolute_m_s']);ck(g,case,'rest',v,1e-10,v<1e-10)
  if 'independent_pv_relative' in x and x['level']==4:
   v=x['independent_pv_relative'];ck(g,case,'independent_pv',v,T['finest_pv_relative'],v<T['finest_pv_relative'])
# spatial convergence of geometry candidate in LIVS radius
for case in ['moving','steady']:
 a=[next(x for x in json.load(open(P/f'MOMENT-{level}-1250000.json')) if x['case']==case) for level in [2,3,4]]
 for k,t in metric[:3]:
  values=[r[k] for r in a];orders=[math.log(x/y,2) for x,y in zip(values,values[1:])];ck('convergence',case,k,{'values':values,'orders':orders},T['minimum_space_order'],min(orders)>T['minimum_space_order'] and values[-1]<T[t])
h=json.load(open(P/'HELDOUT-RESULTS.json'));ref=next(x for x in h if x['candidate']=='moment' and x['level']==3 and x['case']=='moving' and x['nmult']==1 and x['control'] is None)
for r in h:
 if r['control']:
  ratio=r['velocity_relative']/ref['velocity_relative'];ck('negative-control',r['control'],'velocity_error_multiplier',ratio,T['control_error_multiplier'],ratio>T['control_error_multiplier'])
 if r['nmult']==2:
  v=abs(r['velocity_relative']-ref['velocity_relative']);ck('time-control',r['case'],'half_dt_velocity_delta',v,.005,v<.005)
 if 'energy_derivative_relative' in r and not r['control']:
  ck('independent-energy',r['case'],'sign_negative_separation',{'normal':r['energy_derivative_relative'],'negative':r['negative_energy_derivative_relative']},'negative > normal (diagnostic)',r['negative_energy_derivative_relative']>r['energy_derivative_relative'])
out=dict(scope='one-layer rotating shallow-water analytic diagnostics; no climate adoption',global_qualified=False,f06_qualified_rows_produced=0,actual_supply_rows=0,production_authorization=False,new_skill_recognized=0,r07_retained=True,groups=groups,checks=checks,passed=sum(c['passed'] for c in checks),failed=sum(not c['passed'] for c in checks),remaining=['nonlinear independent published case executable counterpart','3D compressible/moist atmosphere, ocean/ice coupling, 365-day climate, F06 and production','global sparse preprocessing scaling, regional/wet-dry dynamics'])
(P/'TRACK-SUMMARY.json').write_text(json.dumps(out,indent=2)+'\n')
