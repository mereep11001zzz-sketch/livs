"""Shared topology utilities. No geometry files as input. Length unit = mm."""
from collections import defaultdict
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve


def smooth(x, a, b):
    s=np.clip((x-a)/(b-a),0.,1.)
    return s*s*(3-2*s)


def bell(x, center, width):
    return np.exp(-.5*((x-center)/width)**2)


def curve(knots, values, x):
    return PchipInterpolator(knots,values,axis=0)(np.clip(x,knots[0],knots[-1]))


def cycle(points, n, offset=0.):
    pts=np.array(points)
    s=CubicSpline(np.linspace(0,1,len(pts)+1),np.vstack([pts,pts[0]]),bc_type='periodic')
    return s(np.arange(n)/n+offset)


def half_ring(right, left):
    """The sagittal seams have one and only one set of shared points."""
    a=np.array(right)
    b=np.array(left)
    assert np.allclose(a[:,[0,-1]],b[:,[0,-1]])
    return np.concatenate([a,b[:,-2:0:-1]],axis=1)


def perimeter(h,w):
    """Lateral middle, superior, medial, inferior. In perimeter order."""
    return ([(r,w) for r in range(h//2,0,-1)]+[(0,c) for c in range(w,0,-1)]+
            [(r,0) for r in range(h)]+[(h,c) for c in range(w)]+
            [(r,w) for r in range(h,h//2,-1)])


def edges_consistent(v,q):
    """Choose the outward winding per connected shell before spline evaluation."""
    e=defaultdict(list)
    for f,face in enumerate(q):
        for a,b in zip(face,face[1:]+face[:1]):
            e[min(a,b),max(a,b)].append((f,int(a>b)))
    adj=defaultdict(list)
    for k,inc in e.items():
        if len(inc)!=2:
            raise ValueError(('edge',k,len(inc)))
        (a,s),(b,t)=inc
        adj[a].append((b,s^t^1))
        adj[b].append((a,s^t^1))
    parity={0:0}
    stack=[0]
    while stack:
        i=stack.pop()
        for j,d in adj[i]:
            p=parity[i]^d
            if j not in parity:
                stack.append(j)
                parity[j]=p
            assert parity[j]==p
    assert len(parity)==len(q)
    f=np.array([face[::-1] if parity[i] else face for i,face in enumerate(q)],np.int32)
    a,b,c,d=v[f].transpose(1,0,2)
    volume6=np.einsum('ij,ij->',a,np.cross(b,c)+np.cross(c,d))
    return f.copy() if volume6>0 else f[:,::-1].copy()


class Net:
    def __init__(self):
        self.points=[]
        self.faces=[]
        self.groups=defaultdict(list)
        self.rings={}
        self.pins={}

    def add(self,points,group):
        first=len(self.points)
        a=np.asarray(points,dtype=float).reshape(-1,3)
        assert np.isfinite(a).all()
        self.points.extend(a)
        ids=np.arange(first,len(self.points))
        self.groups[group].extend(ids.tolist())
        return ids

    def xyz(self,idx):
        return np.array([self.points[i] for i in idx])

    def join(self,a,b):
        assert len(a)==len(b)
        self.faces.extend([[int(a[i-1]),int(a[i]),int(b[i]),int(b[i-1])] for i in range(len(a))])

    def band(self,edge,points,group,label=None):
        ids=self.add(points,group)
        self.join(edge,ids)
        if label:
            self.rings[label]=ids
        return ids

    def disk(self,rim,group,raise_center=None):
        """Fill a boundary loop by a harmonic square. No fan pole or overlapping caps."""
        n=len(rim)
        h,w=n//4,n//2-n//4
        assert 2*(h+w)==n
        ids=np.full((h+1,w+1),-1,dtype=int)
        for (r,c),i in zip(perimeter(h,w),rim,strict=True):
            ids[r,c]=i
        inner={tuple(rc):k for k,rc in enumerate(np.argwhere(ids==-1))}
        rows,cols,values=[],[],[]
        rhs=np.zeros((len(inner),3))
        for (r,c),k in inner.items():
            rows.append(k)
            cols.append(k)
            values.append(4.)
            for t,u in ((r-1,c),(r+1,c),(r,c-1),(r,c+1)):
                if ids[t,u]!=-1:
                    rhs[k]+=self.points[ids[t,u]]
                else:
                    rows.append(k)
                    cols.append(inner[t,u])
                    values.append(-1.)
        if inner:
            m=coo_matrix((values,(rows,cols)),shape=(len(inner),len(inner))).tocsc()
            pts=spsolve(m,rhs).reshape(-1,3)
            if raise_center is not None:
                for (r,c),k in inner.items():
                    pts[k]+=np.sin(np.pi*r/h)*np.sin(np.pi*c/w)*np.array(raise_center)
            ids[ids<0]=self.add(pts,group)
        for r in range(h):
            for c in range(w):
                self.faces.append([int(ids[r+dr,c+dc]) for dr,dc in ((0,0),(0,1),(1,1),(1,0))])

    def hull(self,g,windows):
        h,w=g.shape[:2]
        ids=self.add(g,'H01.H03.hull').reshape(h,w)
        mask=np.ones((h-1,w),bool)
        rim={}
        for label,(side,r0,r1,c0,c1) in windows.items():
            for j in range(c0,c1):
                mask[r0:r1,j if side>0 else -j-1]=False
            rim[label]=np.array([ids[r0+r,side*(c0+c)] for r,c in perimeter(r1-r0,c1-c0)])
            self.rings[label+'.root']=rim[label]
        for r,c in np.argwhere(mask):
            j=(c+1)%w
            self.faces.append([int(i) for i in (ids[r,c],ids[r,j],ids[r+1,j],ids[r+1,c])])
        return ids,rim

    def finish(self):
        v=np.array(self.points)
        faces=edges_consistent(v,self.faces)
        used=np.unique(faces)
        to_new=np.full(len(v),-1,dtype=int)
        to_new[used]=np.arange(len(used))
        out={k:to_new[a].clip(-1).tolist() for k,a in self.groups.items()}
        out={k:sorted(set(i for i in ids if i>=0)) for k,ids in out.items()}
        mapped={k:to_new[r].tolist() for k,r in self.rings.items()}
        assert all(min(a)>=0 for a in mapped.values())
        assert len(used)<8001
        return v[used],to_new[faces].astype('<i4'),out,mapped
