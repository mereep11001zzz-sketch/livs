"""Matched D/E actual triangle renderer. Same six cameras and shading; no image postprocessing."""
import ctypes as C, numpy as np, json,hashlib,pathlib
from PIL import Image,ImageDraw,ImageFont
P=pathlib.Path(__file__).parent;dll=C.CDLL('/tmp/w142-raster.so');fun=dll.raster
fun.argtypes=[C.c_void_p]*3+[C.c_long,C.c_int,C.c_int,C.c_void_p,C.c_void_p]
W=360;H=400;scale=460;origin=np.array([0.,0.,.89]);BG=[26,46,61]
fonts='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';font=ImageFont.truetype(fonts,18)
def unit(v): return np.array(v)/np.linalg.norm(v)
def render(v,f,camera,light):
 eye=unit(camera);right=unit(np.cross([0.,0.,1.],eye));up=np.cross(eye,right);q=v-origin;p=np.ascontiguousarray(np.stack([W/2+q@right*scale,H/2-q@up*scale,q@eye],axis=1),dtype=np.float64)
 fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);n=np.zeros_like(v)
 for i in range(3):np.add.at(n,f[:,i],fn)
 n/=np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-15);s=np.ascontiguousarray(.36+.64*np.clip(n@unit(light),0.,1.),dtype=np.float64);f=np.ascontiguousarray(f,dtype=np.int64);zz=np.full((H,W),-1e9);out=np.broadcast_to(BG,(H,W,3)).astype(np.uint8).copy();fun(p.ctypes.data,f.ctypes.data,s.ctypes.data,len(f),W,H,zz.ctypes.data,out.ctypes.data);return Image.fromarray(out)
views=[('Front',(0,-1,0),(-.55,-.8,.7)),('Rear',(0,1,0),(-.55,.8,.7)),('Side',(1,0,0),(.8,-.55,.7)),('Rear-upper oblique',(1,1,.4),(.65,.8,.65)),('Rear-lower oblique',(1,1,-.35),(.6,.85,.2)),('Front-lower oblique',(1,-1,-.45),(-.3,-.95,.15))]
b=Image.new('RGB',(W*len(views),2*(H+52)), '#122536');d=ImageDraw.Draw(b);metadata=[]
for i,path in enumerate([P.parent/'w141-body'/'D-skin-preview.npz',P/'coarse12-r1/candidate-E.npz']):
 m=np.load(path);v=m['exterior_v'];f=m['exterior_f'];d.text((10,i*(H+52)+5),('W141 D' if i==0 else 'W142 E R1 12mm')+' | actual geometry; matched lighting/camera',font=font,fill='white')
 for j,(name,c,l) in enumerate(views):b.paste(render(v,f,c,l),(j*W,i*(H+52)+26));d.text((j*W+10,i*(H+52)+H+28),name,font=font,fill='white')
 metadata.append({'file':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'verts':len(v),'faces':len(f)})
b.save(P/'WORLD142-D-E-R1-12mm.jpg',quality=93);(P/'r1-render-metadata.json').write_text(json.dumps({'camera':views,'origin_m':origin.tolist(),'scale_px_m':scale,'sources':metadata},indent=2)+'\n')
