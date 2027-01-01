"""Independent GLB 2.0 fixture-envelope exporter; no structural/body/production claims."""
import json,struct,hashlib,math,copy
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent;R=P.parents[1]/'parallel-r04'
def J(p):return json.loads(p.read_text())
def H(p):return hashlib.sha256(p.read_bytes()).hexdigest()
path='representative/r01-input.json';source=R/path;manifest={x['path']:x for x in J(R/'PUBLICATION-MANIFEST.json')['files']}
assert H(source)==manifest[path]['sha256']
X=J(source)
# unit cube with CCW faces, separate face normals. glTF right-handed, Y up. 
faces=[([1,0,0],[(.5,-.5,-.5),(.5,.5,-.5),(.5,.5,.5),(.5,-.5,.5)]),([-1,0,0],[(-.5,-.5,.5),(-.5,.5,.5),(-.5,.5,-.5),(-.5,-.5,-.5)]),([0,1,0],[(-.5,.5,-.5),(-.5,.5,.5),(.5,.5,.5),(.5,.5,-.5)]),([0,-1,0],[(-.5,-.5,.5),(-.5,-.5,-.5),(.5,-.5,-.5),(.5,-.5,.5)]),([0,0,1],[(.5,-.5,.5),(.5,.5,.5),(-.5,.5,.5),(-.5,-.5,.5)]),([0,0,-1],[(-.5,-.5,-.5),(-.5,.5,-.5),(.5,.5,-.5),(.5,-.5,-.5)])]
verts=[];norm=[];idx=[]
for n,cs in faces:
 i=len(verts);verts+=cs;norm += [n]*4;idx += [i,i+1,i+2,i,i+2,i+3]
assert all(float(np.dot(np.cross(np.asarray(verts[idx[i+1]])-verts[idx[i]],np.asarray(verts[idx[i+2]])-verts[idx[i]]),norm[idx[i]]))>0 for i in range(0,len(idx),3))
v=np.asarray(verts,dtype='<f4').tobytes();n=np.asarray(norm,dtype='<f4').tobytes();ix=np.asarray(idx,dtype='<u2').tobytes();BIN=v+n+ix
materials=[{'name':'wood envelope','pbrMetallicRoughness':{'baseColorFactor':[.62,.42,.24,1],'metallicFactor':0.,'roughnessFactor':.8}},{'name':'foot support envelope','pbrMetallicRoughness':{'baseColorFactor':[.18,.42,.65,1],'metallicFactor':0.,'roughnessFactor':.8}}]
def data(var):
 origin=np.array([var['source_room_bbox_xz'][0],0,var['source_room_bbox_xz'][1]],float)
 nodes=[{'name':var['variant_id']+':root','extras':{'world_origin_XYZ_m':origin.tolist(),'variant':var['variant_id'],'scope':'diagnostic-only'},'children':[]}]
 ledger=[]
 def group(id,role):
  i=len(nodes);nodes.append({'name':id,'children':[],'extras':{'entity_id':id,'role':role,'variant':var['variant_id']}});nodes[0]['children'].append(i);return i
 def part(parent,id,part_id,box,role,mat):
  b=np.asarray(box,float).reshape(2,3);size=b[1]-b[0];ctr=b.mean(0)-origin
  assert min(size)>0
  name=f'{id}/{part_id}';i=len(nodes)
  nodes.append({'name':name,'mesh':mat,'translation':ctr.tolist(),'scale':size.tolist(),'extras':{'entity_id':id,'part_id':part_id,'role':role,'variant':var['variant_id'],'actual_structural_strength_verified':False}})
  nodes[parent]['children'].append(i);ledger.append({'id':name,'world_box':b.flatten().tolist(),'node':i,'entity':id,'part_id':part_id,'role':role})
 table=group(var['table_entity_id'],'table')
 for a in var['table_parts']:part(table,var['table_entity_id'],a['part_id'],a['world_box_XYZ_m'],'fixture_part',0)
 for seat in var['seats']:
  id=seat['entity_id'];s=group(id,'seat')
  for a in seat['world_parts']:part(s,id,a['part_id'],a['world_box_XYZ_m'],'fixture_part',0)
  if seat['footrest_box_XYZ_m']:
   # Existing independent footprint, explicit diagnostic ID distinct from chair.
   fid=seat['seat_id']+':footrest-envelope:diagnostic'
   f=group(fid,'separate_foot_support')
   part(f,fid,'box',seat['footrest_box_XYZ_m'],'fixed_footrest',1)
 gltf={'asset':{'version':'2.0','generator':'LIVS R05 candidate envelope exporter'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':nodes,'meshes':[{'primitives':[{'attributes':{'POSITION':0,'NORMAL':1},'indices':2,'material':i}]} for i in range(2)],'materials':materials,'buffers':[{'byteLength':len(BIN)}],'bufferViews':[{'buffer':0,'byteOffset':0,'byteLength':len(v),'target':34962},{'buffer':0,'byteOffset':len(v),'byteLength':len(n),'target':34962},{'buffer':0,'byteOffset':len(v)+len(n),'byteLength':len(ix),'target':34963}],'accessors':[{'bufferView':0,'componentType':5126,'count':len(verts),'type':'VEC3','min':[-.5,-.5,-.5],'max':[.5,.5,.5]},{'bufferView':1,'componentType':5126,'count':len(norm),'type':'VEC3'},{'bufferView':2,'componentType':5123,'count':len(idx),'type':'SCALAR','min':[0],'max':[23]}],'extras':{'production_authorization':False,'coordinate_system':'metre, right-handed, Y up; room origin stored in root extras','source_sha256':H(source)}}
 return gltf,ledger,origin
def encode(g,b):
 j=json.dumps(g,ensure_ascii=False,separators=(',',':')).encode();j+=b' '*((-len(j))%4);b+=b'\0'*((-len(b))%4)
 return struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(b))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(b),b'BIN\0')+b
def decode(b):
 magic,ver,ln=struct.unpack_from('<4sII',b);assert magic==b'glTF' and ver==2 and ln==len(b)
 a,typ=struct.unpack_from('<I4s',b,12);assert typ==b'JSON' and a%4==0
 g=json.loads(b[20:20+a]);d,typ=struct.unpack_from('<I4s',b,20+a);assert typ==b'BIN\0' and d%4==0 and 28+a+d==len(b)
 return g,b[28+a:]
def validate(buf,ledger,origin,var):
 g,b=decode(buf)
 assert g['asset']['version']=='2.0' and g['extras']['production_authorization'] is False
 assert g['extras']['source_sha256']==H(source)
 assert len(b)==g['buffers'][0]['byteLength']
 nd=g['nodes'];assert nd[0]['extras']['world_origin_XYZ_m']==origin.tolist()
 node_ids=[n['name'] for n in nd];assert len(node_ids)==len(set(node_ids))
 assert g['scenes'][0]['nodes']==[0]
 for p in nd:
  if 'extras' in p and 'variant' in p['extras']:assert p['extras']['variant']==var['variant_id']
 # Independently read accessor binary rather than trust declared min/max.
 vv=g['bufferViews'][0];pos=np.frombuffer(b,dtype='<f4',count=g['accessors'][0]['count']*3,offset=vv['byteOffset']).reshape(-1,3)
 vi=g['bufferViews'][2];ind=np.frombuffer(b,dtype='<u2',count=g['accessors'][2]['count'],offset=vi['byteOffset']);assert len(ind)%3==0 and max(ind)<len(pos)
 assert (pos.min(0)==-.5).all() and (pos.max(0)==.5).all()
 leaves=[q for q in nd if 'mesh' in q];assert len(leaves)==len(ledger)
 err=0;meshids=set()
 for r in ledger:
  q=nd[r['node']];assert q['name']==r['id'] and q['extras']['part_id']==r['part_id'] and q['extras']['entity_id']==r['entity']
  # GlTF node TRS values loaded float32 representative precision, origin reconstructed in float64.
  xyz=pos.astype(float)*np.asarray(q['scale'],dtype=np.float32)+np.asarray(q['translation'],dtype=np.float32)+origin
  got=np.r_[xyz.min(0),xyz.max(0)];err=max(err,float(np.max(abs(got-np.asarray(r['world_box'])))))
  assert np.max(abs(got-np.asarray(r['world_box'])))<1e-5
  meshids.add(q['mesh'])
 assert meshids=={0,1}
 return err
rows=[];tests=[]
def ck(n,actual,expected):tests.append(dict(name=n,observed=actual,expected=expected,passed=actual==expected));assert actual==expected,n
for var in X['variants']:
 g,ledger,o=data(var);fname=var['variant_id']+'.glb';buf=encode(g,BIN);(P/fname).write_bytes(buf)
 e=validate(buf,ledger,o,var);ck(var['variant_id']+' validate independent binary',e<1e-5,True)
 for k,mut in [('scale',lambda a:a['nodes'][ledger[0]['node']]['scale'].__setitem__(0,10)),('identity',lambda a:a['nodes'][ledger[0]['node']].__setitem__('name',a['nodes'][ledger[1]['node']]['name'])),('wrong variant',lambda a:a['nodes'][ledger[0]['node']]['extras'].__setitem__('variant','other')),('production',lambda a:a['extras'].__setitem__('production_authorization',True))]:
  h=copy.deepcopy(g);mut(h)
  try:validate(encode(h,BIN),ledger,o,var);bad=False
  except AssertionError:bad=True
  ck(var['variant_id']+' negative '+k,bad,True)
 rows.append({'variant_id':var['variant_id'],'file':fname,'sha256':H(P/fname),'world_origin_XYZ_m':o.tolist(),'part_count':len(ledger),'loaded_bbox_error_m':e,'parts':ledger,'room_bbox_xz':var['source_room_bbox_xz'],'seat_groups':[{'seat_id':r['seat_id'],'entity_id':r['entity_id'],'actor':r['reference_actor'],'profile':r['hypothetical_profile_id']} for r in var['seats']],'routes':var['routes'],'actual_body_pose_verified':False,'actual_structural_strength_verified':False,'actual_rendered_engine':False})
out={'scope':'original furniture envelopes separated into two GLB variants; no actual body/structural fidelity, actual engine import or product adoption','source_path':path,'source_sha256':H(source),'quarter_clock_budget_s':115.625,'variants':rows,'tests':tests,'passed':len(tests),'failed':0,'production_authorization':False}
(P/'SCENE-INPUT.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print([(r['variant_id'],r['part_count'],r['loaded_bbox_error_m']) for r in rows],len(tests),'pass')
