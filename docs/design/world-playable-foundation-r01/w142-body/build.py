"""New local analytic dual-lobe branch and conforming material tetra domain. No older mesh used to generate."""
import pathlib,json,numpy as np,hashlib,sys
from scipy.interpolate import PchipInterpolator
from scipy.sparse import coo_matrix
from scipy.ndimage import label as cc
P=pathlib.Path(__file__).parent
reg=json.loads((P/'registration.json').read_text());assert hashlib.sha256((P/'registration.json').read_bytes()).hexdigest()==(P/'registration.sha256').read_text().split()[0]
# Parameters: z, lateral center, lateral radius, anterior radius, posterior radius, AP center, smoothing blend width.
rows=np.array([[.515,.100,.060,.059,.059,0,.002],[.60,.100,.067,.069,.067,-.002,.003],[.68,.100,.076,.077,.079,-.003,.004],[.735,.100,.084,.086,.089,-.001,.005],[.765,.100,.0887,.091,.0933,.001,.007],[.780,.099,.0890,.092,.096,.003,.012],[.790,.098,.0895,.093,.099,.004,.025],[.795,.0975,.090,.094,.101,.004,.035],[.810,.094,.091,.097,.112,.005,.046],[.84,.086,.093,.105,.133,.007,.056],[.88354,.070,.10363,.115,.145,.007,.063],[.94,.055,.108,.110,.139,.004,.065],[1.02,.040,.108,.103,.125,.002,.065],[1.12779,.026,.11062,.104,.1219,-.003,.065],[1.19,.021,.121,.104,.116,-.002,.065],[1.265,.015,.135,.108,.118,0,.065]])
sp=PchipInterpolator(rows[:,0],rows[:,1:],axis=0)
def smoother(x):x=np.clip(x,0,1);return x**3*(10+x*(-15+6*x))
def smin(a,b,k): h=np.maximum(k-abs(a-b),0.)/k;return np.minimum(a,b)-.25*k*h*h
def skin(p):
 x,y,z=np.asarray(p).T;cx,rx,fr,bk,cy,k=sp(np.clip(z,.515,1.265)).T
 # Each half has distinct anterior and posterior radius. Smooth AP radius switching about center eliminates a discontinuity in the second derivative.
 r=fr+(bk-fr)*smoother((y-cy+.012)/.024)
 # Buttock shape merges from slightly separate posterior lobes as pelvis expands, with no planar ring targets.
 def lobe(s):
  return (np.hypot((x-s*cx)/rx,(y-cy)/r)-1)*rx
 legs=smin(lobe(1),lobe(-1),k)
 rx2=rx+cx
 # Trunk central posterior relief tapers in three directions (not a fixed transverse height band).
 cleft=.009*np.exp(-(x/.037)**2)*smoother((y-cy)/.07)*np.exp(-((z-.855)/.105)**2)
 trunk=(np.hypot(x/rx2,(y-cy+cleft)/r)-1)*rx2
 blend=smoother((z-.806)/.132)
 val=(1-blend)*legs+blend*trunk
 return np.maximum(np.maximum(val,.52-z),z-1.26)
# Continuous shared support coordinates in the same skin frame; path endpoints based on W141 references.
landmarks={}
for s in [-1,1]:
 landmarks[s]={'HJC':[s*.080,-.023,.914],'ASIS':[s*.1135,-.080,1.021],'PSIS':[s*.066,.075,1.030],'CREST':[s*.119,.015,1.080],'GT':[s*.116,.008,.876],'ISCH':[s*.052,.042,.880],'PUB':[s*.017,-.046,.921],'SHAFT':[s*.100,0,.500]}
def cap(p,a,b,ra,rb=None):
 a=np.array(a);b=np.array(b);v=b-a;t=np.clip((p-a)@v/(v@v),0,1);return np.linalg.norm(p-a-t[:,None]*v,axis=1)-(ra+(ra if rb is None else rb-ra)*t if rb is not None else ra)
def ell(p,c,r):return (np.linalg.norm((p-c)/r,axis=1)-1)*min(r)
def tissue_fields(p):
 names=[];vv=[]
 for s in [1,-1]:
  l=landmarks[s];mx=lambda a:s*a;h=l['HJC'];gt=l['GT'];p0=l['PSIS'];c=l['CREST'];isch=l['ISCH'];pub=l['PUB'];asis=l['ASIS'];shaft=l['SHAFT'];suf='_R' if s==1 else '_L'
  def put(n,v):names.append(n+suf);vv.append(v)
  def path(seq,rad): return np.minimum.reduce([cap(p,a,b,r,r2) for a,b,r,r2 in zip(seq[:-1],seq[1:],rad[:-1],rad[1:])])
  fem=np.minimum.reduce([ell(p,h,(.0218,)*3),cap(p,h,gt,.0132,.016),cap(p,gt,shaft,.016,.0135)])
  wing=ell(p,[mx(.088),.015,1.008],(.049,.076,.080));plate=np.maximum(wing,abs(p[:,0]*s-(.084+.025*(p[:,2]-1.008)/.08+.014*p[:,1]/.076))-.009)
  pb=np.minimum.reduce([plate,cap(p,p0,c,.010,.012),cap(p,c,asis,.012,.012),cap(p,p0,isch,.013,.017),cap(p,isch,pub,.016,.012),np.maximum(ell(p,h,(.035,.033,.035)),p[:,0]*s-.083)])
  pb=np.maximum(pb,.006-fem);put('PELVIS',pb);put('FEMUR',fem)
  put('GMAX',path([p0,(mx(.075),.077,.976),(mx(.086),.096,.906),(mx(.118),.030,.827)],[.012,.03,.033,.012]))
  put('GMED',path([c,(mx(.125),.019,.972),gt],[.012,.024,.010]))
  put('GMIN',path([asis,(mx(.100),-.025,.972),(gt[0],-.018,gt[2])],[.009,.015,.009]))
  put('TFL',path([(asis[0],-.035,1.013),(mx(.137),-.039,.947),(mx(.147),.004,.808)],[.008,.012,.008]))
  put('QUAD',path([(asis[0]*.86,-.06,.987),(mx(.1),-.049,.822),(mx(.1),-.052,.710),(shaft[0],-.028,.50)],[.01,.027,.039,.026]))
  put('HAM',path([isch,(mx(.08),.042,.816),(mx(.1),.046,.715),(shaft[0],.028,.50)],[.013,.025,.034,.023]))
  put('ADD',path([pub,(mx(.049),-.012,.825),(mx(.058),.003,.710),(shaft[0]*.75,.008,.50)],[.01,.025,.028,.015]))
 names+=['OTHER'];vv+=[np.minimum(ell(p,[0,-.012,1.118],(.084,.074,.146)),ell(p,[0,-.010,.966],(.057,.060,.106)))]
 return names,np.column_stack(vv)
# Standard Freudenthal 6 tets per cuboid; conforming diagonals across all neighboring faces.
# Clip each tet at zero using global edge IDs. Cases are tetra, triangle prism, or truncated tetrahedron;
# for each convex polyhedron, deterministic lower-global-index fan triangulation on each face; barycenter joins all triangles.
# Original tets fully inside remain intact. Partially clipped faces share vertices and triangulation exactly.
step=float(sys.argv[1]) if len(sys.argv)>1 else .006
# irrational-ish offset prevents zero samples and arbitrary clipping ties; z cap surfaces still exact via linear plane interpolation.
xs=np.arange(-.23+step*.173,.23,step);ys=np.arange(-.19+step*.239,.20,step);zs=np.arange(.49+step*.311,1.29,step)
grid=np.stack(np.meshgrid(xs,ys,zs,indexing='ij'),-1);shape=grid.shape[:-1];pts=grid.reshape(-1,3);phi=skin(pts);i,j,k=shape
idx=np.arange(len(pts)).reshape(shape);base=idx[:-1,:-1,:-1].ravel();stride=np.array([j*k,k,1]);import itertools
patterns=[]
for perm in itertools.permutations(range(3)):
 st=stride[list(perm)];patterns.append([0,st[0],st[0]+st[1],sum(st)])
t=np.concatenate([base[:,None]+np.array(pat) for pat in patterns]);val=phi[t];cnt=(val<0).sum(1);t=t[cnt>0];val=val[cnt>0];cnt=cnt[cnt>0];allin=t[cnt==4];cross=t[cnt<4];cross_val=val[cnt<4];print('raw tets',len(allin),len(cross),flush=True)
# Extract unique shared cut vertices using vectorized edge IDs.
pairs=[]
for a,b in itertools.combinations(range(4),2):
 take=(cross_val[:,a]<0)!=(cross_val[:,b]<0);pairs.append(np.sort(cross[take][:,[a,b]],axis=1))
e=np.unique(np.vstack(pairs),axis=0);f0=phi[e[:,0]];f1=phi[e[:,1]];alpha=f0/(f0-f1);cut=pts[e[:,0]]+alpha[:,None]*(pts[e[:,1]]-pts[e[:,0]]);eid={tuple(q):i+len(pts) for i,q in enumerate(e.tolist())};vertices=np.vstack([pts,cut]);boundary_tets=[];centers=[];face_templates=[(0,1,2),(0,1,3),(0,2,3),(1,2,3)]
# Build via face clipping with global IDs; interior clipped cut face ordering by spatial angle.
for q,val in zip(cross,cross_val):
 q=q.tolist();ins=val<0;cuts={}
 for a,b in itertools.combinations(range(4),2):
  if ins[a]!=ins[b]: cuts[(a,b)]=eid[tuple(sorted((q[a],q[b])))]
 ids=[q[a] for a in range(4) if ins[a]]+list(cuts.values());faces=[]
 for ff in face_templates:
  nodes=[]
  for a,b in zip(ff,ff[1:]+ff[:1]):
   if ins[a]:nodes.append(q[a])
   if ins[a]!=ins[b]:nodes.append(cuts[tuple(sorted((a,b)))])
  if len(nodes)>=3:faces.append(nodes)
 # In truncated tetra plane, only one quadrilateral when inside count 2, deterministic sorted angle using stable coordinate.
 ids2=list(cuts.values());points=vertices[ids2];mean=points.mean(0);v=points[0]-mean;vn=np.linalg.norm(v);v/=max(vn,1e-30);n=np.cross(points[1]-mean,points[2]-mean);n/=max(np.linalg.norm(n),1e-30);w=np.cross(n,v);angles=np.arctan2((points-mean)@w,(points-mean)@v);faces.append(np.array(ids2)[np.argsort(angles)].tolist())
 centerid=len(vertices)+len(centers);centers.append(vertices[ids].mean(0))
 for f in faces:
  m=f.index(min(f));f=f[m:]+f[:m]
  for b,c in zip(f[1:-1],f[2:]):boundary_tets.append((centerid,f[0],b,c))
vertices=np.vstack([vertices,centers]);tt=np.vstack([allin,np.array(boundary_tets,dtype=np.int64)]);u,inv=np.unique(tt,return_inverse=True);v=vertices[u];tt=inv.reshape(-1,4).astype(np.int32)
# Positive orientation, all volumes exact for this shared tessellation.
d=v[tt];det=np.einsum('ij,ij->i',d[:,1]-d[:,0],np.cross(d[:,2]-d[:,0],d[:,3]-d[:,0]));flip=det<0;tt[flip,0],tt[flip,1]=tt[flip,1].copy(),tt[flip,0].copy();det=np.abs(det);cent=v[tt].mean(1)
# All support fields independently evaluated, raw overlap/outside reported. Tissue assignment uses negative field then exact priority for bone.
names,fields=tissue_fields(cent);names=np.array(names+['FAT_SKIN']);bone=np.array([n.startswith(('FEMUR','PELVIS')) for n in names[:-1]])
mask=fields<0;raw={};choice=np.argmin(np.where(mask,fields,np.inf),axis=1);choice[~mask.any(1)]=len(names)-1;hasbone=mask[:,bone].any(1);choice[hasbone]=np.argmin(np.where(mask[hasbone]&bone,fields[hasbone],np.inf),axis=1);owners=choice.astype(np.uint8)
# Extract all tets face list with outward orientation. Pair by sorted IDs; exterior owner exact and internal face pairing audit.
faces=np.concatenate([tt[:,[1,2,3]],tt[:,[0,3,2]],tt[:,[0,1,3]],tt[:,[0,2,1]]]);fo=np.tile(owners,4);ft=np.tile(np.arange(len(tt)),4);s=np.sort(faces,axis=1);order=np.lexsort((s[:,2],s[:,1],s[:,0]));s=s[order];faces=faces[order];fo=fo[order];ft=ft[order];uniq,starts,counts=np.unique(s,axis=0,return_index=True,return_counts=True);bd=starts[counts==1];tw=starts[counts==2];f=faces[bd];# orientation tets outward
if (v[f[:,0]]*np.cross(v[f[:,1]],v[f[:,2]])).sum()<0:f=f[:,::-1].copy()
# actual exterior compact separate view + source vertex map
sv,sf=np.unique(f,return_inverse=True);vf=v[sv];sf=sf.reshape(-1,3).astype(np.int32)
sel=tw[fo[tw]!=fo[tw+1]];interfaces=np.vstack([faces[bd],faces[sel]]);io=np.vstack([np.c_[fo[bd],np.full(len(bd),255)],np.c_[fo[sel],fo[sel+1]]]).astype(np.uint8)
from scipy.sparse.csgraph import connected_components
# Fast per-material connectivity using same-owner neighboring tetra faces; each selected face is actual shared facet.
material={};
for a,n in enumerate(names):
 ii=np.flatnonzero(owners==a);same=tw[(fo[tw]==a)&(fo[tw+1]==a)];jj=np.searchsorted(ii,ft[same]);kk=np.searchsorted(ii,ft[same+1]);adj=coo_matrix((np.ones(len(jj)*2),(np.r_[jj,kk],np.r_[kk,jj])),shape=(len(ii),len(ii))).tocsr();ncomp=connected_components(adj,return_labels=False) if len(ii) else 0
 iq=(io==a).any(1);ff=interfaces[iq];ed=np.sort(np.vstack([ff[:,[0,1]],ff[:,[1,2]],ff[:,[0,2]]]),axis=1);_,ec=np.unique(ed,axis=0,return_counts=True)
 material[n]={'tetra':len(ii),'volume_L':float(det[ii].sum()/6*1000),'components':int(ncomp),'boundary_non2_edges':int((ec!=2).sum())}
# Raw source grid containment uses only actual cut interval; uncovered cut endpoints reported separately. No overlap trimming by skin.
clip=(pts[:,2]>=.52)&(pts[:,2]<=1.26);nf,gg=tissue_fields(pts[clip]);invol=phi[clip]<0;raw_bone=(gg<0)[:,bone];raw={'sample_step_mm':step*1000,'within_diagnostic_cut_samples':int(clip.sum()),'raw_bone_bone_overlap':int((raw_bone.sum(1)>1).sum()),'raw_bone_outside_skin':int((raw_bone.any(1)&~invol).sum()),'raw_overlap_all_sources':int(((gg<0).sum(1)>1).sum()),'per_material_outside':{n:int(((gg[:,j]<0)&~invol).sum()) for j,n in enumerate(nf)}}
# Original W141 comparator measurements function copied inline (not source geometry used for generation).
from metrics import metrics,sec
met=metrics(vf,sf);vt=det.sum()/6*1000;secs={};
for n,h in [('hip',.88354),('waist',1.12779),('thigh',.76827)]:
 q=sec(vf,sf,h+1e-6)
 if n=='thigh':q=q[(q[:,:,0]>0).all(1)]
 secs[n]={'width_mm':np.ptp(q[:,:,0])*1000,'depth_mm':np.ptp(q[:,:,1])*1000,'perimeter_mm':np.linalg.norm(q[:,1]-q[:,0],axis=1).sum()*1000}
res={'method':'dual lobe continuous implicit field, new conforming clipped tetra geometry','step_m':step,'surface_metrics':met,'sections':secs,'support':{'tetra_count':len(tt),'nonpositive_tets':int((det<=0).sum()),'vol_L':float(vt),'skin_volume_relative_error':float(abs(vt-met['volume_L'])/met['volume_L']),'faces_more_than_2':int((counts>2).sum()),'internal_same_owner_faces':int(len(tw)-len(sel)),'shared_interface_faces':len(sel),'material':material,'raw':raw}}
np.savez_compressed(P/'candidate-E.npz',exterior_v=vf,exterior_f=sf,tetra_v=v,tetra=tt,tetra_owner=owners,material_names=names,interface_f=interfaces,interface_owner=io,skin_source_index=sv,profile_rows=rows)
(P/'E-results.json').write_text(json.dumps(res,indent=2)+'\n');print(json.dumps(res,indent=2))
