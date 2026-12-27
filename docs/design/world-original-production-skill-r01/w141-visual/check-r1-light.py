from pathlib import Path
import numpy as np,json,hashlib
P=Path(__file__).parent;R=P.parent/'recovered/w140/docs/design/world-skill-qualification-boundary-r01/w140-visual/v06'
d=np.load(R/'evidence.npz');rgb_saved=np.load(R/'lighting-evidence.npz')
r=json.loads((R/'results.json').read_text())['records']
def oracle(v,f,c,mat,light):
 width,height=c['size'];M=np.array([c['right'],c['up'],c['eye']]);A=M*np.array([c['scale'],-c['scale'],1])[:,None];q=np.c_[v,np.ones(len(v))]@np.c_[A,np.array([width/2,height/2,0])-A@c['origin']].T
 dep=np.full((height,width),-np.inf);rgb=np.zeros((height,width,3),np.uint8);L=np.array(light,float);L/=np.linalg.norm(L)
 for ids in f:
  coords=q[ids];a,b,k=coords[:,:2];T=np.column_stack([b-a,k-a]);det=np.linalg.det(T)
  if abs(det)<1e-12:continue
  lo=np.maximum(np.floor(coords[:,:2].min(0)).astype(int),0);hi=np.minimum(np.ceil(coords[:,:2].max(0)).astype(int),[width-1,height-1])
  if np.any(hi<lo):continue
  px,py=np.meshgrid(np.arange(lo[0],hi[0]+1)+.5,np.arange(lo[1],hi[1]+1)+.5)
  uv=(np.stack([px,py],axis=-1)-a)@np.linalg.inv(T).T
  bary=np.stack([1-uv.sum(-1),uv[...,0],uv[...,1]],axis=-1);depth=bary@coords[:,2]
  sl=(slice(lo[1],hi[1]+1),slice(lo[0],hi[0]+1));vis=np.all(bary>=-1e-10,axis=-1)&(depth>dep[sl]);dep[sl][vis]=depth[vis]
  normal=np.cross(v[ids[1]]-v[ids[0]],v[ids[2]]-v[ids[0]]);normal/=np.linalg.norm(normal)
  rgb[sl][vis]=np.rint(np.asarray(mat)*(.25+.75*abs(normal@L))).astype(np.uint8)
 return np.isfinite(dep),rgb
def iou(x,y):return float((x&y).sum()/(x|y).sum())
rows=[]
for rec in r:
 if rec['case']!='same':continue
 n=rec['shape'];v=d[n+'__v'];f=d[n+'__f']
 for i,view in enumerate(rec['views']):
  c=view['camera0'];m0,r0=oracle(v,f,c,[180,180,180],[1,-.6,.8])
  for mode,mat,l in [('material-only',[100,180,210],[1,-.6,.8]),('light-only',[180,180,180],[-.3,.2,1])]:
   m1,r1=oracle(v,f,c,mat,l);k=f'{n}__{i}__{mode}'
   z0=rgb_saved[k+'__baseline_rgb'];z1=rgb_saved[k+'__changed_rgb'];q0=rgb_saved[k+'__baseline_mask'];q1=rgb_saved[k+'__changed_mask']
   ir=[iou(m0,q0),iou(m1,q1),iou(m0,m1)];eq=[float(np.mean(np.all(r0==z0,axis=-1))),float(np.mean(np.all(r1==z1,axis=-1)))];color=int(np.count_nonzero(np.any(r0!=r1,axis=-1)))
   rows.append({'shape':n,'view':i,'mode':mode,'iou':ir,'rgb_pixel_equal_fraction':eq,'changed_pixels':color,'pass':min(ir)>=.999 and min(eq)>=.999 and color>0})
out={'inputs':{x:hashlib.sha256((R/x).read_bytes()).hexdigest() for x in ['evidence.npz','lighting-evidence.npz','results.json','lighting-results.json']},'passes':sum(q['pass'] for q in rows),'count':len(rows),'cases':rows}
(P/'r1-light-independent.json').write_text(json.dumps(out,indent=2));print(out['passes'],out['count'],min(min(r['rgb_pixel_equal_fraction'])for r in rows))
