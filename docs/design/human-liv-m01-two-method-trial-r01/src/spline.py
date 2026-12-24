"""A only. Cubic B-spline curve network to Bézier spans, edited by a live point net.

On a regular face the four interior Bézier coefficients use the tensor
[2/3, 1/3] stencil. Edge and corner coefficients are shared averages. A small
Hermite interpolation term moves corners and their handles together. This
preserves first derivatives on the regular network without interpolating every
sample of the input sections. Irregular junctions need separate normal checks.
"""
import numpy as np
from scipy.sparse import coo_matrix, csr_matrix


def scatter(dst,src,w,shape):
    return coo_matrix((np.asarray(w).ravel(),(np.asarray(dst).ravel(),
                       np.asarray(src).ravel())),shape=shape).tocsr()


def bezier(q,nv,pull=.42):
    n=len(q)
    k=np.arange(n*4).reshape(n,4)
    seq=np.concatenate([q,np.roll(q,-1,1),np.roll(q,-2,1),np.roll(q,-3,1)],axis=1)
    inside=scatter(np.tile(k,(1,4)), seq,np.tile(np.repeat([4.,2.,1.,2.],4)/9,(n,1)),(4*n,nv))
    identity=scatter(k,q,np.ones_like(k),(4*n,nv))
    avg=scatter(q,k,1./np.bincount(q.ravel())[q],(nv,n*4))@inside
    center=avg[q.ravel()]
    # Pair both handles along each edge, joining directed end points exactly.
    e=np.stack([q,np.roll(q,-1,1)],axis=-1).reshape(-1,2)
    lookup={(int(i),int(j)):k for k,(i,j) in enumerate(e)}
    opp=np.array([lookup[j,i] for i,j in e]).reshape(n,4)
    following=(opp//4*4+(opp+1)%4).ravel()
    preceding=np.roll(opp,1,axis=1).ravel()
    right=(inside+inside[following])*.5
    left=(inside+inside[preceding])*.5
    change=(identity-center)*pull
    # Assign each span's sixteen coefficients in row-major order.
    rows=[None]*16
    for corner,(r,c) in enumerate(((0,0),(0,3),(3,3),(3,0))):
        rows[4*r+c]=(center+change)[corner::4]
        rr,cc=(1 if r==0 else 2),(1 if c==0 else 2)
        rows[4*rr+cc]=(inside+change)[corner::4]
        a,b=(right,left) if corner%2==0 else (left,right)
        rows[4*r+cc]=(a+change)[corner::4]
        rows[4*rr+c]=(b+change)[corner::4]
    return rows


def bernstein(t):
    u=1-t
    return np.array([u**3,3*t*u*u,3*u*t*t,t**3])


def weights(q,nv,n=5):
    rows=bezier(q,nv)
    # Common vertex indices at all span boundaries. Interiors are unique.
    grid=np.full((len(q),n+1,n+1),-1,dtype=np.int32)
    grid[:,[0,0,n,n],[0,n,n,0]]=q
    loc={}
    cursor=nv
    for f,(a,b,c,d) in enumerate(q):
        for i,j,slot in [(a,b,grid[f,0,:]),(b,c,grid[f,:,n]),(d,c,grid[f,n,:]),(a,d,grid[f,:,0])]:
            if (i,j) not in loc:
                edge=np.arange(cursor,cursor+n-1)
                loc[i,j]=edge
                loc[j,i]=edge[::-1]
                cursor+=n-1
            slot[1:-1]=loc[i,j]
    size=len(q)*(n-1)**2
    grid[:,1:n,1:n]=np.arange(cursor,cursor+size).reshape(len(q),n-1,n-1)
    cursor+=size
    seen=np.zeros(cursor,dtype=bool)
    rr,cc,dd=[],[],[]
    for r in range(n+1):
        for c in range(n+1):
            dst=grid[:,r,c]
            # On shared edges only one patch writes the common value.
            u,idx=np.unique(dst,return_index=True)
            idx=idx[~seen[u]]
            if not len(idx):
                continue
            coeff=np.outer(bernstein(r/n),bernstein(c/n)).ravel()
            mat=sum(row*b for row,b in zip(rows,coeff) if b)
            co=mat[idx].tocoo()
            rr.append(dst[idx][co.row])
            cc.append(co.col)
            dd.append(co.data)
            seen[dst[idx]]=True
    assert np.all(seen)
    shape=cursor,nv
    m=scatter(*(np.concatenate(a) for a in [rr,cc,dd]),shape)
    m.eliminate_zeros()
    assert np.max(abs(m.sum(1)-1))<1.e-10
    # Ragged weights become attribute columns for Geometry Nodes sample-by-index.
    lens=np.diff(m.indptr)
    width=int(lens.max())
    buckets=np.arange(m.nnz)-np.repeat(m.indptr[:-1],lens)
    index=np.zeros((cursor,width),np.int32)
    factor=np.zeros_like(index,dtype=np.float32)
    idx=np.repeat(np.arange(cursor),lens)
    index[idx,buckets]=m.indices
    factor[idx,buckets]=m.data
    faces=np.stack([grid[:,:-1,:-1],grid[:,:-1,1:],grid[:,1:,1:],grid[:,1:,:-1]],axis=-1)
    return m,index,factor,faces.reshape(-1,4)
