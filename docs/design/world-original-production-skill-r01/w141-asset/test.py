import hashlib,json,copy,struct
from pathlib import Path
import numpy as np
import r1,verify
P=Path(__file__).parent
old=P.parent/'recovered/w140/docs/design/world-skill-qualification-boundary-r01/w140-asset'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(P/'r1.py')==sha(old/'verify.py') and sha(P/'gates.json')==sha(old/'gates.json')
reg=[]
for c in ('A','B','H','A-repeat'):
 for e in ('glb','gltf'):
  p=old/'fixtures'/c/('asset.'+e);r=r1.verify(p,p.parent/'source-truth.json');reg.append({'case':c,'ext':e,'pass':r['pass_'],'sha':sha(p)})
for p in sorted((old/'negative').iterdir()):
 try:r1.verify(p,old/'fixtures/A/source-truth.json');reason='NOT REJECTED'
 except Exception as e:reason=str(e)
 reg.append({'case':p.name,'pass':reason!='NOT REJECTED','reason':reason,'sha':sha(p)})
assert all(r['pass'] for r in reg)
pos=[]
for c in ('M','H','FX01'):
 for e in ('glb','gltf'):
  p=P/c/('asset.'+e);pos.append(verify.verify(p,p.parent/'source-truth.json'))
N=P/'negative';N.mkdir(exist_ok=True)
j,bs=r1.load(P/'M/asset.glb');raw=bs[0]
def pack(x,b):
 z=json.dumps(x,separators=(',',':')).encode();z+=b' '*((-len(z))%4);b+=b'\0'*((-len(b))%4);body=struct.pack('<II',len(z),0x4e4f534a)+z+struct.pack('<II',len(b),0x004e4942)+b
 return struct.pack('<4sII',b'glTF',2,len(body)+12)+body
def loc(x,i):
 a=x['accessors'][i];v=x['bufferViews'][a['bufferView']];return a,v.get('byteOffset',0)+a.get('byteOffset',0)
def node(x,id):return next(n for n in x['nodes'] if n['extras']['assetId']==id)
def mutate(name,fn):
 x=copy.deepcopy(j);b=bytearray(raw);fn(x,b);p=N/(name+'.glb');p.write_bytes(pack(x,bytes(b)));return p
def reverse(x,b):
 a,p=loc(x,x['meshes'][0]['primitives'][0]['indices']);fmt={5123:'H',5125:'I',5121:'B'}[a['componentType']];v=struct.unpack_from('<'+fmt*2,b,p);struct.pack_into('<'+fmt*2,b,p,v[1],v[0])
def index(x,b):
 a,p=loc(x,x['meshes'][0]['primitives'][0]['indices']);fmt={5123:'H',5125:'I',5121:'B'}[a['componentType']];struct.pack_into('<'+fmt,b,p,255 if fmt=='B' else 65535)
def norm(x,b):
 i=x['meshes'][0]['primitives'][0]['attributes']['NORMAL'];a,p=loc(x,i);v=struct.unpack_from('<fff',b,p);struct.pack_into('<fff',b,p,*[-q for q in v])
def reflection(x,b):node(x,'M-child')['scale'][0]*=-1
def axis(x,b):
 n=node(x,'M-root');n['translation'][1],n['translation'][2]=n['translation'][2],n['translation'][1]
cases=[('accidental-reflection',reflection),('unauthorized-mirror',lambda x,b:node(x,'M-root')['extras'].__setitem__('mirrorIntent',0)),('wrong-unit',lambda x,b:node(x,'M-root')['extras'].__setitem__('unit','cm')),('wrong-axis',axis),('wrong-winding',reverse),('wrong-normal',norm),('bad-index',index),('wrong-id',lambda x,b:node(x,'M-root')['extras'].__setitem__('assetId','fake')),('zero-scale',lambda x,b:node(x,'M-child')['scale'].__setitem__(0,0)),('negative-material',lambda x,b:x['meshes'][0]['primitives'][0].__setitem__('material',-1))]
files=[mutate(n,f) for n,f in cases]
tr=N/'truncated.glb';tr.write_bytes((P/'M/asset.glb').read_bytes()[:-3]);files.append(tr)
negative=[]
for f in files:
 try:verify.verify(f,P/'M/source-truth.json');reason='NOT REJECTED'
 except Exception as e:reason=str(e)
 negative.append({'case':f.name,'pass':reason!='NOT REJECTED','reason':reason})
assert all(v['pass'] for v in negative)
result={'r1_exact_unchanged_regression':reg,'r1_scope_screen':{'legal_negative':'OUT_OF_SCOPE (positive-scale contract only)','accidental_reflection':'FAIL R2 unauthorized negative transform','corrupt_input':'FAIL malformed buffer/indices'},'r2_positive':pos,'r2_negative':negative,'source_hashes':{'r1':sha(P/'r1.py'),'gates':sha(P/'gates.json'),'contract':sha(P/'contract.json')}}
(P/'result.json').write_text(json.dumps(result,indent=2))
print('R1',len(reg),'R2 positive',len(pos),'negative',len(negative));print(negative)
