from common import *
import numpy as np,sys
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
r=[]
D=ROOT/'w142-body'
def edges(f):
  e=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]); g=np.sort(e,axis=1); n=int(f.max()+1)
  code=g[:,0].astype(np.int64)*n+g[:,1];ix=np.argsort(code);return e[ix],code[ix],np.tile(np.arange(len(f)),3)[ix]
def section(v,f,h):
  # intersection endpoints identified by the exact original edge, not rounded coordinates
  t=v[f];d=t[:,:,2]-h;m=(d.min(1)<0)&(d.max(1)>0)
  t=t[m];d=d[m];ff=f[m];pts=[];links=[]
  for i,j in [(0,1),(1,2),(2,0)]:
    sel=(d[:,i]*d[:,j])<0;pt=t[sel,i]+(t[sel,j]-t[sel,i])*(-d[sel,i]/(d[sel,j]-d[sel,i]))[:,None]
    pts.append(pt); links.append(np.c_[np.where(sel)[0],np.sort(ff[sel][:,[i,j]],axis=1)])
  if not pts:return 0,[],0.
  pts=np.concatenate(pts);links=np.concatenate(links);order=np.argsort(links[:,0]);pts=pts[order];links=links[order]
  assert len(pts)==len(t)*2
  p=pts.reshape(-1,2,3);e=links[:,1:];u,inv=np.unique(e,axis=0,return_inverse=True);adj=inv.reshape(-1,2)
  G=coo_matrix((np.ones(len(adj)*2),(np.r_[adj[:,0],adj[:,1]],np.r_[adj[:,1],adj[:,0]])),shape=(len(u),len(u))).tocsr()
  n,label=connected_components(G);c=label[adj[:,0]];perims=[float(np.linalg.norm(x[:,0]-x[:,1],axis=1).sum()*1000) for q in range(n) if len(x:=p[c==q])]
  return n,[(p[c==q],perims[q]) for q in range(n)],max(abs(np.asarray(G.sum(1)).ravel()-2))
def surface(v,f,label):
  ck(r,label+' valid finite indices',np.isfinite(v).all() and f.min()>=0 and f.max()<len(v))
  t=v[f];N=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);a=np.linalg.norm(N,axis=1);V=np.einsum('ij,ij->i',t[:,0],np.cross(t[:,1],t[:,2])).sum()/6
  ck(r,label+' positive signed volume',V>0,V)
  ck(r,label+' degeneracy',np.all(a>=1e-12),{'min_double_area':float(a.min()),'under_threshold':int((a<1e-12).sum())})
  e,code,fi=edges(f);u,start,cnt=np.unique(code,return_index=True,return_counts=True)
  ck(r,label+' manifold edge counts',np.all(cnt==2),{'non2':int((cnt!=2).sum())})
  k=start[cnt==2];ck(r,label+' opposed adjacent face winding',np.all(e[k]==e[k+1,::-1]))
  uu=N/np.maximum(a[:,None],1e-30);theta=np.degrees(np.arccos(np.clip((uu[fi[k]]*uu[fi[k+1]]).sum(1),-1,1)))
  z=v[e[k]].mean(1)[:,2];sel=(z>.525)&(z<1.255)
  ck(r,label+' noncap normal angle',not np.any(theta[sel]>40),{'max':float(theta[sel].max()),'gt40':int((theta[sel]>40).sum())})
  adj=coo_matrix((np.ones(len(k)*2),(np.r_[fi[k],fi[k+1]],np.r_[fi[k+1],fi[k]])),shape=(len(f),len(f))).tocsr()
  ck(r,label+' connected skin',connected_components(adj,return_labels=False)==1)
  for h,want in [(0.751,2),(.765,2),(.778,2),(.790,2),(.7913,2),(.797,1),(.8017,1),(.8081,1),(.8199,1),(.8402,1),(.8801,1)]:
    n,parts,bad=section(v,f,h+1e-8)
    ck(r,label+f' heldout cut {h:.4f}m',n==want and bad==0,{'loops':int(n),'expected':want,'max_bad_degree':float(bad),'perimeters_mm':[x[1] for x in parts]})
  for name,h,vals in [('hip',.88354,[347.26,259.65,None]),('waist',1.12779,[273.24,None,785.84]),('thigh',.76827,[177.35,184.25,570.27])]:
    n,parts,bad=section(v,f,h+1e-6)
    if name=='thigh':parts=[x for x in parts if x[0].mean((0,1))[0]>0]
    p=np.concatenate([x[0] for x in parts]);vals2=[np.ptp(p[:,:,0])*1000,np.ptp(p[:,:,1])*1000,sum(x[1] for x in parts)]
    for i,(got,ref) in enumerate(zip(vals2,vals)):
      if ref:
        tol=ref*.05 if i==2 else max(8.,ref*.05)
        ck(r,label+f' {name} dim {i}',abs(got-ref)<=tol,{'actual_mm':float(got),'target_mm':ref,'tol':tol})
  return V
old=np.load(ROOT/'w141-body/compact-D.npz');Vd=surface(old['exterior_v'],old['exterior_f'],'W141-D comparison')
p=Path(sys.argv[1]) if len(sys.argv)>1 else D/'candidate-E.npz';e=np.load(p);v=e['exterior_v'];f=e['exterior_f'];V=surface(v,f,p.stem)
if 'tetra_v' not in e.files:
  unknown(r,'preview material ownership','full candidate pending');write('body-preview',r);sys.exit(0)
tv=e['tetra_v'];tet=e['tetra'];o=e['tetra_owner'];names=e['material_names'];n=len(tv);t=e['interface_f'];owners=e['interface_owner'];sv=e['skin_source_index']
ck(r,'exact skin vertex-index source',np.array_equal(v,tv[sv]))
ck(r,'tetra fields valid finite and assigned',np.isfinite(tv).all() and tet.min()>=0 and tet.max()<n and o.min()>=0 and o.max()<len(names) and len(o)==len(tet))
# Determinants independent via scalar triple product in chunks.
vol=np.empty(len(tet),np.float64)
for b in range(0,len(tet),100000):
    a=tv[tet[b:b+100000]];x=a[:,1]-a[:,0];y=a[:,2]-a[:,0];z=a[:,3]-a[:,0];vol[b:b+len(a)]=(x*np.cross(y,z)).sum(1)/6
ck(r,'positive tetra volume',np.all(vol>0),{'nonpositive':int((vol<=0).sum()),'min':float(vol.min())})
ck(r,'exact volume closure relative 0.2%',abs(vol.sum()-V)/V<=.002,{'tetra_volume_L':float(vol.sum()*1000),'skin_volume_L':float(V*1000),'relative':float(abs(vol.sum()-V)/V)})
# Compact uint64 sorted face keys. Each face represented by exactly its three global IDs.
def facekey(ff):
    ff=np.sort(ff.astype(np.int64),axis=1)
    return (ff[:,0]*n+ff[:,1])*n+ff[:,2]
assert n**3<2**63
nf=len(tet);codes=np.empty(nf*4,np.int64)
for k,ix in enumerate([[1,2,3],[0,2,3],[0,1,3],[0,1,2]]):
    codes[k*nf:(k+1)*nf]=facekey(tet[:,ix])
order=np.argsort(codes);codes=codes[order];tt=order%nf;oo=o[tt]
u,k,c=np.unique(codes,return_counts=True,return_index=True)
ck(r,'no overpaired tetra faces',c.max()<=2,{'max_incidence':int(c.max()),'over2':int((c>2).sum())})
ext=k[c==1];pair=k[c==2];skey=facekey(sv[f]);ck(r,'external exact same tetra boundary triangles',np.array_equal(np.sort(skey),np.sort(codes[ext])))
cross=pair[oo[pair]!=oo[pair+1]]
fcode=np.concatenate([codes[ext],codes[cross]])
fown=np.concatenate([np.c_[oo[ext],np.full(len(ext),255)],np.c_[oo[cross],oo[cross+1]]])
a1=np.argsort(fcode);a2=np.argsort(facekey(t));ck(r,'all material interface triangles and unordered owner pairs exact',np.array_equal(fcode[a1],facekey(t)[a2]) and np.array_equal(np.sort(fown[a1],axis=1),np.sort(owners[a2],axis=1)),{'expected':len(fcode),'actual':len(t)})
# Material family per-face closure, independent face connectivity graph.
for k,name in enumerate(names):
  ff=t[(owners==k).any(1)];ed,ec,_=edges(ff);_,counts=np.unique(ec,return_counts=True)
  ck(r,str(name)+' material manifold boundary',np.all(counts==2),{'non2_edges':int((counts!=2).sum())})
  ix=pair[(oo[pair]==k)&(oo[pair+1]==k)];ids=np.flatnonzero(o==k);a=np.searchsorted(ids,tt[ix]);b=np.searchsorted(ids,tt[ix+1]);g=coo_matrix((np.ones(len(a)*2),(np.r_[a,b],np.r_[b,a])),shape=(len(ids),len(ids))).tocsr();c=connected_components(g,return_labels=False)
  ck(r,str(name)+' material face-connected',c==1,{'components':int(c),'tetra':int(len(ids)),'volume_L':float(vol[ids].sum()*1000)})
# Raw field tests need direct independent sample evaluation, not merely exact partition.
unknown(r,'raw anatomical proxy fit','candidate export is tetra partition; source masks not independently sampled here')
unknown(r,'skin BVH and visual','separate independent Blender and matched-view review records')
unknown(r,'complete body adoption','local static diagnostic only; no joints, movement, other body types or adopted style comparison')
write(sys.argv[2] if len(sys.argv)>2 else 'body',r)
