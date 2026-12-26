#!/usr/bin/env python3
"""Independent E altitude readback and fixed role checks before new climate results."""
import json,hashlib,csv
from pathlib import Path
import numpy as np
o=Path(__file__).parent;w=json.loads(Path('/tmp/livs-w114-root/expanded-model-reference.json').read_text());ss=[q for q in w['sites'] if q['source_set']=='expanded'];g=json.loads(Path('/tmp/livs-w115-terrain/terrain-review.json').read_text())
def hasharr(a):return hashlib.sha256(a.tobytes()).hexdigest()
D=np.fromfile('/tmp/livs-w111-terrain-work/D-height_m.bin',dtype='<i2').reshape(1500,3000);E=np.fromfile('/tmp/livs-w115-terrain-work/E-height_m.bin',dtype='<i2').reshape(1500,3000);assert hasharr(D)==g['D_native_sha256'] and hasharr(E)==g['E_native_sha256']
s=Path('/tmp/livs-w110-shared');t=np.load(s/'combined-land-topology.npz');l=t['landmask'];assert hasharr(l)==g['land_sha256'];assert hasharr(t['largest_ocean_4near'])==g['ocean_sha256'];assert hasharr(np.load(s/'territorial-allocation-W108.npz')['territorial_index_candidate'])==g['territory_sha256']
assert np.array_equal(E[~l],D[~l])
L=l.reshape(300,5,600,5).mean((1,3))
out={};table=[]
for name,h in [('D',D),('E',E)]:
 hc=np.where(l,h,0).reshape(300,5,600,5).mean((1,3))/np.maximum(L,1e-12)
 points=[]
 for q in ss:
  i,j=divmod(q['native_cell_id'],3000);r,c=divmod(q['coarse_cell_id'],600);assert (i//5,j//5)==(r,c);assert bool(l[i,j])==q['D_native_land']
  v={'id':q['id'],'group':q['group'],'role':q['role'],'fixed_native_cell_id':q['native_cell_id'],'fixed_coarse_id':q['coarse_cell_id'],'land':bool(l[i,j]),'height_m':int(h[i,j]) if l[i,j] else None,'coarse_height_m':float(hc[r,c]) if L[r,c]>0 else None,'model_land_fraction':float(L[r,c]),'coast_km':q['D_coastline_distance_km'],'usable':q['point_usable'],'source_signature':q['monthly_series_signature']}
  if name=='D':assert v['height_m']==q['D_native_h_m']
  points.append(v)
 groups=[]
 for group in sorted({q['group'] for q in points}):
  pts=[q for q in points if q['group']==group];c,m=[next(q for q in pts if q['role']==k) for k in ['coastal','highland']];it=next(q for q in pts if q['role'] not in ['coastal','highland'])
  def coast(q):return (q['coast_km']<=20 and q['height_m']<=300) if q['land'] else None
  def gap(a,b,k,t):return None if a[k] is None or b[k] is None else a[k]-b[k]>=t
  ng={'coast':coast(c),'highland_vs_coast':gap(m,c,'height_m',150),'ridge_vs_interior':gap(m,it,'height_m',100),'interior_role':it['coast_km']-c['coast_km']>=10 if it['role']=='interior' else coast(it)}
  cg={'highland_vs_coast':gap(m,c,'coarse_height_m',150),'ridge_vs_interior':gap(m,it,'coarse_height_m',100)}
  core=all(ng[k] is True for k in ['coast','highland_vs_coast','interior_role']);complete=len({q['fixed_coarse_id'] for q in pts if q['usable']})==3 and len({q['source_signature'] for q in pts})==3
  v={'group':group,'native_role_checks':ng,'coarse_role_checks':cg,'native_core_proxy':core,'complete_group_resolution':complete,'core_and_resolvable':core and complete,'point_heights_m_by_role':{q['role']:q['height_m'] for q in pts},'point_coarse_heights_m_by_role':{q['role']:q['coarse_height_m'] for q in pts}}
  groups.append(v);table.append({'terrain':name,'group':group,**ng,**{'coarse_'+k:v for k,v in cg.items()},'native_core_proxy':core,'complete_group_resolution':complete,'core_and_resolvable':core and complete})
 out[name]={'native_sha':hasharr(h),'points':points,'groups':groups,'native_core_groups':sum(q['native_core_proxy'] for q in groups),'native_core_and_resolvable_groups':sum(q['core_and_resolvable'] for q in groups)}
print('D/E native core and resolved',[{k:v[k] for k in ['native_core_groups','native_core_and_resolvable_groups']} for v in out.values()])
for dd,ee in zip(out['D']['groups'],out['E']['groups']):
 assert dd['group']==ee['group'];print(dd['group'],dd['point_heights_m_by_role'],'->',ee['point_heights_m_by_role'],dd['native_role_checks'],'->',ee['native_role_checks'])
out['scope']='Same fixed 36 native IDs, coarse IDs, ocean/land/territory unchanged, no climate values read. Native geography proxy and coarse resolvability separate; height correction alone does not relocate coast or change source resolution.'
(o/'geometry-D-E.json').write_text(json.dumps(out,indent=2)+'\n')
with (o/'geometry-D-E.csv').open('w',encoding='utf-8-sig',newline='') as f:
 q=csv.DictWriter(f,fieldnames=list(table[0]));q.writeheader();q.writerows(table)
