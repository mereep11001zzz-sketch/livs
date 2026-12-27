import numpy as np,json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
P=Path(__file__).parent
src=np.load(P/'evidence.npz');records=json.loads((P/'results.json').read_text())['records']
out={};tests=[];thumbs=[]
def render(v,f,c,mat,light):
 W,H=c['size'];q=v-c['origin'];u=W/2+q@c['right']*c['scale'];w=H/2-q@c['up']*c['scale'];z=q@c['eye'];p=np.column_stack([u,w])
 dep=np.full((H,W),-np.inf);rgb=np.zeros((H,W,3),np.uint8);light=np.asarray(light,float);light/=np.linalg.norm(light)
 def cross(a,b):return a[...,0]*b[...,1]-a[...,1]*b[...,0]
 for t in f:
  a,b,e=p[t];tri=np.array([a,b,e]);lo=np.maximum(np.floor(tri.min(0)).astype(int),0);hi=np.minimum(np.ceil(tri.max(0)).astype(int),[W-1,H-1]);area=cross(b-a,e-a)
  if abs(area)<1e-12 or (hi<lo).any():continue
  y,x=np.mgrid[lo[1]:hi[1]+1,lo[0]:hi[0]+1];q=np.stack([x+.5,y+.5],axis=-1)
  r=cross(b-a,q-a)/area;s=cross(e-b,q-b)/area;t0=cross(a-e,q-e)/area
  zz=s*z[t[0]]+t0*z[t[1]]+r*z[t[2]]
  dst=dep[lo[1]:hi[1]+1,lo[0]:hi[0]+1];mask=(r>=-1e-10)&(s>=-1e-10)&(t0>=-1e-10)&(zz>dst)
  normal=np.cross(v[t[1]]-v[t[0]],v[t[2]]-v[t[0]]);normal/=np.linalg.norm(normal)
  color=np.round(np.array(mat)*(.25+.75*abs(normal@light))).astype(np.uint8)
  dst[mask]=zz[mask];rgb[lo[1]:hi[1]+1,lo[0]:hi[0]+1][mask]=color
 return np.isfinite(dep),rgb
for rec in records:
 if rec['case']!='same':continue
 n=rec['shape'];v=src[n+'__v'];f=src[n+'__f']
 for i,row in enumerate(rec['views']):
  c=row['camera0'];m0,r0=render(v,f,c,[180,180,180],[1,-.6,.8]);base=src[f'{n}__same__{i}__m0']
  def iou(x,y):return float(np.count_nonzero(x&y)/np.count_nonzero(x|y))
  for mode,mat,l in [('material-only',[100,180,210],[1,-.6,.8]),('light-only',[180,180,180],[-.3,.2,1])]:
   m1,r1=render(v,f,c,mat,l)
   count=int(np.count_nonzero(np.any(r0!=r1,axis=-1)));k=f'{n}__{i}__{mode}';out[k+'__baseline_rgb']=r0;out[k+'__changed_rgb']=r1;out[k+'__baseline_mask']=m0;out[k+'__changed_mask']=m1
   tests.append({'shape':n,'view':i,'mode':mode,'baseline_mask_iou':iou(base,m0),'changed_mask_iou':iou(m0,m1),'changed_pixels':count,'pass':iou(base,m0)>=.999 and iou(m0,m1)>=.999 and count>0})
   if i==2:thumbs.append((n,mode,r0,r1))
np.savez_compressed(P/'lighting-evidence.npz',**out)
(P/'lighting-results.json').write_text(json.dumps({'scope':'two-sided diffuse, same mesh and exact camera; not physical BRDF','count':len(tests),'passes':sum(r['pass'] for r in tests),'cases':tests},indent=2))
board=Image.new('RGB',(4*260,2*158),(24,38,49));dr=ImageDraw.Draw(board)
for i,(n,m,a,b) in enumerate(thumbs):
 x=i//2*260;y=i%2*158;board.paste(Image.fromarray(a).resize((128,128)),(x,y+18));board.paste(Image.fromarray(b).resize((128,128)),(x+130,y+18));dr.text((x+3,y+1),n+' '+m,fill='white')
board.save(P/'V06-light.png')
print(sum(r['pass'] for r in tests),len(tests))
