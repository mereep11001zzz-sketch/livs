from pathlib import Path
import sys,json,struct,math
import numpy as np
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'w141-asset'))
import verify as r2
import r1
def req(c,m):
 if not c:raise ValueError(m)
def pairs(items):
 d={}
 for k,v in items:
  req(k not in d,'duplicate JSON key: '+k);d[k]=v
 return d
def fp(s):
 x=float(s);req(math.isfinite(x),'nonfinite JSON number');return x
def invalid(s):raise ValueError('nonfinite JSON constant '+s)
def parse(raw):return json.loads(raw,object_pairs_hook=pairs,parse_float=fp,parse_constant=invalid)
def obj(x,allowed,required=()):
 req(type(x)==dict,'expected object')
 req(set(required)<=set(x) and set(x)<=set(allowed),'unknown or missing fields: '+str(set(x)-set(allowed))+' / '+str(set(required)-set(x)))
def arr(x,n=None):
 req(type(x)==list and (n is None or len(x)==n),'bad array shape')
def ix(x,n):req(type(x)==int and 0<=x<n,'index out of range/type')
def number(x):
 req(type(x) in (int,float) and math.isfinite(x),'not finite number')
 return x
def vector(x,n):
 arr(x,n);return [number(v) for v in x]
def nonnegative(x):req(type(x)==int and x>=0,'nonnegative integer required')
def preflight(path,truth):
 path=Path(path)
 if path.suffix=='.glb':
  b=path.read_bytes();req(len(b)>=20,'GLB truncated');n,k=struct.unpack_from('<II',b,12);req(k==0x4e4f534a and n%4==0 and 20+n<=len(b),'GLB JSON bounds');j=parse(b[20:20+n])
 else:j=parse(path.read_bytes())
 parse(Path(truth).read_bytes())
 # Existing binary parser independently enforces header/chunk/range/URI.
 jd,bufs=r1.load(path);req(j==jd,'strict and base parse disagree')
 top='asset scene scenes nodes materials meshes accessors bufferViews buffers'.split()
 obj(j,top,top);obj(j['asset'],['generator','version'],['version']);req(j['asset']['version']=='2.0','version')
 for k in top[2:]:
  arr(j[k]);req(len(j[k])>0,'empty '+k)
 req(len(j['scenes'])==1 and type(j['scene'])==int and j['scene']==0,'only scene zero permitted')
 s=j['scenes'][0];obj(s,['name','nodes'],['nodes']);arr(s['nodes']);req(len(s['nodes'])>0,'empty roots')
 for i in s['nodes']:ix(i,len(j['nodes']))
 usedmesh=set()
 for n in j['nodes']:
  obj(n,['name','extras','mesh','children','translation','rotation','scale','matrix'],['name','extras'])
  e=n['extras'];obj(e,['assetId','unit','mirrorIntent'],['assetId','unit','mirrorIntent']);req(type(e['assetId'])==str and n['name']==e['assetId'] and e['unit']=='m' and type(e['mirrorIntent'])==int and e['mirrorIntent'] in [0,1],'node metadata')
  if 'mesh' in n:ix(n['mesh'],len(j['meshes']));usedmesh.add(n['mesh'])
  if 'children' in n:
   arr(n['children'])
   for c in n['children']:ix(c,len(j['nodes']))
  for k,m in [('translation',3),('rotation',4),('scale',3),('matrix',16)]:
   if k in n:vector(n[k],m)
 req(usedmesh==set(range(len(j['meshes']))),'unused mesh')
 usedmat=set();uses={}
 for mesh in j['meshes']:
  obj(mesh,['name','primitives'],['name','primitives']);arr(mesh['primitives']);req(len(mesh['primitives'])>0,'empty primitives')
  for p in mesh['primitives']:
   obj(p,['attributes','indices','material','mode'],['attributes','indices','material'])
   req(type(p.get('mode',4))==int and p.get('mode',4)==4,'triangle mode')
   ix(p['material'],len(j['materials']));usedmat.add(p['material'])
   obj(p['attributes'],['POSITION','NORMAL'],['POSITION','NORMAL'])
   for role,i in [*p['attributes'].items(),('INDEX',p['indices'])]:
    ix(i,len(j['accessors']));req(i not in uses or uses[i]==role,'accessor role conflict');uses[i]=role
 req(usedmat==set(range(len(j['materials']))),'unused material')
 req(set(uses)==set(range(len(j['accessors']))),'unused accessor')
 for m in j['materials']:
  obj(m,['name','pbrMetallicRoughness','doubleSided','alphaMode','emissiveFactor'],['name','pbrMetallicRoughness','doubleSided'])
  req(m['doubleSided'] is True,'material sidedness policy mismatch')
  req(m.get('alphaMode','OPAQUE')=='OPAQUE','non-opaque alpha')
  req(vector(m.get('emissiveFactor',[0,0,0]),3)==[0,0,0],'nonzero emission')
  p=m['pbrMetallicRoughness'];obj(p,['baseColorFactor','metallicFactor','roughnessFactor'])
  col=vector(p.get('baseColorFactor',[1,1,1,1]),4)
  req(all(0<=v<=1 for v in col) and col[3]==1,'color bounds/alpha')
  req(all(0<=number(p.get(k,1))<=1 for k in ('metallicFactor','roughnessFactor')),'PBR bounds')
 usedviews=set()
 for i,a in enumerate(j['accessors']):
  obj(a,['bufferView','componentType','count','type','min','max','byteOffset'],['bufferView','componentType','count','type'])
  ix(a['bufferView'],len(j['bufferViews']));usedviews.add(a['bufferView']);role=uses[i]
  req(type(a['count'])==int and a['count']>0 and type(a['componentType'])==int,'accessor count/component')
  req((role=='INDEX' and a['type']=='SCALAR' and a['componentType'] in (5121,5123,5125)) or (role!='INDEX' and a['type']=='VEC3' and a['componentType']==5126),'accessor role type')
  if role=='POSITION':req('min' in a and 'max' in a,'position bounds required')
  req(('min' in a)==('max' in a),'paired bounds')
  if 'min' in a:
   low=vector(a['min'],1 if role=='INDEX' else 3);high=vector(a['max'],len(low));req(all(x<=y for x,y in zip(low,high)),'bounds order')
  nonnegative(a.get('byteOffset',0));r1.read_accessor(j,bufs,i)
 req(usedviews==set(range(len(j['bufferViews']))),'unused bufferView')
 usedbuffers=set()
 for v in j['bufferViews']:
  obj(v,['buffer','byteLength','byteOffset','byteStride','target'],['buffer','byteLength'])
  ix(v['buffer'],len(j['buffers']));usedbuffers.add(v['buffer'])
  for k in ('byteLength','byteOffset','byteStride'):
   if k in v:nonnegative(v[k])
  if 'target' in v:req(type(v['target'])==int and v['target'] in (34962,34963),'buffer target')
 req(usedbuffers==set(range(len(j['buffers']))),'unused buffer')
 for b in j['buffers']:
  obj(b,['byteLength','uri'],['byteLength']);nonnegative(b['byteLength'])
 return {'strict_preflight':True,'r2':r2.verify(path,truth)}
if __name__=='__main__':
 try:print(json.dumps(preflight(sys.argv[1],sys.argv[2]),indent=2))
 except Exception as e:print(json.dumps({'strict_preflight':False,'reason':str(e)}));sys.exit(1)
