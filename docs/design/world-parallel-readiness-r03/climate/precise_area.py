"""Integrate exact Voronoi halfspaces in z-longitude coordinates, split at analytic knots."""
import numpy as np, math, json,hashlib
from pathlib import Path
from scipy.spatial import SphericalVoronoi
from scipy.sparse import coo_matrix
from numpy.polynomial.legendre import leggauss
from run import geometry,unit
P=Path(__file__).parent
H,W=150,300;R=1250000.;N=H*W;DL=2*np.pi/W;DZ=2/H;TAREA=DL*DZ
def roots(a,b,c):
    # a cos(l)+b sin(l)+c=0
    mag=np.hypot(a,b)
    if mag<1e-14 or abs(c)>mag+1e-14:return []
    phi=np.arctan2(b,a);off=np.arccos(np.clip(-c/mag,-1,1))
    return [(phi+off+np.pi)%(2*np.pi)-np.pi,(phi-off+np.pi)%(2*np.pi)-np.pi]
def calculate(level,q):
    m=geometry(level,R);p=m['p'];nn=len(p);sv=SphericalVoronoi(p);sv.sort_vertices_of_regions()
    neighbors=[[] for _ in p]
    for a,b in zip(m['a'],m['b']):neighbors[a].append(b);neighbors[b].append(a)
    zl=1-DZ*(np.arange(H)+1);zu=zl+DZ
    gx,gw=leggauss(q);ra=[];ca=[];va=[]
    for j in range(nn):
        v=sv.vertices[sv.regions[j]]
        ns=unit(p[j]-p[neighbors[j]])
        north=np.all(ns[:,2]>=-1e-14);south=np.all(ns[:,2]<=1e-14)
        # Exact latitude extrema on minor great circle edges.
        ext=list(v[:,2])
        for a,b in zip(v,np.roll(v,-1,axis=0)):
            n=unit(np.cross(a,b));z=np.array([0.,0.,1.]);proj=z-n[2]*n
            if np.linalg.norm(proj)<1e-14:continue
            for e in [unit(proj),-unit(proj)]:
                if np.dot(np.cross(a,e),n)>=-1e-12 and np.dot(np.cross(e,b),n)>=-1e-12:ext.append(e[2])
        zmax=1 if north else max(ext); zmin=-1 if south else min(ext)
        rows=np.where((zu>zmin-1e-12)&(zl<zmax+1e-12))[0]
        if north or south: cols=np.arange(W)
        else:
            ls=np.sort(np.arctan2(v[:,1],v[:,0]));diff=np.diff(np.r_[ls,ls[0]+2*np.pi]);k=np.argmax(diff)
            start=ls[(k+1)%len(ls)];length=2*np.pi-diff[k];mid=-np.pi+DL*(np.arange(W)+.5)
            d=(mid-start)% (2*np.pi)
            cols=np.where((d<=length+DL)|(d>=2*np.pi-DL))[0]
        knots=list(np.arctan2(v[:,1],v[:,0]))
        # All edge/latitude crossings; all edge switches occur at actual Voronoi vertices.
        zkn=np.unique(np.r_[zl[rows],zu[rows]])
        for a,b,c in ns:
            if abs(c)<1e-14:knots.extend(roots(a,b,0))
            else:
                for z in zkn:
                    if abs(z)<1-1e-13:knots.extend(roots(a,b,c*z/np.sqrt(1-z*z)))
        knots=np.unique(np.around(knots,14))
        pos=ns[:,2]>1e-14;neg=ns[:,2]<-1e-14;zero=~(pos|neg)
        for k in cols:
            ll=-np.pi+k*DL;rr=ll+DL
            cut=np.r_[ll,knots[(knots>ll+1e-14)&(knots<rr-1e-14)],rr];cut.sort()
            half=np.diff(cut)/2;mid=(cut[1:]+cut[:-1])/2
            l=(mid[:,None]+half[:,None]*gx).ravel();wt=(half[:,None]*gw).ravel()
            xy=np.cos(l[:,None])*ns[:,0]+np.sin(l[:,None])*ns[:,1]
            low=np.max(-xy[:,pos]/ns[pos,2],axis=1) if np.any(pos) else np.full(len(l),-np.inf)
            high=np.min(-xy[:,neg]/ns[neg,2],axis=1) if np.any(neg) else np.full(len(l),np.inf)
            good=np.all(xy[:,zero]>=-1e-13,axis=1)
            def zval(t):
                out=np.sign(t);ok=np.isfinite(t);out[ok]=t[ok]/np.hypot(1,t[ok]);return out
            lo=zval(low);hi=zval(high)
            lengths=np.maximum(0,np.minimum(hi[:,None],zu[rows])-np.maximum(lo[:,None],zl[rows]))
            areas=(wt*good)@lengths/TAREA
            hits=areas>1e-14;ra.extend((rows[hits]*W+k).tolist());ca.extend([j]*int(np.sum(hits)));va.extend(areas[hits].tolist())
        if j%300==0: print('progress',level,q,j,flush=True)
    Q=coo_matrix((va,(ra,ca)),shape=(N,nn)).tocsr()
    A=m['A']/(R*R*TAREA);col=np.asarray(Q.sum(0)).ravel();row=np.asarray(Q.sum(1)).ravel()
    f=1+.25*p[:,0]-.17*p[:,1]+.15*p[:,2]+.21*p[:,0]*p[:,1]
    f2=np.where(p@np.array([-.97,.08,.2])>.91,3.,.4)
    # Exact target mean via separable high-order quadrature on equal area raster; same analytic field as R02.
    # For x/y average: integral sqrt(1-z²) dz and mean cosine/sine. xy uses (1-z²) sin(2lon)/2.
    def primitive(z):return .5*(z*np.sqrt(np.maximum(0,1-z*z))+np.arcsin(np.clip(z,-1,1)))
    s=(primitive(zu)-primitive(zl))/DZ
    l=-np.pi+DL*np.arange(W);r=l+DL
    x=s[:,None]*(np.sin(r)-np.sin(l))[None,:]/DL
    y=s[:,None]*(np.cos(l)-np.cos(r))[None,:]/DL
    z=(zu+zl)[:,None]/2
    xy=(1-(zu**3-zl**3)/(3*DZ))[:,None]*(np.cos(2*l)-np.cos(2*r))[None,:]/(4*DL)
    exact=(1+.25*x-.17*y+.15*z+.21*xy).ravel()
    r=dict(level=level,q=q,source_cells=nn,nnz=Q.nnz,column_rel_max=float(np.max(abs(col-A)/A)),row_abs_max=float(np.max(abs(row-1))),min_weight=float(Q.data.min()),smooth_global=float(abs(np.sum(Q@f)-A@f)/abs(A@f)),discontinuous_global=float(abs(np.sum(Q@f2)-A@f2)/abs(A@f2)),analytic_target_l2=float(np.linalg.norm(Q@f-exact)/np.linalg.norm(exact-1)))
    # matched dropped overlap control; no redistribution.
    Qbad=Q.copy();ix=np.argmax(Qbad.data);Qbad.data[ix]=0
    r['missing_overlap_row_error']=float(np.max(abs(np.asarray(Qbad.sum(1)).ravel()-1)))
    path=P/f'area-lev{level}-q{q}.npz'
    np.savez_compressed(path,indices=Q.indices,indptr=Q.indptr,weights=Q.data,shape=Q.shape,source_centers=p,source_area_m2=m['A'],target_area_m2=R*R*TAREA)
    return r,Q
def main():
    out={'method':'analytic halfspace latitude bounds at longitude; split at vertex and edge-latitude crossings; Gauss-Legendre integral; no balancing','runs':[],'checks':[],'qualified_global':False}
    def ck(n,b,v):out['checks'].append(dict(name=n,passed=bool(b),evidence=v))
    for lev in [2,3,4]:
        a,Q=calculate(lev,8);b,S=calculate(lev,16);d=Q-S;delta=float(abs(d).max()) if d.nnz else 0.;b['quadrature_weight_delta_linf']=delta
        out['runs'] += [a,b]
        for key,threshold in [('column_rel_max',1e-9),('row_abs_max',1e-10),('smooth_global',1e-10),('discontinuous_global',1e-10)]:
            ck(str(lev)+'-'+key,b[key]<threshold,b[key])
        ck(str(lev)+'-quadrature',delta<1e-8,delta);ck(str(lev)+'-positive',b['min_weight']>=0,b['min_weight']);ck(str(lev)+'-matched-dropped',b['missing_overlap_row_error']>1e-3,b['missing_overlap_row_error'])
        print('RESULT',b,flush=True)
    out['passed']=sum(x['passed'] for x in out['checks']);out['failed']=len(out['checks'])-out['passed'];(P/'AREA-RESULTS.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
