"""肩部の変形。自然立位の体表上でつながっている腕だけを求める。"""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra

from anatomy import ABDUCTION_DEG, SHOULDER
from forms import ease, B


def rotate(V, blend):
    x,y,z = V.T
    ax = np.abs(x)
    a = np.radians(ABDUCTION_DEG) * blend
    c,s = np.cos(a),np.sin(a)
    u,h = ax-SHOULDER[0],z-SHOULDER[2]
    W = V.copy()
    W[:,0] = np.sign(x)*(SHOULDER[0]+u*c-h*s)
    W[:,2] = SHOULDER[2]+h*c+u*s
    W[blend==0.] = V[blend==0.]
    return W


def logic(V,Q,T):
    x,y,z=V.T
    n=len(V)
    i=np.concatenate((Q.ravel(),T.ravel()))
    j=np.concatenate((np.roll(Q,1,1).ravel(),np.roll(T,1,1).ravel()))
    # 脇より下を切った面の連結成分を得る。
    cut = 1188.
    mask=(z[i]<cut)&(z[j]<cut)
    graph=coo_matrix((np.ones(mask.sum(),'i1'),(i[mask],j[mask])),shape=(n,n)).tocsr()
    labels=connected_components(graph,directed=False)[1]
    arms=np.zeros(n,bool)
    for side in (-1,1):
        pick=np.argmin(np.linalg.norm(V - [253.*side,-31.,1130.],axis=1))
        arms |= labels==labels[pick]
    if np.any(arms & (z<650.)):
        raise RuntimeError('腕と胴の分離を確認できません。')
    w = arms.astype(float)
    band=(z>1160.) & (z<1516.) & (np.abs(x)>64.)
    mask=band[i] & band[j]
    a,b = i[mask],j[mask]
    idx=np.full(n,-1,int)
    idx[band]=np.arange(band.sum())
    D = np.linalg.norm(V[a]-V[b],axis=1)
    shoulder = coo_matrix((D,(idx[a],idx[b])), shape=(band.sum(),band.sum())).tocsr()
    # 内外のアンカーに至る体表経路長で肩の参加率を決める。
    inner = band & (((z<cut)& ~arms) | (np.abs(x)<102.) | (z>1470.))
    outer = band & (arms | (np.abs(x)>263.) | ((np.abs(x)>241.) & (z<1340.)))
    def dist(mark):
        return dijkstra(shoulder,indices=idx[mark],min_only=True,directed=False)
    t,a = dist(inner),dist(outer)
    ratio=ease(t/np.maximum(t+a,1.e-8),.105,.895)
    # 距離の等値線が格子列を拾う部分では、肩の接線方向に拡散させる。
    weight=shoulder.copy()
    weight.data=1./np.maximum(weight.data,.2)
    norm=1./np.maximum(weight.sum(axis=1).A1,1.e-8)
    for _ in range(148):
        ratio=.26*ratio + .74*norm*(weight@ratio)
    # 体側と前腕の目標値へ連続に戻す。
    u,h = np.abs(x[band]), z[band]
    k = ease(u,80.,121.)*ease(h,1501.,1458.)*ease(h,1174.,1214.)
    w[band]=ratio*k+ease(t/np.maximum(t+a,1.e-8),.105,.895)*(1.-k)
    assert np.isfinite(w).all()
    return w


def abduct(V,Q,T):
    w=logic(V,Q,T)
    P=rotate(V,w)
    # 胸郭内側の起始部を残しつつ腋窩の前後縁を持ち上げる。
    m=(w>0.)&(w<1.)
    x,y,z=V[m].T
    u=np.abs(x)
    free=4.*w[m]*(1.-w[m])
    pit=free*B(u-180.,z-1261.,56.,80.)
    hood=free*B(u-194.,z-1358.,74.,96.)
    P[m,0]-=np.sign(x)*(7.6*pit+1.7*hood)
    P[m,1]-= np.tanh((y+18.)/46.)*(7.8*pit+5.55*hood)
    P[m,2]+=20.2*pit
    return fair_abduction(P,Q,T)

def fair_abduction(P,Q,T,steps=53):
    """腋の折り返しと三角筋の上端に局所で連続な接線を与える。"""
    u,z=np.abs(P[:,0]),P[:,2]
    band=(u>102.)&(u<314.)&(z>1155.)&(z<1505.)
    p=P[band]
    x,y,z=p.T
    u=np.abs(x)
    # 胴と腕で向かい合う頂点が近くても、辺を共有する経路だけで補正する。
    index=np.full(len(P),-1,int)
    index[band]=np.arange(len(p))
    a = np.concatenate((Q.ravel(), T.ravel()))
    b = np.concatenate((np.roll(Q,1,axis=1).ravel(), np.roll(T,1,axis=1).ravel()))
    valid=band[a]&band[b]
    i,j=index[a[valid]],index[b[valid]]
    scale=1./np.maximum(np.linalg.norm(p[i]-p[j],axis=1),.5)
    hood=B(u-175.,z-1455.,49.,43.)
    pit=B(u-201., z-1262.,39.,36.)
    edge=ease(u,110.,138.)*ease(u,302.,268.)*ease(z,1165.,1206.)*ease(z,1495.,1467.)
    strength=.73*edge*(pit+.83*hood)
    weights=coo_matrix((scale,(i,j)),shape=(len(p),len(p))).tocsr()
    inv=1./np.maximum(weights.sum(axis=1).A1,.001)
    for _ in range(steps):
        p+=strength[:,None]*((weights@p)*inv[:,None]-p)
    P[band]=p
    return P
