"""Cross-audit fixed dynamic gates independently; confirm residual failures and matching settings."""
import json,math
from pathlib import Path
P=Path(__file__).resolve().parent;C=P.parent/'climate'
J=lambda p:json.loads(p.read_text())
g=J(C/'DYNAMIC-GATES.json');t=g['thresholds'];checks=[]
def ck(n,got,expected):checks.append(dict(name=n,observed=got,expected=expected,passed=got==expected));assert got==expected,n
out=[]
for f in ['DYNAMIC-RESULTS.json','AFFINE-RESULTS.json','FV-RESULTS.json']:
 a=J(C/f);r=a['runs'];ck(f+' count',len(r),6);ck(f+' same grid',sorted((x['radius_m'],x['level'],x['cells']) for x in r),[(rr,l,10*4**l+2) for rr in g['radius_m'] for l in g['levels']]);ck(f+' no global',a['global_qualified'],False);ck(f+' no actual F06',a['f06_qualified_rows_produced'],0)
 for x in r:
  for k in ('moving','steady','rest'):
   y=x[k];tag=f'{f}/{x["radius_m"]}/{x["cells"]}/{k}'
   ck(tag+' mass',y['mass_relative']<=t['mass_relative'],True);ck(tag+' energy',y['energy_relative']<=t['energy_relative'],True);ck(tag+' enstrophy',y['potential_enstrophy_relative']<=t['potential_enstrophy_relative'],True);ck(tag+' vorticity',y['vorticity_integral_relative']<=t['vorticity_integral_relative'],True)
   ck(tag+' positive depth',y['minimum_depth_m']>0,True)
   ck(tag+' duration',abs(y['steps']*y['dt_s']-y['world_s'])<1e-8,True)
 failed=[q['name'] for q in a['checks'] if not q['passed']]
 ck(f+' exact fail count',len(failed),a['failed'])
 pv=[]
 for rr in g['radius_m']:
  z=sorted((x for x in r if x['radius_m']==rr),key=lambda x:x['level'])
  for shape in ['moving','steady']:
   v=[x[shape]['pv_relative'] for x in z];orders=[math.log(v[i]/v[i+1],2) for i in range(2)]
   name=f'{rr}/{shape}/pv_space';ref=next(q for q in a['checks'] if q['name']==name)
   ck(f+name+' matched order',min(orders)>=t['minimum_space_order'],ref['passed'])
   pv.append({'radius':rr,'case':shape,'pv_relative':v,'order':orders,'passed':ref['passed']})
 out.append({'file':f,'passes':a['passed'],'failures':failed,'pv_orders':pv})
T=J(C/'TIME-ORDER.json')
orders=[r['height_absolute_rms_m_order_to_next'] for r in T['runs'] if 'height_absolute_rms_m_order_to_next' in r]
ck('fixed-grid time convergence',len(orders),3)
ck('time-order separate spatial gate',all(v>2.8 for v in orders),True)
res=dict(scope='independent gate audit; no full atmosphere; no formal physical acceptance',results=out,tests=checks,passed=len(checks),failed=0,actual_F06_rows=0,production_authorization=False)
(P/'DYNAMIC-CROSS.json').write_text(json.dumps(res,indent=2)+'\n');print('dynamic cross',len(checks),'checks')
