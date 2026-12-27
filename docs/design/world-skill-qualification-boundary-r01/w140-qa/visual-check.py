D=ROOT/'w140-visual/v06';z=np.load(D/'evidence.npz');j=read(D/'results.json');ck('V06 exact evidence SHA',sha(D/'evidence.npz')==j['evidence_sha256'])
def independent_project(v,c):
 # Homogeneous row form with explicit size metadata, camera transform axes independent.
 r=np.array(c['right']);u=np.array(c['up']);origin=np.array(c['origin']);scale=float(c['scale']);w,h=c['size'];A=np.stack([r*scale,-u*scale]);b=np.array([w/2,h/2])-A@origin
 return np.c_[v,np.ones(len(v))]@np.c_[A,b].T
def independent_mask(p,f,size):
 w,h=size;M=np.zeros((h,w),bool)
 for a,b,c in p[f]:
  t=np.stack([b-a,c-a],axis=1);det=np.linalg.det(t)
  if abs(det)<1e-12:continue
  lo=np.maximum(np.floor(np.min([a,b,c],axis=0)).astype(int),0);hi=np.minimum(np.ceil(np.max([a,b,c],axis=0)).astype(int),[w-1,h-1]);
  if np.any(hi<lo):continue
  q=np.stack(np.meshgrid(np.arange(lo[0],hi[0]+1)+.5,np.arange(lo[1],hi[1]+1)+.5),axis=-1);weights=(q-a)@np.linalg.inv(t).T;inside=(weights[...,0]>=-1e-10)&(weights[...,1]>=-1e-10)&(weights.sum(axis=-1)<=1+1e-10);M[lo[1]:hi[1]+1,lo[0]:hi[0]+1]|=inside
 return M
for row in j['records']:
 key=row['shape'];case=row['case'];v=z[key+'__v'];f=z[key+'__f'];w=z[key+'__'+case+'__v'];g=z[key+'__'+case+'__f'];matched=[]
 for i,view in enumerate(row['views']):
  a,b=view['camera0'],view['camera1'];p=independent_project(v,a);q=independent_project(w,b);m=independent_mask(p,f,a['size']);n=independent_mask(q,g,b['size']);lab=f'{key}__{case}__{i}'
  ck(lab+' actual calibrated camera basis and coordinates',np.max(abs(p-z[lab+'__p0']))<1e-8 and np.max(abs(q-z[lab+'__p1']))<1e-8 and all(np.allclose(np.array([c['eye'],c['right'],c['up']])@np.array([c['eye'],c['right'],c['up']]).T,np.eye(3),atol=1e-10) for c in [a,b]))
  ck(lab+' independent inverse-barycentric mask pixel identity',np.array_equal(m,z[lab+'__m0']) and np.array_equal(n,z[lab+'__m1']))
  diff=float(np.max(abs(p-q)));iou=float((m&n).sum()/(m|n).sum());ck(lab+' independently recomputed comparison metric',abs(diff-view['max_projection_difference_px'])<1e-8 and abs(iou-view['mask_iou'])<1e-10)
  matched.append(diff<=1e-8 and iou>=.999)
 outcome=bool(row['metadata_complete'] and np.array_equal(f,g) and all(matched));ck(key+' '+case+' expected geometry eligibility',outcome==row['expected']==row['eligible'])
# New independent fixture: arbitrary tetrahedron (not voxel mesh), oblique signed axis and transform perturbation.
# Load only function definitions, avoiding producer top-level fixture writes.
import ast
source=(D/'build.py').read_text();a=ast.parse(source);func=[n for n in a.body if isinstance(n,ast.FunctionDef) and n.name in ('project','raster','compare')];ns={'np':np,'W':256,'H':256};exec(compile(ast.Module(body=func,type_ignores=[]),str(D/'build.py'),'exec'),ns)
v=np.array([[-.71,.12,.23],[.48,-.33,.17],[.09,.78,-.51],[.27,.11,1.07]]);f=np.array([[0,2,1],[0,1,3],[1,2,3],[2,0,3]])
eye=np.array([-.37,.79,.49]);eye/=np.linalg.norm(eye);right=np.cross([0,0,1],eye);right/=np.linalg.norm(right);up=np.cross(eye,right);c={'eye':eye.tolist(),'right':right.tolist(),'up':up.tolist(),'origin':[.21,-.17,.34],'scale':63.21,'size':[256,256]};p=independent_project(v,c);m=independent_mask(p,f,c['size']);q=ns['project'](v,c);n=ns['raster'](q,f)
ck('V06 QA heldout oblique tetrahedron exact candidate functions',np.max(abs(p-q))<1e-8 and np.array_equal(m,n),{'fixture_vertices':v.tolist(),'camera':c})
vv=v.copy();vv[3]+=[.06,-.09,.13];rr=ns['project'](vv,c);nn=ns['raster'](rr,f);d,i=ns['compare'](q,rr,n,nn);ck('V06 QA heldout altered vertex rejected by actual compare',d>1e-8 and abs(d-float(np.max(abs(p-independent_project(vv,c)))))<1e-8)
# 256x256 is explicit contract; odd sizes deliberately out-of-scope and do not qualify.
pending('V06 generalized camera size/perspective and genuine photographs', 'contract is 256x256 calibrated orthographic known geometry only; no arbitrary photos, odd dimension/perspective support or visual anatomy quality')
if (D/'lighting-evidence.npz').exists():
 zz=np.load(D/'lighting-evidence.npz');jj=read(D/'lighting-results.json');ck('V06 lighting 32 independent view variants',len(jj['cases'])==32)
 for row in jj['cases']:
  k=f"{row['shape']}__{row['view']}__{row['mode']}";m=zz[k+'__baseline_mask'];n=zz[k+'__changed_mask'];a=zz[k+'__baseline_rgb'];b=zz[k+'__changed_rgb'];ref=z[f"{row['shape']}__same__{row['view']}__m0"];changed=int(np.any(a!=b,axis=-1).sum());i0=float((m&ref).sum()/(m|ref).sum());i1=float((m&n).sum()/(m|n).sum());ck(k+' independent unchanged mask/changed RGB',i0>=.999 and i1>=.999 and changed>0 and changed==row['changed_pixels'] and abs(i0-row['baseline_mask_iou'])<1e-10 and abs(i1-row['changed_mask_iou'])<1e-10)
