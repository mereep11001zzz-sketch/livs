from pathlib import Path
import numpy as np,struct,json,hashlib,ast
from PIL import Image,ImageDraw
P=Path(__file__).parent;W=P.parent
tree=ast.parse((P/'asset-check.py').read_text());ns={'np':np}
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ['acc','tmat','walk','state']],type_ignores=[]),str(P/'asset-check.py'),'exec'),ns)
fx=ast.parse((P/'fx01.py').read_text());rr=ast.parse((W/'recovered/w140/docs/design/world-skill-qualification-boundary-r01/w140-visual/v06/build.py').read_text());s={'np':np,'W':256,'H':256}
exec(compile(ast.Module(body=[n for n in rr.body if isinstance(n,ast.FunctionDef) and n.name=='project'],type_ignores=[]),'r1','exec'),s)
exec(compile(ast.Module(body=[n for n in fx.body if isinstance(n,ast.FunctionDef) and n.name in ['camera','geom']],type_ignores=[]),'fx','exec'),s)
files=[W/'w141-root/actual-initial-0-0.glb',W/'w141-root/actual-final-90-0.glb']
board=Image.new('RGB',(1024,560),(24,38,50));draw=ImageDraw.Draw(board);states=[];arr={}
for row,p in enumerate(files):
 b=p.read_bytes();magic,ver,total=struct.unpack_from('<4sII',b);assert magic==b'glTF' and ver==2 and len(b)==total
 jl,jt=struct.unpack_from('<II',b,12);assert jt==0x4E4F534A;doc=json.loads(b[20:20+jl]);bl,bt=struct.unpack_from('<II',b,20+jl);assert bt==0x004E4942;binary=b[28+jl:28+jl+bl]
 ns.update(doc=doc,binary=binary,world={})
 for i in doc['scenes'][doc.get('scene',0)]['nodes']:ns['walk'](i,np.eye(4))
 rec={'file':str(p.relative_to(W)),'sha256':hashlib.sha256(b).hexdigest(),'binary_sha256':hashlib.sha256(binary).hexdigest(),'doors':{}}
 for j,k in enumerate(['A','B']):
  v,f,h,l=ns['state'](k);arr[f'{row}_{k}_v']=v;arr[f'{row}_{k}_f']=f
  rec['doors'][k]={'relative_latch_m':(l-h).tolist()}
  for i,eye in enumerate([[0,0,1],[1,.3,1]]):
   c=s['camera'](eye,np.array([0,1,0]));proj,depth,seg,rgb=s['geom'](v,f,np.ones(len(f),int),c);loc=s['project'](np.stack([h,l]),c)
   arr[f'{row}_{k}_{i}_rgb']=rgb
   x=(2*j+i)*256;y=row*280+22
   board.paste(Image.fromarray(rgb),(x,y));draw.text((x+8,y-19),f'{"Initial" if row==0 else "Final"} {k} - {"front" if i==0 else "oblique"}',fill='white')
   for idx,(a,b) in enumerate(loc):
    a+=x;b+=y;draw.ellipse((a-3,b-3,a+3,b+3),outline='yellow'if idx else 'cyan',width=2)
 states.append(rec)
rot=np.array([[0,0,1],[0,1,0],[-1,0,0]])
errA=np.max(abs(arr['0_A_v']@rot.T-arr['1_A_v']));errB=np.max(abs(arr['0_B_v']-arr['1_B_v']))
assert errA<=1e-6 and errB<=1e-6 and states[0]['binary_sha256']==states[1]['binary_sha256']
board.save(P/'FX01-ledger-static-endpoints.png');np.savez_compressed(P/'ledger-glb-evidence.npz',**arr)
(P/'ledger-glb-visual-results.json').write_text(json.dumps({'scope':'actual ledger emitted static GLBs; no live animation or engine','states':states,'A_rigid_open_error_m':float(errA),'B_unchanged_error_m':float(errB),'same_binary':True},indent=2));print(errA,errB)
