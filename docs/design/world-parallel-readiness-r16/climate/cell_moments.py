"""Independent spherical Voronoi polygon quadrature via normalized flat triangles.
7-point degree-5 Dunavant formula and exact radial-projection Jacobian.
"""
import numpy as np
# weights normalized to 1/2 reference triangle area
B=np.array([[1/3,1/3,1/3],[.059715871789770,.470142064105115,.470142064105115],[.470142064105115,.059715871789770,.470142064105115],[.470142064105115,.470142064105115,.059715871789770],[.797426985353087,.101286507323456,.101286507323456],[.101286507323456,.797426985353087,.101286507323456],[.101286507323456,.101286507323456,.797426985353087]])
W=.5*np.array([.225]+[.132394152788506]*3+[.125939180544827]*3)
def moments(m):
 p=m['p'];ids=np.r_[m['a'],m['b']];a=p[ids];b=np.tile(m['q0'],(2,1));c=np.tile(m['q1'],(2,1));N=len(p)
 v=B[:,0,None,None]*a+B[:,1,None,None]*b+B[:,2,None,None]*c;norm=np.linalg.norm(v,axis=-1);q=v/norm[...,None];jac=abs(np.sum(a*np.cross(b,c),axis=1))[None,:]/norm**3;w=W[:,None]*jac
 area=np.bincount(ids,weights=w.sum(axis=0),minlength=N);M1=np.zeros((N,3));M2=np.zeros((N,3,3));M3=np.zeros((N,3,3,3))
 # per triangle moments then accumulate cell IDs
 t1=np.einsum('qt,qti->ti',w,q);t2=np.einsum('qt,qti,qtj->tij',w,q,q);t3=np.einsum('qt,qti,qtj,qtk->tijk',w,q,q,q)
 np.add.at(M1,ids,t1);np.add.at(M2,ids,t2);np.add.at(M3,ids,t3);M1/=area[:,None];M2/=area[:,None,None];M3/=area[:,None,None,None]
 exact=m['A']/m['R']**2;diag=dict(area_relative_max=float(np.max(abs(area-exact)/exact)),area_global_relative=float(abs(area.sum()-4*np.pi)/(4*np.pi)),max_centroid_offset=float(np.max(np.linalg.norm(M1-p,axis=1))),trace_M2_error=float(np.max(abs(np.trace(M2,axis1=1,axis2=2)-1))))
 return M1,M2,M3,diag
