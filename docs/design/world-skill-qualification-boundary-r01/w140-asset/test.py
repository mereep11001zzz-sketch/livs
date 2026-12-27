import sys,struct,json,hashlib,copy,shutil
from pathlib import Path
import numpy as np
import verify
P=Path(__file__).resolve().parent;R=P/'fixtures';N=P/'negative';N.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
results=[]
for f in ['A','B','H','A-repeat']:
 for ext in ['glb','gltf']:
  r=verify.verify(R/f/('asset.'+ext),R/f/'source-truth.json');r['fixture']=f;results.append(r)
# Independent perturbed-file tests (actual malformed export copies, not only unit assertions)
j,bins=verify.load(R/'A/asset.glb');raw=bytes(bins[0]);truth=R/'A/source-truth.json'
def pack(j,b):
 z=json.dumps(j,separators=(',',':')).encode();z+=b' '*((-len(z))%4);b+=b'\x00'*((-len(b))%4)
 body=struct.pack('<II',len(z),0x4e4f534a)+z+struct.pack('<II',len(b),0x004e4942)+b
 return struct.pack('<4sII',b'glTF',2,len(body)+12)+body
def loc_for(j,i):
 a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];return v.get('byteOffset',0)+a.get('byteOffset',0),a
def mutate(name,fn):
 x=copy.deepcopy(j);b=bytearray(raw);fn(x,b);p=N/(name+'.glb');p.write_bytes(pack(x,bytes(b)));return p
def badidx(x,b):
 i=x['meshes'][0]['primitives'][0]['indices'];p,a=loc_for(x,i);struct.pack_into('<H',b,p,65535)
def reverse(x,b):
 i=x['meshes'][0]['primitives'][0]['indices'];p,a=loc_for(x,i);v=struct.unpack_from('<HH',b,p);struct.pack_into('<HH',b,p,v[1],v[0])
def badpos(x,b):
 i=x['meshes'][0]['primitives'][0]['attributes']['POSITION'];p,a=loc_for(x,i);v=struct.unpack_from('<f',b,p)[0];struct.pack_into('<f',b,p,v+.04)
 # recalc declared min/max so geometry matching rather than stale bound detection catches alteration
 arr,_=load_mem(x,b,i);a['min']=arr.min(0).tolist();a['max']=arr.max(0).tolist()
def load_mem(x,b,i):
 a=x['accessors'][i];v=x['bufferViews'][a['bufferView']];p=v.get('byteOffset',0)+a.get('byteOffset',0)
 return np.ndarray((a['count'],3),dtype='<f4',buffer=b,offset=p,strides=(v.get('byteStride',12),4)),a
def change_axis(x,b):x['nodes'][-1]['translation'][1],x['nodes'][-1]['translation'][2]=x['nodes'][-1]['translation'][2],x['nodes'][-1]['translation'][1]
def change_material(x,b):x['materials'][0]['pbrMetallicRoughness']['roughnessFactor']=.02
def change_mat_assignment(x,b):x['meshes'][0]['primitives'][0]['material']=2
def change_id(x,b):x['nodes'][0]['extras']['livs_id']=x['nodes'][1]['extras']['livs_id']
def change_unit(x,b):x['nodes'][0]['extras']['livs_unit']='cm'
def change_scale(x,b):x['nodes'][0]['scale'][0]*=100
def bad_accessor(x,b):x['accessors'][0]['count']+=10000
def bad_hierarchy(x,b):x['nodes'][-1]['children'].append(x['nodes'][-1]['children'][0])
def negative_index(x,b):x['meshes'][0]['primitives'][0]['material']=-1
def bad_uv(x,b):
 i=x['meshes'][0]['primitives'][0]['attributes']['TEXCOORD_0'];p,a=loc_for(x,i);v=struct.unpack_from('<f',b,p)[0];struct.pack_into('<f',b,p,v+.12)
bad=[mutate(n,f) for n,f in [('bad-index',badidx),('reversed-winding',reverse),('vertex-offset-valid-bounds',badpos),('axis-swapped',change_axis),('material-property',change_material),('material-assignment',change_mat_assignment),('duplicate-id',change_id),('wrong-unit',change_unit),('scaled-centimeters',change_scale),('accessor-overrun',bad_accessor),('shared-child',bad_hierarchy),('negative-material-index',negative_index),('UV-offset',bad_uv)]]
p=N/'truncated.glb';p.write_bytes((R/'A/asset.glb').read_bytes()[:-7]);bad.append(p)
p=N/'unsafe-uri.gltf';x=copy.deepcopy(j);x['buffers'][0]['uri']='../asset.bin';p.write_text(json.dumps(x));bad.append(p)
neg=[]
for p in bad:
 try:verify.verify(p,truth);reason='NOT REJECTED'
 except (verify.Reject,ValueError,KeyError,IndexError,TypeError,OverflowError,struct.error) as e:reason=str(e)
 neg.append(dict(file=p.name,rejected=reason!='NOT REJECTED',reason=reason,sha256=sha(p)))
reg=[dict(file=n,shaA=sha(R/'A'/n),shaRepeat=sha(R/'A-repeat'/n),byte_equal=(R/'A'/n).read_bytes()==(R/'A-repeat'/n).read_bytes()) for n in ['asset.glb','asset.gltf','asset.bin','source-truth.json']]
valid=all(z['pass_'] for z in results) and all(z['rejected'] for z in neg) and all(z['byte_equal'] for z in reg)
out=dict(qualification_scope='restricted static subset R1 candidate; R0 normal fixture rejected; no Blender-independent actual game/engine proof',all_pass=valid,positive=results,negative=neg,deterministic_regression=reg,formal_skill_adopted=False,actual_game_proof=False)
(P/'result.json').write_text(json.dumps(out,indent=2))
print('positive',len(results),'negative',len(neg),'rejected',sum(x['rejected'] for x in neg),'regression',len(reg),'all pass',valid)
for x in neg:print(x['file'],x['reason'])
assert valid
