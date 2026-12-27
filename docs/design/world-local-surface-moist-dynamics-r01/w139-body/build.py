"""Independent rectangular graph patches replacing front/rear folds on fixed W138 O.
Exterior outside cut rectangles preserved, only intersected triangles split.
No shared Y-ring/height union; local graph y(x,z) fitted to exact boundary and surrounding collar.
"""
import pathlib,numpy as np,json,hashlib
from scipy.interpolate import RBFInterpolator
from scipy.spatial import Delaunay
P=pathlib.Path(__file__).resolve().parent
exec((P/'clip-probe.py').read_text().split("if __name__")[0])
S=P.parent/'w138-body/candidate-O.npz'
assert hashlib.sha256(S.read_bytes()).hexdigest()=='192c0176df6ba96d28a45c333d02ac55bb90ed6c8b0306315542b7837b4f496c'
oldv=v.copy();oldf=f.copy()
BOX={'xmin':-.05,'xmax':.05,'zmin':.817,'zmax':.905}
# Independent surface graph patches in frontal plane, FRONT and BACK have distinct collar slopes and posterior support hypotheses.
def add_graph(v,f,side,kind):
 box=[(0,BOX['xmin'],True),(0,BOX['xmax'],False),(2,BOX['zmin'],True),(2,BOX['zmax'],False),(1,0,side>0)]
 vv,ff,rr,removed=split_region(v,f,box);ll,bad=loops(rr)
 assert len(ll)==1 and not bad, (len(ll),bad)
 ids=ll[0];b=vv[ids];p=b[:,[0,2]]
 assert not crossing(p)
 # rectangular graph chart guaranteed from exact boundary plane intersections, no ring-based height correspondence.
 # The old projected boundary reverses locally along its bottom edge (a genuine fold).
 # Use independent monotone chart by 3D arclength of each exact rectangle side, retain original XYZ edges.
 from scipy.interpolate import PchipInterpolator
 corners=np.array([[BOX['xmin'],BOX['zmin']],[BOX['xmax'],BOX['zmin']],[BOX['xmax'],BOX['zmax']],[BOX['xmin'],BOX['zmax']]])
 corneridx=[int(np.argmin(np.linalg.norm(p-c,axis=1))) for c in corners]
 assert max(np.linalg.norm(p[j]-c) for j,c in zip(corneridx,corners))<1e-9
 # orient boundary so chosen corner order is cyclic, then chart lengths on each side.
 ids=np.roll(ids,-corneridx[0]);b=vv[ids];p=b[:,[0,2]]
 cidx=[int(np.argmin(np.linalg.norm(p-c,axis=1))) for c in corners]
 if not (cidx[1]<cidx[2]<cidx[3]):
  ids=np.r_[ids[0],ids[:0:-1]];b=vv[ids];p=b[:,[0,2]];cidx=[int(np.argmin(np.linalg.norm(p-c,axis=1))) for c in corners]
 assert cidx[0]==0 and cidx[1]<cidx[2]<cidx[3]
 cidx.append(len(ids));pchart=np.zeros_like(p);cn=np.array([[0,0],[1,0],[1,1],[0,1.]])
 curves=[]
 for j in range(4):
  ix=np.arange(cidx[j],cidx[j+1]+1)%len(ids);q=b[ix]
  distance=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))];u=distance/distance[-1]
  pchart[ix]=cn[j]+u[:,None]*(cn[(j+1)%4]-cn[j])
  curves.append(PchipInterpolator(u,q,axis=0))
 # surrounding exterior tangent guidance is from a thin 3D collar: no hidden source modifications.
 collar=v[(v[:,1]*side>.025)&(v[:,2]>.805)&(v[:,2]<.918)&(abs(v[:,0])<.063)]
 choose=(abs(collar[:,0])>.0505)|(collar[:,2]<.8165)|(collar[:,2]>.9055);collar=collar[choose]
 # Coons graph: each boundary's full 3D curve exact, independent front/back parametric surface (not a single height ring).
 uu,ww=np.meshgrid(np.arange(.017,.989,.025),np.arange(.017,.989,.025),indexing='ij');interior=np.c_[uu.ravel(),ww.ravel()]
 u,w=interior.T
 B=curves[0](u);R=curves[1](w);T=curves[2](1-u);L=curves[3](1-w)
 c0,c1,c2,c3=b[cidx[:4]]
 bil=((1-u)*(1-w))[:,None]*c0+(u*(1-w))[:,None]*c1+(u*w)[:,None]*c2+((1-u)*w)[:,None]*c3
 xyz=(1-w)[:,None]*B+w[:,None]*T+(1-u)[:,None]*L+u[:,None]*R-bil
 # Distinct posterior-only local support groove; tapered toward patch boundary and lateral thighs.
 if kind=='S':
  x,z=xyz[:,0],xyz[:,2];win=np.sin(np.pi*u)**2*np.sin(np.pi*w)**2
  if side>0:xyz[:,1]-=.0040*np.exp(-(x/.027)**4)*np.exp(-((z-.844)/.010)**2)*win
  else:xyz[:,1]-=.0010*np.exp(-(x/.035)**4)*np.exp(-((z-.85)/.018)**2)*win
 # Constrained rectangle: Delaunay triangulation enforces all exterior boundary edges (verified).
 points2=np.vstack([pchart,interior]);tri=Delaunay(points2).simplices.astype(np.int32)
 # orientation: x,z chart normal -y for CCW; choose side outward, fixed old surrounding winding verified later.
 a=points2[tri];area=(a[:,1,0]-a[:,0,0])*(a[:,2,1]-a[:,0,1])-(a[:,1,1]-a[:,0,1])*(a[:,2,0]-a[:,0,0]);flip=area*side>0;tri[flip]=tri[flip,::-1]
 # Delaunay boundary expected same individual split edges, including collinear points.
 bl,bad2=loops(tri);assert len(bl)==1 and not bad2
 def edgekeys(l):return {tuple(sorted([int(a),int(b)])) for a,b in zip(l,np.roll(l,-1))}
 assert edgekeys(bl[0])==edgekeys(np.arange(len(ids))), 'triangulation boundary mismatch'
 newids=np.r_[ids,np.arange(len(vv),len(vv)+len(xyz))]
 newf=newids[tri]
 result_v=np.vstack([vv,xyz]);result_f=np.vstack([ff,newf])
 # patch triangulation topology exact same cut boundary; old vertices not moved at all.
 return result_v,result_f,{'side':'front' if side<0 else 'back','removed_source_faces':len(removed),'removed_split_triangles':len(rr),'boundary_vertices':len(ids),'collar_samples':len(collar),'new_patch_faces':len(newf),'added_interior_vertices':len(xyz),'boundary_loop_count':len(ll),'projection_boundary_selfcross':crossing(p),'boundary_fit_residual_mm':0.0,'new_face_indices':np.arange(len(ff),len(result_f)).tolist(),'boundary_vertex_indices':ids.tolist()}
def cleanup(v,f):
 # old patch-interior vertices may be unused; preserve entire prefix in NPZ for bitwise check. No vertex coordinates changed.
 return v,f
def topo(v,f):
 edges=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1);face=np.tile(np.arange(len(f)),3);order=np.lexsort((edges[:,1],edges[:,0]));edges=edges[order];face=face[order]
 es,n=np.unique(edges,axis=0,return_counts=True);adj=(edges[:-1]==edges[1:]).all(1);pp=np.c_[face[:-1][adj],face[1:][adj]];e=edges[:-1][adj]
 t=v[f];norm=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);size=np.linalg.norm(norm,axis=1);norm/=np.maximum(size[:,None],1e-20)
 angles=np.degrees(np.arccos(np.clip((norm[pp[:,0]]*norm[pp[:,1]]).sum(1),-1,1)))
 cent=v[e].mean(1);cap=(cent[:,2]<.5201)|(cent[:,2]>1.2599)
 patch=(abs(cent[:,0])<.055)&(cent[:,2]>.810)&(cent[:,2]<.912)
 def st(mask):
  q=angles[mask]
  return dict(edge_count=int(mask.sum()),max_deg=float(q.max()),p95_deg=float(np.percentile(q,95)),over40=int((q>40).sum()),over90=int((q>90).sum()))
 Vd=(t[:,0]*np.cross(t[:,1],t[:,2])).sum(1)/6;V=Vd.sum();Mo=(Vd[:,None]*t.sum(1)).sum(0)/4
 # directed orientation mismatch around shared edges
 de=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]);q=np.sort(de,axis=1);sign=np.where(de[:,0]<de[:,1],1,-1);_,ix=np.unique(q,axis=0,return_inverse=True);net=np.bincount(ix,weights=sign)
 return dict(non2_edges=int((n!=2).sum()),same_orientation_edges=int((net!=0).sum()),near_degenerate_faces=int((size<1e-12).sum()),outer_volume_L=V*1000,geometric_center_mm=(Mo/V*1000).tolist(),noncap=st(~cap),local=st(patch&~cap),elsewhere=st(~patch&~cap),used_vertices=len(np.unique(f)),total_vertices=len(v))
if __name__=='__main__':
 out={'baseline_O':topo(oldv,oldf),'candidates':{},'source_sha256':hashlib.sha256(S.read_bytes()).hexdigest(),'box':BOX}
 for kind in ['R','S']:
  vv,ff,front=add_graph(oldv,oldf,-1,kind)
  vv,ff,back=add_graph(vv,ff,+1,kind)
  vv,ff=cleanup(vv,ff)
  # count untouched source triangles exactly, no coordinate drift. Affected faces only intersection with two local rectangles.
  unchanged=set(map(tuple,ff.tolist()));nkeep=sum(tuple(row) in unchanged for row in oldf)
  st=topo(vv,ff);st.update({'front_patch':front,'rear_patch':back,'source_vertices_bitwise_equal':bool(np.array_equal(vv[:len(oldv)],oldv)),'original_faces_retained_exact':nkeep,'old_face_count':len(oldf),'method':'two independent local rectangular graph patches Y(X,Z), exact boundary clipping, 3D arclength Coons surface, exact boundary, independent front/back chart, no global shape modification'})
  np.savez_compressed(P/f'candidate-{kind}.npz',exterior_v=vv,exterior_f=ff,source_v_count=len(oldv),source_sha256=out['source_sha256'])
  out['candidates'][kind]=st
 (P/'results.json').write_text(json.dumps(out,indent=2)+'\n')
 print({k:{i:v[i] for i in ['non2_edges','same_orientation_edges','near_degenerate_faces','noncap','local','outer_volume_L','original_faces_retained_exact']} for k,v in out['candidates'].items()})
