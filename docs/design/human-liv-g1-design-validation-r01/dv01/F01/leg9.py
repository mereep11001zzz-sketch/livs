"""Retain the hip panel and nearest inside corner. Form a turning outer
face on the final 6.8 mm of the lateral leg binding. CP8 IDs unchanged.
"""
import numpy as np
from field import gate,unit

def turning_edge(p,t):
    # Infer the shared ordering from opposed outer/inner triangles.
    delta=t-t[0,::-1]
    choices=np.flatnonzero((np.ptp(delta,1)==0)&(delta[:,0]>len(p)//4))
    if len(p)%2:raise ValueError('Briefs shell has changed')
    n=len(p)//2
    k=next(int(i) for i in choices if np.array_equal(t[i:2*i],t[:i,::-1]+n))
    shell=t[2*k:]
    side=shell[(shell<n).sum(1)==2]
    assert np.all(side[:,:2]<n)
    assert np.array_equal(side[:,2],side[:,1]+n)
    a,b=side[:,:2].T
    assert np.array_equal(np.sort(a),np.sort(b))
    x,y,z=p[:n].T
    aabs=np.abs(x)
    # Work in a narrow, lateral strip only. Fade along the seam itself,
    # preserving both the original inside panel and all central coverage.
    focus=gate(aabs,126.,161.)*gate(np.abs(y-4.),100.,43.)*gate(abs(z-915.),37.,25.)
    ids=np.flatnonzero(focus>0.)
    # Use a signed vertical distance to a locally regressed seam. Direct
    # nearest-segment distance can switch to an adjacent section across
    # a narrow triangle at the cut. Derive each side from its own contour.
    dist=np.zeros(len(ids))
    for sign in (1.,-1.):
        select=(x[a]*sign>104.)&(z[a]<955.)
        edge=a[select]
        mask=sign*x[ids]>0.
        j=ids[mask]
        rel=y[edge]-y[j,None]
        w=np.exp(-(rel/9.7)**2)*gate(np.abs(x[edge]),104.,130.)
        w*=np.linalg.norm(p[edge]-p[b[select]],axis=1).clip(.04,3.8)
        weight=w.sum(1)
        a1=(w*rel).sum(1)
        a2=(w*rel**2).sum(1)
        k=weight*a2-a1**2
        assert k.min()>1.e-7
        height=((w*z[edge]).sum(1)*a2-(w*rel*z[edge]).sum(1)*a1)/k
        dist[mask]=z[j]-height
    # Finite derivative at the edge and zero slope at the body of the
    # cloth. The closure stays a separate, finite-thickness surface.
    move=.87*focus[ids]*np.maximum(0.,1.-dist/6.8)**3
    use=move>1.e-5
    ids=ids[use]
    d=-unit(p[ids]-p[ids+n])*move[use,None]
    return ids,d
