from pathlib import Path
import numpy as np,struct,json,hashlib,ast
from PIL import Image,ImageDraw
P=Path(__file__).parent;A=P.parent/'w141-asset';p=A/'FX01/asset.glb';buf=p.read_bytes();sha=hashlib.sha256(buf).hexdigest()
binding=json.loads((A/'FX01-pose-binding.json').read_text());assert sha==binding['asset_sha256']
magic,ver,total=struct.unpack_from('<4sII',buf);assert magic==b'glTF' and ver==2 and total==len(buf)
jl,jt=struct.unpack_from('<II',buf,12);assert jt==0x4E4F534A;doc=json.loads(buf[20:20+jl]);bl,bt=struct.unpack_from('<II',buf,20+jl);assert bt==0x004E4942;binary=buf[28+jl:28+jl+bl]
def acc(i):
 d=doc['accessors'][i];bv=doc['bufferViews'][d['bufferView']];typ={5126:'<f4',5123:'<u2',5125:'<u4'}[d['componentType']];width={'SCALAR':1,'VEC3':3}[d['type']];sz=np.dtype(typ).itemsize;off=bv.get('byteOffset',0)+d.get('byteOffset',0);stride=bv.get('byteStride',sz*width)
 return np.ndarray((d['count'],width),dtype=typ,buffer=binary,offset=off,strides=(stride,sz)).copy()
def tmat(node):
 if 'matrix'in node:return np.array(node['matrix']).reshape(4,4).T
 x,y,z,w=np.array(node.get('rotation',[0,0,0,1]),float);q=np.array([x,y,z,w]);q/=np.linalg.norm(q);x,y,z,w=q
 R=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
 M=np.eye(4);M[:3,:3]=R@np.diag(node.get('scale',[1,1,1]));M[:3,3]=node.get('translation',[0,0,0]);return M
world={}
def walk(i,par):
 n=doc['nodes'][i];M=par@tmat(n);world[n['name']]=(n,M)
 for j in n.get('children',[]):walk(j,M)
for i in doc['scenes'][doc.get('scene',0)]['nodes']:walk(i,np.eye(4))
def state(k):
 root=world['FX01-'+k][1][:3,3];hinge=world['FX01-'+k+'-hinge'][1][:3,3]-root;latch=world['FX01-'+k+'-latch'][1][:3,3]-root
 leaf,M=world['FX01-'+k+'-leaf'];pr=doc['meshes'][leaf['mesh']]['primitives'][0];v=acc(pr['attributes']['POSITION']);f=acc(pr['indices']).reshape(-1,3).astype(int)
 v=(np.c_[v,np.ones(len(v))]@M.T)[:,:3]-root
 return v,f,hinge,latch
# Reuse W141 actual rendering function definitions, not fixtures.
tree=ast.parse((P/'fx01.py').read_text());rpath=P.parent/'recovered/w140/docs/design/world-skill-qualification-boundary-r01/w140-visual/v06/build.py';q=ast.parse(rpath.read_text());ns={'np':np,'W':256,'H':256};exec(compile(ast.Module(body=[n for n in q.body if isinstance(n,ast.FunctionDef) and n.name in ['project']],type_ignores=[]),str(rpath),'exec'),ns)
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ['camera','geom','sections']],type_ignores=[]),str(P/'fx01.py'),'exec'),ns)
A0,F0,H0,L0=state('A');A1,F1,H1,L1=state('B');rot=np.array([[0,0,1],[0,1,0],[-1,0,0]]);err=float(np.max(abs((A0-H0)@rot.T+H1-A1)))
lerr=max(float(np.max(abs(L0-H0-np.array([.95,1,0])))),float(np.max(abs(L1-H1-np.array([0,1,-.95])))))
assert err<=1e-6 and lerr<=1e-6 and np.array_equal(F0,F1)
board=Image.new('RGB',(1024,560),(24,38,50));draw=ImageDraw.Draw(board);data={}
for row,(k,v,f,h,l) in enumerate([('A',A0,F0,H0,L0),('B',A1,F1,H1,L1)]):
 data[k+'__v']=v;data[k+'__f']=f
 for i,eye in enumerate([[0,0,1],[0,0,-1],[1,.3,1],[-1,.2,-.8]]):
  c=ns['camera'](eye,np.array([0,1,0]));pts,depth,seg,rgb=ns['geom'](v,f,np.ones(len(f),int),c)
  loc=ns['project'](np.stack([h,l]),c);data[f'{k}_{i}_image']=rgb;data[f'{k}_{i}_depth']=depth;data[f'{k}_{i}_locator_px']=loc
  board.paste(Image.fromarray(rgb),(256*i,280*row+22));draw.text((256*i+8,280*row+3),f'actual GLB FX01-{k} view{i}',fill='white')
  # Locator overlay is intentionally projected annotation, not physical mesh.
  for idx,(x,y) in enumerate(loc):
   x+=256*i;y+=280*row+22;cl='yellow'if idx else 'cyan';draw.ellipse((x-3,y-3,x+3,y+3),outline=cl,width=2)
np.savez_compressed(P/'asset-actual-evidence.npz',**data);board.save(P/'FX01-actual-glb.png')
(P/'asset-actual-results.json').write_text(json.dumps({'source_sha256':sha,'binding_sha256':hashlib.sha256((A/'FX01-pose-binding.json').read_bytes()).hexdigest(),'hinge_latch_relative_m':{'A':(L0-H0).tolist(),'B':(L1-H1).tolist()},'max_rigid_transform_error_m':err,'max_latch_error_m':lerr,'face_indices_equal':bool(np.array_equal(F0,F1)),'state_count':2,'views':4,'scope':'actual GLB leaf only; colored rings locator annotation, no mesh visibility or runtime claim'},indent=2));print(err,lerr)
