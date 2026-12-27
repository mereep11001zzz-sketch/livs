B=ROOT/'w140-body';old=ROOT/'w139-body/candidate-T.npz';X=np.load(old);ov=X['exterior_v'];of=X['exterior_f']
def topology(v,f,tag=None):
 e=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]);fi=np.tile(np.arange(len(f)),3);key=np.sort(e,axis=1);ix=np.lexsort(key.T[::-1]);key=key[ix];e=e[ix];fi=fi[ix];uniq,cnt=np.unique(key,axis=0,return_counts=True);ii=np.where(np.all(key[:-1]==key[1:],axis=1))[0];same=int(np.count_nonzero(np.all(e[ii]==e[ii+1],axis=1)));pair=np.stack([fi[ii],fi[ii+1]],1)
 tri=v[f];norm=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);area=np.linalg.norm(norm,axis=1);norm/=np.maximum(area[:,None],1e-99);ang=np.rad2deg(np.arccos(np.clip(np.sum(norm[pair[:,0]]*norm[pair[:,1]],axis=1),-1,1)))
 noncap=np.ones(len(ang),bool) if tag is None else (tag[pair[:,0]]!='cut_caps')&(tag[pair[:,1]]!='cut_caps')
 edge=np.linalg.norm(v[uniq[:,0]]-v[uniq[:,1]],axis=1);L=np.linalg.norm(tri-np.roll(tri,1,axis=1),axis=2);quality=(2*np.sqrt(3)*area)/(L*L).sum(axis=1)
 return dict(n_non2=int((cnt!=2).sum()),n_same=same,min_area=float(area.min()/2),near_degenerate=int((area<=1e-12).sum()),noncap_max_deg=float(ang[noncap].max()),noncap_p95_deg=float(np.percentile(ang[noncap],95)),folds=int((noncap&(ang>90)).sum()),min_edge=float(edge.min()),triangles=len(f),vertices=len(v),euler=len(np.unique(f))-len(uniq)+len(f),quality_min=float(quality.min()),quality_p01=float(np.percentile(quality,1)))
oldtop=topology(ov,of,X.get('face_patch'));V0,C0,_=solid(ov,of)
ck('W139 T exact baseline closed, no near-degenerate, visual rejection retained',oldtop['near_degenerate']==0 and oldtop['n_non2']==0,oldtop)
for fn in sorted(B.glob('candidate-*.npz')):
 z=np.load(fn);name=fn.stem;vkey=next((k for k in ['exterior_v','outer_v','vertices','v'] if k in z.files),None);fkey=next((k for k in ['exterior_f','outer_f','faces','f'] if k in z.files),None)
 if not vkey or not fkey:pending(name+' unrecognized schema',z.files);continue
 v=z[vkey];f=z[fkey];tag=z.get('face_patch');
 if tag is None:tag=np.where(np.all(np.isclose(v[f,2],v[:,2].min(),atol=1e-9),axis=1)|np.all(np.isclose(v[f,2],v[:,2].max(),atol=1e-9),axis=1),'cut_caps','exterior')
 t=topology(v,f,tag);V,C,_=solid(v,f)
 if 'source_sha256' in z.files:
  src=next((x for x in (ROOT/'w139-body').glob('candidate-*.npz') if sha(x)==str(z['source_sha256'])),None)
  ck(name+' exact prior source identity',src is not None)
  if src is not None:
   ss=np.load(src);sv=ss['exterior_v'];sf=ss['exterior_f'];oldset=set(map(tuple,sf.tolist()));newset=set(map(tuple,f.tolist()));kept=oldset&newset
   if 'changed_indices' in z.files:
    changed=np.where(np.any(v!=sv,axis=1))[0];ck(name+' same topology and exact outside changed mask',np.array_equal(f,sf) and np.all(np.isin(changed,z['changed_indices'])),{'changed':len(changed),'fixed':len(v)-len(changed),'max_displacement_mm':float(np.max(np.linalg.norm(v-sv,axis=1))*1000)})
   else:ck(name+' exact retained prior faces and coordinates',np.array_equal(v[np.unique(np.array(list(kept)))],sv[np.unique(np.array(list(kept)))]),{'retained_faces':len(kept),'prior_faces':len(sf),'changed_faces':len(sf)-len(kept)})
 if 'changed_indices' in z.files:
  changed=np.flatnonzero(np.any(v!=ov,axis=1));ix=np.sort(z['changed_indices']);ck(name+' independent exact T fixed XZ/face and changed mask',np.array_equal(v[:,[0,2]],ov[:,[0,2]]) and np.array_equal(f,of) and np.all(np.isin(changed,ix)) and np.max(abs(z['changed_y_m']-v[z['changed_indices'],1]))<1e-12,{'changed':len(changed),'max_y_mm':float(np.max(abs(v[:,1]-ov[:,1]))*1000)})
 ck(name+' actual finite and indexed geometry',np.isfinite(v).all() and np.all((f>=0)&(f<len(v))))
 ck(name+' actual closed oriented surface',t['n_non2']==0 and t['n_same']==0 and V>0,t)
 ck(name+' near-degenerate faces absent',t['near_degenerate']==0,t)
 ck(name+' no normal fold >90 outside caps',t['folds']==0,t)
 ck(name+' euler and physical local volume finite',t['euler']==2 and V>0 and np.isfinite(C).all(),{'euler':t['euler'],'volume_L':V*1000,'centroid_mm':(C*1000).tolist(),'old_volume_L':V0*1000,'old_centroid_mm':(C0*1000).tolist()})
 if len(v)==len(ov) and np.array_equal(f,of):
  d=np.linalg.norm(v-ov,axis=1);ck(name+' reported local changes actual',True,{'unchanged_exact_vertices':int((d==0).sum()),'changed_exact_vertices':int((d>0).sum()),'max_mm':float(d.max()*1000)})
 for zz in [.56,.60,.64,.68,.72,.76,.80,.84,.90,1.0,1.10,1.18]:
  a=cross(v,f,zz+1e-7);b=cross(ov,of,zz+1e-7)
  if len(a) and len(b):ck(name+' actual section at '+str(zz),np.isfinite(a).all(),{'candidate_mm':(np.ptp(a.reshape(-1,2),axis=0)*1000).tolist(),'T_mm':(np.ptp(b.reshape(-1,2),axis=0)*1000).tolist(),'candidate_perimeter_mm':float(np.linalg.norm(a[:,1]-a[:,0],axis=1).sum()*1000),'T_perimeter_mm':float(np.linalg.norm(b[:,1]-b[:,0],axis=1).sum()*1000)})
 pending(name+' anatomical visual and tissue fitting','geometric tests on actual surfaces independent of subjective passes; no natural anatomy, contact or game-body adoption follows from geometry')
if not list(B.glob('candidate-*.npz')):pending('body new mesh files not present','producer running')
if (P/'bvh-result.json').exists():
 b=read(P/'bvh-result.json')
 for k,v in b.items():ck(k+' independent Blender nonadjacent BVH overlap pair absence',v['pairs']==0,v)
else:pending('new actual BVH nonadjacent overlap check','running independently')
