import numpy as np, json, hashlib
from PIL import Image,ImageDraw
from pathlib import Path
P=Path(__file__).parent
W=H=256;ORIGIN=np.array([0.13,-.06,.05]); SCALE=57.3
def hash(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def polycube(cells):
 cells=set(map(tuple,cells));verts=[];idx={};f=[]
 dirs=[(0,-1),(0,1),(1,-1),(1,1),(2,-1),(2,1)]
 for c in sorted(cells):
  for ax,sgn in dirs:
   t=list(c);t[ax]+=sgn
   if tuple(t) in cells:continue
   oth=[i for i in range(3) if i!=ax];vv=[]
   for a,b in [(0,0),(1,0),(1,1),(0,1)]:
    q=list(c);q[ax]+=int(sgn>0);q[oth[0]]+=a;q[oth[1]]+=b;q=tuple(q)
    if q not in idx:idx[q]=len(verts);verts.append(q)
    vv.append(idx[q])
   f.extend([[vv[0],vv[1],vv[2]],[vv[0],vv[2],vv[3]]])
 v=np.array(verts,float);v=(v-(v.min(0)+v.max(0))/2)*.85
 return v,np.array(f,np.int64)
def cam(eye,scale=SCALE):
 eye=np.array(eye,float);eye/=np.linalg.norm(eye);right=np.cross([0,0,1],eye);right/=np.linalg.norm(right);up=np.cross(eye,right)
 return {'eye':eye.tolist(),'right':right.tolist(),'up':up.tolist(),'origin':ORIGIN.tolist(),'scale':scale,'size':[W,H]}
def project(v,c):
 d=v-np.array(c['origin']);return np.column_stack([W/2+d@c['right']*c['scale'],H/2-d@c['up']*c['scale']])
def raster(p,f):
 mask=np.zeros((H,W),bool)
 for tri in p[f]:
  a,b,c=tri;lo=np.maximum(np.floor(tri.min(0)).astype(int),0);hi=np.minimum(np.ceil(tri.max(0)).astype(int),[W-1,H-1]);
  if (hi<lo).any():continue
  y,x=np.mgrid[lo[1]:hi[1]+1,lo[0]:hi[0]+1];q=np.stack([x+.5,y+.5],axis=-1)
  def cross(u,v):return u[...,0]*v[...,1]-u[...,1]*v[...,0]
  area=cross(b-a,c-a)
  if abs(area)<1e-12:continue
  r=cross(b-a,q-a)/area;s=cross(c-b,q-b)/area;t=cross(a-c,q-c)/area
  mask[lo[1]:hi[1]+1,lo[0]:hi[0]+1]|=(r>=-1e-10)&(s>=-1e-10)&(t>=-1e-10)
 return mask
def compare(p0,p1,m0,m1):
 return float(np.max(abs(p0-p1))),float(np.count_nonzero(m0&m1)/np.count_nonzero(m0|m1))
def rz(a):
 a=np.deg2rad(a);return np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]])
shapes={
'base-L':[(0,0,0),(1,0,0),(2,0,0),(0,1,0),(0,0,1)],
'base-step':[(0,0,0),(1,0,0),(0,1,0),(1,1,0),(1,1,1),(1,1,2)],
'holdout-branch':[(0,0,0),(1,0,0),(1,1,0),(2,1,0),(2,1,1),(1,1,1),(1,0,1),(1,0,2)],
'holdout-corner':[(0,0,0),(0,1,0),(0,1,1),(1,1,1),(1,2,1),(1,2,2),(1,2,0)]}
cases=['same','material-light','geometry','pose','camera','scale','mirror','face-removal','missing-metadata']
records=[];arrays={};thumbs=[]
for name,cells in shapes.items():
 v,f=polycube(cells); arrays[name+'__v']=v;arrays[name+'__f']=f
 cams=[cam(a) for a in ([(0,-1,0),(1,0,0),(1,-1,.45),(0,1,0)] if name.startswith('base') else [(.4,-1,.13),(1,.22,.1),(.65,-.9,.8),(-.35,1,.1)])]
 for case in cases:
  vv=v.copy();ff=f.copy();cc=[dict(c)for c in cams];meta=True
  if case=='geometry':vv[np.argmax(v[:,0]+.1*v[:,1]+.2*v[:,2])]+=np.array([.15,.12,.17])
  if case=='pose':vv=vv@rz(17).T
  if case=='camera':cc[1]=cam([-1,0,.3])
  if case=='scale':cc[2]=cam(cc[2]['eye'],SCALE*1.09)
  if case=='mirror':vv[:,0]*=-1
  if case=='face-removal':ff=ff[4:] # may be occluded: identity connectivity additionally required
  if case=='missing-metadata':meta=False
  arrays[name+'__'+case+'__v']=vv;arrays[name+'__'+case+'__f']=ff
  rows=[]
  for i,(c,ct) in enumerate(zip(cams,cc)):
   p0=project(v,c);p1=project(vv,ct);m0=raster(p0,f);m1=raster(p1,ff);d,iou=compare(p0,p1,m0,m1)
   # Actual images use opaque object silhouette with independent radiometric color and light.
   rgb0=np.zeros((H,W,3),np.uint8);rgb1=rgb0.copy();rgb0[m0]=[180,180,180];rgb1[m1]=[63,163,214] if case=='material-light' else [180,180,180]
   key=f'{name}__{case}__{i}'
   arrays[key+'__p0']=p0;arrays[key+'__p1']=p1;arrays[key+'__m0']=m0;arrays[key+'__m1']=m1
   rows.append({'camera0':c,'camera1':ct,'max_projection_difference_px':d,'mask_iou':iou,'different_color_pixels':int(np.count_nonzero(np.any(rgb0!=rgb1,axis=-1)))})
   if i==2:thumbs.append((name,case,Image.fromarray(rgb1)))
  identity=bool(np.array_equal(f,ff));eligible=meta and identity and all(r['max_projection_difference_px']<=1e-8 and r['mask_iou']>=.999 for r in rows)
  if case=='material-light':eligible &= all(r['different_color_pixels']>0 for r in rows)
  expected=case in ('same','material-light')
  records.append({'shape':name,'case':case,'expected':expected,'eligible':bool(eligible),'matches_expected':bool(eligible)==expected,'metadata_complete':meta,'connectivity_identical':identity,'views':rows})
np.savez_compressed(P/'evidence.npz',**arrays)
(P/'results.json').write_text(json.dumps({'scope':'known nonhuman mesh and calibrated orthographic cameras only','thresholds':{'projection_px_max':1e-8,'iou_min':.999},'records':records,'expected_matches':sum(r['matches_expected'] for r in records),'cases':len(records),'evidence_sha256':hash(P/'evidence.npz')},indent=2))
board=Image.new('RGB',(9*132,4*152),(24,38,49));draw=ImageDraw.Draw(board)
for i,(n,c,img) in enumerate(thumbs):
 x=i%9*132;y=i//9*152;board.paste(img.resize((128,128)),(x,y+18));draw.text((x+3,y+1),c,fill='white');draw.text((x+3,y+139),n,fill='white')
board.save(P/'V06-fixtures.png')
print(sum(r['matches_expected'] for r in records),len(records))
