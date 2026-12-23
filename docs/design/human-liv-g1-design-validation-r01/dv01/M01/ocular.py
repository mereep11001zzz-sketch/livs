"""眼球の解析面と体表パッチ間隔の下限を求める。全候補三角形の辺・内部を評価。"""
import numpy as np
import stance
from portrait import eye_center, EYE_R, FORWARD, EYE_SHEAR


def dot(a,b):
    return np.einsum('ij,ij->i',a,b)


def min_radius(P):
    a,b,c=P[:,0],P[:,1],P[:,2]
    def edge(x,y):
        dx=y-x
        t=np.clip(-dot(x,dx)/np.maximum(dot(dx,dx),1e-15),0.,1.)
        return np.linalg.norm(x+t[:,None]*dx,axis=1)
    distance=np.minimum(edge(a,b),np.minimum(edge(b,c),edge(c,a)))
    n=np.cross(b-a,c-a)
    # 原点の垂線の足が面内に入るかを3辺に対し確認。
    inside=(dot(n,n)>1.e-28) & (dot(n,np.cross(a,b))>=0.) & (dot(n,np.cross(b,c))>=0.) & (dot(n,np.cross(c,a))>=0.)
    distance[inside]=np.abs(dot(a,n)[inside])/np.maximum(np.linalg.norm(n[inside],axis=1),1e-18)
    return float(distance.min())


def clearance(V,Q,T,side,eye=None):
    # Q はどちらの対角で分割されてもよいよう、両方を試す。
    x,y,z=eye_center(side)
    center=[x,y+FORWARD+stance.HEAD,z]
    M=np.diag(1./EYE_R)
    M[1,0]=EYE_SHEAR*side/EYE_R[1]
    normalized=(V-center)@M.T
    # 単位楕円体空間でいずれかの軸の全頂点が ±1.15 の同じ側なら、
    # 三角形の内部もその外側にある。近傍を頂点距離だけで判定しない。
    def nearby(polys):
        keep=np.ones(len(polys),dtype=bool)
        for axis in range(3):
            p=normalized[polys,axis]
            keep &= (p.min(axis=1) <= 1.15) & (p.max(axis=1) >= -1.15)
        return polys[keep]

    q,t=nearby(Q),nearby(T)
    faces=np.concatenate((q[:,[0,1,2]],q[:,[0,2,3]],q[:,[1,2,3]],q[:,[1,3,0]],t))
    r=min(1.15,min_radius(normalized[faces]))
    # 球側も丸め後の実頂点を全て評価。三角形は頂点の凸結合なので
    # 半径の最大値は頂点で上から抑えられる。
    r_eye=1.
    if eye is not None:
        r_eye=max(r_eye,float(np.linalg.norm((eye-center)@M.T,axis=1).max()))
    return float((r-r_eye)/np.linalg.norm(M,ord=2))


if __name__=='__main__':
    import sys
    d=np.load(sys.argv[1])
    for side in (1.,-1.):
        print(side,clearance(d['V'],d['Q'],d['T'],side))
