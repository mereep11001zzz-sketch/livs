"""Known-camera multiview/occlusion + section verifier on original FX01 fixture, static states only."""
import numpy as np,json,hashlib,ast
from PIL import Image,ImageDraw
from pathlib import Path
P=Path(__file__).parent
R=P.parent/'recovered/w140/docs/design/world-skill-qualification-boundary-r01/w140-visual/v06'
a=ast.parse((R/'build.py').read_text());ns={'np':np,'W':256,'H':256};exec(compile(ast.Module(body=[n for n in a.body if isinstance(n,ast.FunctionDef) and n.name in ('project','raster','compare')],type_ignores=[]),str(R/'build.py'),'exec'),ns)
project=ns['project'];raster=ns['raster'];compare=ns['compare']
def box(lo,hi):
 lo=np.asarray(lo);hi=np.asarray(hi);v=np.array([[x,y,z]for x in [lo[0],hi[0]] for y in [lo[1],hi[1]]for z in [lo[2],hi[2]]])
 f=np.array([[0,1,3],[0,3,2],[4,6,7],[4,7,5],[0,4,5],[0,5,1],[2,3,7],[2,7,6],[0,2,6],[0,6,4],[1,5,7],[1,7,3]])
 return v,f
def fixture(holdout=False):
 hinge=np.array([.27,1,-.19]) if holdout else np.array([0.,1,0.])
 V=[];F=[];I=[];N=[];pos=0
 # center at hinge height; panel extends local y−.95..+.95. Door rigid group parts IDs >=10.
 params=[('frame-hinge',[-.10,-1.0,-.08],[0.,1.08,.08],1),('frame-latch',[1.00,-1,-.08],[1.1,1.08,.08],2),('frame-head',[0.,.98,-.08],[1.0,1.10,.08],3),('panel',[.015,-.94,-.045],[.985,.94,.045],10),('latch-front',[.91,-.025,.045],[.99,.025,.12],11),('marker-back',[.55,.15,-.10],[.66,.24,-.045],12),('marker-upper',[.18,.59,.045],[.29,.68,.10],13)]
 if holdout:params[-1]=('marker-upper',[.24,.49,.045],[.30,.73,.14],13);params[-2]=('marker-back',[.70,.17,-.12],[.88,.29,-.045],12)
 for n,l,h,i in params:
  v,f=box(l,h);V.append(v+hinge);F.append(f+pos);I.extend([i]*len(f));N.extend([i]*len(v));pos+=len(v)
 return np.vstack(V),np.vstack(F),np.array(I),np.array(N),hinge
def pose(v,n,h,st):
 out=v.copy()
 if st=='B':
  # native +X to −Z, +90deg around up-Y
  r=np.array([[0,0,1],[0,1,0],[-1,0,0]])
  out[n>=10]=(out[n>=10]-h)@r.T+h
 return out
def camera(eye,h,s=88.3):
 eye=np.array(eye,float);eye/=np.linalg.norm(eye);right=np.cross([0,1,0],eye);right/=np.linalg.norm(right);up=np.cross(eye,right)
 return {'eye':eye.tolist(),'right':right.tolist(),'up':up.tolist(),'origin':(h+np.array([.45,.01,-.35])).tolist(),'scale':s,'size':[256,256]}
def geom(v,f,ids,c,colors=None,light=None):
 p=project(v,c);z=(v-c['origin'])@np.array(c['eye']);dep=np.full((256,256),-np.inf);seg=np.zeros((256,256),np.int16);rgb=np.zeros((256,256,3),np.uint8)
 if colors is None:colors={i:np.array([160,165,169]) for i in np.unique(ids)}
 if light is None:light=np.array([.8,.9,.6])
 light=np.asarray(light,float);light/=np.linalg.norm(light)
 for tri,i in zip(f,ids):
  a,b,d=p[tri];M=np.column_stack([b-a,d-a]);det=np.linalg.det(M)
  if abs(det)<1e-12:continue
  lo=np.maximum(np.floor(p[tri].min(0)).astype(int),0);hi=np.minimum(np.ceil(p[tri].max(0)).astype(int),255)
  if np.any(hi<lo):continue
  px,py=np.meshgrid(np.arange(lo[0],hi[0]+1)+.5,np.arange(lo[1],hi[1]+1)+.5);uv=(np.stack([px,py],-1)-a)@np.linalg.inv(M).T;bary=np.stack([1-uv.sum(-1),uv[...,0],uv[...,1]],-1);dd=bary@z[tri]
  sl=np.s_[lo[1]:hi[1]+1,lo[0]:hi[0]+1];vis=np.all(bary>=-1e-10,-1)&(dd>dep[sl]);dep[sl][vis]=dd[vis];seg[sl][vis]=i
  normal=np.cross(v[tri[1]]-v[tri[0]],v[tri[2]]-v[tri[0]]);normal/=np.linalg.norm(normal)
  rgb[sl][vis]=np.rint(colors[i]*(.25+.75*abs(normal@light))).astype(np.uint8)
 return p,dep,seg,rgb
def sections(v,f,ids,y):
 out=[]
 for tri,i in zip(f,ids):
  t=v[tri];points=[]
  for a,b in zip(t,np.roll(t,-1,axis=0)):
   if (a[1]<y)!=(b[1]<y):points.append(a+(b-a)*(y-a[1])/(b[1]-a[1]))
  if len(points)==2:
   p=np.round(np.array(points),10);p=p[np.lexsort((p[:,2],p[:,1],p[:,0]))];out.append([int(i),*p.ravel()])
 return np.array(sorted(out))
def iou(a,b):
 return float(np.count_nonzero(a&b)/max(1,np.count_nonzero(a|b)))
def compare_section(a,b):
 return a.shape==b.shape and bool(np.max(np.abs(a-b),initial=0)<=1e-8)
records=[];arrays={};thumb=[];meta={}
for name in ['FX01','FX01-holdout']:
 v,f,ids,n,h=fixture(name.endswith('holdout'));arrays[name+'__local_v']=v;arrays[name+'__faces']=f;arrays[name+'__face_ids']=ids;arrays[name+'__vertex_ids']=n;arrays[name+'__hinge']=h
 eyes=[[0,0,1],[0,0,-1],[1,.3,1],[-1,.2,-.8]] if name=='FX01' else [[.15,.1,1],[-.2,.17,-1],[.75,.6,1],[-1,.4,-.74]]
 cams=[camera(e,h) for e in eyes];meta[name]={'cameras':cams,'hinge_m':h.tolist(),'witness_A_m':(h+[.95,0,0]).tolist(),'witness_B_m':(h+[0,0,-.95]).tolist()}
 for st in ['A','B']:
  vv=pose(v,n,h,st);arrays[f'{name}__{st}__v']=vv
  # Independently express coordinate transform in scalar form for endpoint verification.
  delta=v[n>=10]-h
  ex=delta if st=='A' else np.column_stack([delta[:,2],delta[:,1],-delta[:,0]])
  assert np.max(abs(vv[n>=10]-h-ex))<=1e-9 and np.array_equal(vv[n<10],v[n<10])
  witness=h+(np.array([.95,0,0]) if st=='A' else np.array([0,0,-.95]))
  # Witness is local mathematical latch center not decoration centroid.
  refs=[geom(vv,f,ids,c) for c in cams]
  ys=[h[1]+.0001,h[1]+.8001];ss=[sections(vv,f,ids,y) for y in ys]
  for j,s in enumerate(ss):arrays[f'{name}__{st}__section{j}']=s
  for i,(p,dep,seg,rgb) in enumerate(refs):
   key=f'{name}__{st}__ref{i}';arrays[key+'__p']=p;arrays[key+'__depth']=dep;arrays[key+'__seg']=seg;arrays[key+'__rgb']=rgb
   if i==2:thumb.append((name,st,'reference',rgb))
  for cas in ['same','material','lighting','mirror','wrong-endpoint','camera-one','hidden-marker','section-mismatch','unknown-camera']:
   cur=vv.copy();cset=[dict(c)for c in cams];known=True;cl=None;light=None
   if cas=='mirror':cur[:,0]=2*h[0]-cur[:,0]
   if cas=='wrong-endpoint':cur=pose(v,n,h,'B' if st=='A' else 'A')
   if cas=='hidden-marker':cur[n==12]+=[.04,.02,.025]
   if cas=='camera-one':cset[2]=camera([-.5,.15,.7],h)
   if cas=='unknown-camera':known=False
   if cas=='material':cl={i:np.array([90,160,202] if i>=10 else [180,150,90])for i in np.unique(ids)}
   if cas=='lighting':light=np.array([-.3,.2,1])
   sec=[sections(cur,f,ids,y)for y in ys]
   if cas=='section-mismatch':sec[0]=sec[0].copy();sec[0][0,1]+=.01
   for j,s in enumerate(sec):arrays[f'{name}__{st}__{cas}__section{j}']=s
   arrays[f'{name}__{st}__{cas}__v']=cur
   views=[]
   for i,(c,ref) in enumerate(zip(cset,refs)):
    p,dep,seg,rgb=geom(cur,f,ids,c,cl,light);p0,d0,seg0,rgb0=ref
    pd=float(np.max(abs(p-p0)));siou=iou(seg>0,seg0>0);segi=float(np.mean(seg==seg0));rgbdiff=int(np.count_nonzero(np.any(rgb!=rgb0,axis=-1)))
    key=f'{name}__{st}__{cas}__{i}';arrays[key+'__p']=p;arrays[key+'__depth']=dep;arrays[key+'__seg']=seg;arrays[key+'__rgb']=rgb
    # Presence of part ID observed via actual foremost triangle, including entirely occluded marker.
    shown={str(j):int(np.count_nonzero(seg==j))for j in np.unique(ids)}
    views.append({'camera':c,'projection_diff_px':pd,'silhouette_iou':siou,'foremost_part_equal_fraction':segi,'visible_part_pixels':shown,'rgb_changed_pixels':rgbdiff})
   secok=all(compare_section(x,y)for x,y in zip(ss,sec))
   identity=np.max(abs(vv-cur))<=1e-9
   equal=identity and secok and all(x['projection_diff_px']<=1e-8 and x['silhouette_iou']>=.999 and x['foremost_part_equal_fraction']==1 for x in views)
   if cas in ['material','lighting']:equal=equal and all(x['rgb_changed_pixels']>0 for x in views)
   outcome='NOT_VERIFIED' if not known else 'PASS' if equal else 'FAIL'
   exp='PASS' if cas in ['same','material','lighting']else 'NOT_VERIFIED' if cas=='unknown-camera' else 'FAIL'
   records.append({'fixture':name,'state':st,'case':cas,'expected':exp,'outcome':outcome,'vertices_same':bool(identity),'sections_match':bool(secok),'known_camera':known,'witness_relative_m':(witness-h).tolist(),'views':views})
np.savez_compressed(P/'fx01-evidence.npz',**arrays)
(P/'fx01-results.json').write_text(json.dumps({'scope':'known-camera static endpoint/section/occlusion evidence only','metadata':meta,'checks':records,'matched_expected':sum(r['outcome']==r['expected'] for r in records),'count':len(records),'artifact_sha256':hashlib.sha256((P/'fx01-evidence.npz').read_bytes()).hexdigest()},indent=2))
board=Image.new('RGB',(4*256,2*280),(24,38,50));draw=ImageDraw.Draw(board)
for row,st in enumerate(['A','B']):
 for i in range(4):
  rgb=arrays[f'FX01__{st}__ref{i}__rgb'];im=Image.fromarray(rgb);board.paste(im,(256*i,280*row+22));draw.text((256*i+8,280*row+3),f'FX01-{st}   view {i}',fill='white')
board.save(P/'FX01-states.png')
print('matches',sum(r['outcome']==r['expected'] for r in records),'/',len(records))
