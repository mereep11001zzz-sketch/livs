"""Independent input contract over existing C++ loader's actual geometry; candidate path clearance."""
from pathlib import Path
import json,csv,hashlib,math,struct,subprocess
import numpy as np
from PIL import Image,ImageDraw
P=Path(__file__).resolve().parent;R=P.parents[1]/'parallel-r05'
J=lambda p:json.loads(p.read_text()); H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
S=J(R/'root/SCENE-INPUT.json'); M={r['path']:r for r in J(R/'PUBLICATION-MANIFEST.json')['files']}
assert M['root/SCENE-INPUT.json']['sha256']==H(R/'root/SCENE-INPUT.json')
checks=[];res=[]
def ck(n,g,e):
 if isinstance(g,np.generic):g=g.item()
 if isinstance(e,np.generic):e=e.item()
 checks.append({'name':n,'observed':g,'expected':e,'passed':bool(g==e)});assert g==e,n
def encode(g,b):
 a=json.dumps(g,separators=(',',':')).encode();a+=b' '*((-len(a))%4);b+=b'\0'*((-len(b))%4)
 return struct.pack('<4sII',b'glTF',2,12+8+len(a)+8+len(b))+struct.pack('<I4s',len(a),b'JSON')+a+struct.pack('<I4s',len(b),b'BIN\0')+b
def decode(b):
 a,typ=struct.unpack_from('<I4s',b,12);assert typ==b'JSON'
 return json.loads(b[20:20+a]),b[28+a:]
def raw(table):return list(csv.DictReader(table.open(),delimiter='\t'))
def validate(table,expected):
 a=raw(table); by={q['node']:q for q in a}
 if len(by)!=len(a) or set(by)!={q['id'] for q in expected['parts']}:return False,None,[]
 o=np.array(expected['world_origin_XYZ_m']); bounds=[];maxerr=0.
 for p in expected['parts']:
  r=by[p['id']]; b=np.array([float(r[k]) for k in ('x0','y0','z0','x1','y1','z1')])+np.r_[o,o]
  d=float(np.max(abs(b-np.array(p['world_box']))));maxerr=max(maxerr,d)
  if d>=1e-5 or int(r['triangles'])!=12:return False,maxerr,bounds
  bounds.append((p['id'],b.tolist()))
 return True,maxerr,bounds
def point_rect(p,b):
 x,z=p;return math.hypot(max(b[0]-x,0,x-b[3]),max(b[2]-z,0,z-b[5]))
def point_seg(p,a,b):
 d=b-a;u=np.dot(p-a,d)/np.dot(d,d) if np.dot(d,d)>0 else 0
 q=a+np.clip(u,0,1)*d;return float(np.linalg.norm(p-q))
def seg_rect(a,b,q):
 # segment–closed rectangle intersection by parametric slab; then endpoint/corner minimum.
 lo,hi=0.,1.
 for i,axis in enumerate([0,2]):
  v=b[i]-a[i];mn,mx=q[axis],q[axis+3]
  if abs(v)<1e-15:
   if not mn<=a[i]<=mx:lo,hi=1.,0.;break
  else:
   aa,bb=sorted([(mn-a[i])/v,(mx-a[i])/v]);lo=max(lo,aa);hi=min(hi,bb)
 if lo<=hi:return 0.
 return min(point_rect(a,q),point_rect(b,q),*(point_seg(np.array([x,z]),a,b) for x in (q[0],q[3]) for z in (q[2],q[5])))
# Known independent slab controls.
ck('slab crossing',seg_rect(np.array([-1.,0]),np.array([2.,0]),[0,0,-1,1,1,1]),0.)
ck('parallel disjoint',seg_rect(np.array([-1.,2]),np.array([2.,2]),[0,0,-1,1,1,1]),1.)
for v in S['variants']:
 name=v['variant_id'];file=R/'root'/v['file'];ck(name+' GLB exact',H(file),M['root/'+v['file']]['sha256'])
 valid,err,boxes=validate(P/(name+'-native-bounds.tsv'),v);ck(name+' native pose meshes exact identity and 10um bounds',valid,True)
 im=Image.open(P/(name+'-native.ppm')).convert('RGB');p=np.asarray(im)
 ck(name+' actual software pixel count',len(np.unique(p.reshape(-1,3),axis=0))>5,True)
 im.save(P/(name+'-native.png'))
 routes=[]
 for route in v['routes']:
  pts=np.array(route['path_xz_m']);rad=route['width_m']/2
  lengths=np.linalg.norm(np.diff(pts,axis=0),axis=1)
  ck(name+' path length '+route['seat_id'],abs(lengths.sum()-route['length_m'])<.001,True)
  # Explicitly distinguish point and conservative full-height disk. No actual swept body.
  hits=[];best=1e9
  for id,b in boxes:
   if b[4]<=0 or b[1]>=1.65:continue
   val=min(seg_rect(a,z,b) for a,z in zip(pts[:-1],pts[1:]))
   best=min(best,val)
   if val<rad:hits.append({'id':id,'distance_m':val})
  routes.append({'seat_id':route['seat_id'],'radius_m':rad,'minimum_part_clearance_m':best,'point_clear':bool(best>0),'disk_clear':bool(best>=rad),'clearance_margin_m':float(best-rad),'classification':'ROBUST_CLEAR' if best-rad>1e-5 else ('ROBUST_OVERLAP' if best-rad< -1e-5 else 'BOUNDARY_UNRESOLVED'),'intersecting_parts':hits,'actual_path_executed':False})
 # Matched changed-asset controls. Original C++ loader is not expected to authenticate shape.
 g,b=decode(file.read_bytes())
 for mode in ['scale','duplicate_name','invalid_header']:
  h=json.loads(json.dumps(g));node=next(n for n in h['nodes'] if 'mesh' in n)
  if mode=='scale':node['scale'][0]*=2
  if mode=='duplicate_name':node['name']=next(n['name'] for n in h['nodes'] if 'mesh' in n and n['name']!=node['name'])
  rawglb=encode(h,b) if mode!='invalid_header' else b'not glb'
  q=P/'negative';q.mkdir(exist_ok=True);glb=q/(name+'-'+mode+'.glb');glb.write_bytes(rawglb)
  tbl=q/(name+'-'+mode+'.tsv');ppm=q/(name+'-'+mode+'.ppm')
  cp=subprocess.run([str(P/'build-engine/fixture_headless'),str(glb),str(tbl),str(ppm)],capture_output=True,text=True)
  if mode=='invalid_header':ck(name+' native rejects corrupt bytes',cp.returncode!=0,True)
  else:
   ck(name+' loader alone accepts structurally valid '+mode,cp.returncode,0)
   ok,_,_=validate(tbl,v);ck(name+' manifest rejects '+mode,ok,False)
  # retain matched negative asset and stdout/stderr, avoid duplicate large preview outputs.
  (q/(name+'-'+mode+'.log')).write_text(cp.stdout+cp.stderr+str(cp.returncode)+'\n')
  if ppm.exists():ppm.unlink()
 res.append({'variant':name,'parts':len(boxes),'max_bounds_error_m':err,'render_file':name+'-native.png','routes':routes,'actual_engine_loader':True,'static_preview_adapter':True,'full_gameplay':False,'world_origin_XYZ_m':v['world_origin_XYZ_m']})
out={'scope':'actual frozen engine GLB loader and pose, separate adapted render entry, synthetic radius route diagnostic. Native actor API not a furniture runtime. No gameplay or product acceptance.','rows':res,'checks':checks,'passed':len(checks),'failed':0,'actual_body_actions':0,'production_authorization':False}
(P/'NATIVE-FIXTURE-RESULTS.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print('native fixture',len(checks),'checks',[(r['variant'],r['max_bounds_error_m'],[(z['seat_id'],z['disk_clear'],z['minimum_part_clearance_m']) for z in r['routes']]) for r in res])
