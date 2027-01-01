"""R07 independently prepared fixture registry input from R05 GLB/R06 C++ bound results."""
from pathlib import Path
from decimal import Decimal as D,ROUND_FLOOR,ROUND_CEILING
import json,csv,hashlib,math
P=Path(__file__).resolve().parent;R5=P.parents[1]/'parallel-r05';R6=P.parents[1]/'parallel-r06'
J=lambda p:json.loads(p.read_text());H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
M5={r['path']:r for r in J(R5/'PUBLICATION-MANIFEST.json')['files']};M6={r['path']:r for r in J(R6/'PUBLICATION-MANIFEST.json')['files']}
src=R5/'root/SCENE-INPUT.json';assert H(src)==M5['root/SCENE-INPUT.json']['sha256']
meta=R6/'root/ENGINE-HANDOFF.json';assert H(meta)==M6['root/ENGINE-HANDOFF.json']['sha256']
scene=J(src);inp=J(meta);results=[];checks=[]
def ck(n,g,e):checks.append(dict(name=n,observed=g,expected=e,passed=g==e));assert g==e,n
def mm(d):return D(str(d))*1000
def floor(v):return int(v.to_integral_value(rounding=ROUND_FLOOR))
def ceil(v):return int(v.to_integral_value(rounding=ROUND_CEILING))
def near(v):return int(v.to_integral_value())
for v in scene['variants']:
 name=v['variant_id'];p=R5/'root'/v['file'];ck(name+' frozen glb',H(p),M5['root/'+v['file']]['sha256'])
 q=R6/'root'/(name+'-native-bounds.tsv');ck(name+' native source bounds exact',H(q),M6['root/'+q.name]['sha256'])
 t={r['node']:r for r in csv.DictReader(q.open(),delimiter='\t')}
 h=next(z for z in inp['layouts'] if z['layout']==name)
 ck(name+' handoff ID set',sorted(t),sorted(h['part_ids']))
 o=[mm(x) for x in v['world_origin_XYZ_m']];origin=[near(x) for x in o]
 ck(name+' exact mm origin',all(abs(x-D(y))<D('.000001') for x,y in zip(o,origin)),True)
 b=[mm(x) for x in v['room_bbox_xz']]
 room=[ceil(b[0]-o[0]),ceil(b[1]-o[2]),floor(b[2]-o[0]),floor(b[3]-o[2])]
 rows=[]
 for r in v['parts']:
  id=r['id'];actual=t[id];a=[mm(D(actual[k])) for k in ('x0','y0','z0','x1','y1','z1')]
  exact=[mm(z)-o[i%3] for i,z in enumerate(r['world_box'])]
  ck(id+' source transform diff below .01mm',max(abs(x-y) for x,y in zip(a,exact))<D('.01'),True)
  # 1um pad above observed float uncertainty, then conservative integer bounds; floor mesh min may be -1mm.
  hull=[min(a[i],exact[i])-D('.001') for i in range(3)]+[max(a[i],exact[i])+D('.001') for i in range(3,6)]
  bmm=[floor(x) for x in hull[:3]]+[ceil(x) for x in hull[3:]]
  ck(id+' hull contains authored and loaded positions',all(D(bmm[i])<=min(a[i],exact[i]) and D(bmm[i+3])>=max(a[i+3],exact[i+3]) for i in range(3)),True)
  ck(id+' finite positive bounds',all(bmm[i]<bmm[i+3] for i in range(3)),True)
  delta=[str(min(a[i],exact[i])-bmm[i]) for i in range(3)]+[str(bmm[i]-max(a[i],exact[i])) for i in range(3,6)]
  ck(id+' expansion no more than 1.001mm',all(D(x)<=D('1.001') for x in delta),True)
  rows.append({'id':id,'entity':r['entity'],'part_id':r['part_id'],'nominal_local_mm':[str(x) for x in exact],'native_local_mm':[str(x) for x in a],'conservative_box_mm':bmm,'rounding_pad_mm':delta})
 ck(name+' parts',len(rows),33)
 results.append({'layout':name,'glb_sha256':H(p),'world_origin_mm':origin,'room_local_xz_bounds_mm':room,'parts':rows,'seats':v['seat_groups'],'registration_authorized':False,'scope':'candidate only; mm conservative bounds, original GLB remains rendering truth'})
out={'schema':'LIVS-R07-STATIC-REGISTRY-INPUT/1','source_R05':H(src),'source_R06':H(meta),'variants':results,'checks':checks,'passed':len(checks),'failed':0,'actual_gameplay':False,'production_authorization':False}
(P/'FIXTURE-REGISTRY-INPUT.json').write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n')
print('fixture input',len(checks),'checks',[(r['layout'],r['room_local_xz_bounds_mm'],r['world_origin_mm']) for r in results])
