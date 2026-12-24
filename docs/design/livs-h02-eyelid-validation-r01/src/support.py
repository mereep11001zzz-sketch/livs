"""Editable H02 L2 support study. Synthetic proxies, not a physiological solver."""
from finish import gridfaces,tapered
from eye import *

SWATCH={
 'Orbit':(.56,.45,.30),'UpperPlate':(.10,.48,.57),'LowerPlate':(.08,.34,.42),
 'Pad':(.95,.56,.11),'Lift':(.56,.16,.18),'Medial':(.58,.27,.49),'Lateral':(.58,.27,.49)
}

def solid(A,B):
    """Closed strips for thickness and volume diagnostics. A toward the anterior."""
    m,n,_=A.shape
    k=m*n
    F=gridfaces(m,n)
    ix=np.arange(k).reshape(m,n)
    rim=np.r_[ix[0,:-1],ix[:-1,-1],ix[-1,:0:-1],ix[:0:-1,0]]
    walls=np.stack((np.roll(rim,-1),rim,rim+k,np.roll(rim,-1)+k),-1)
    faces=np.vstack((F,F[:,::-1]+k,walls))
    pts=np.concatenate([A,B]).reshape(-1,3)
    if signed_volume(pts,faces)<0:
        faces=faces[:,::-1].copy()
    return pts,faces

def signed_volume(pts,faces):
    a,b,c,d=np.moveaxis(pts[faces].astype(float),1,0)
    return float(np.einsum('ij,ij->',a,np.cross(b,c)+np.cross(c,d))/6)

def orbit(e):
    r=e['radius']
    gain=e['q'](1)
    t,p=np.meshgrid(np.arange(112)*np.pi/56,np.linspace(1.37,3.09,36))
    z=(r+1.95+gain*.62)*np.sin(p)*np.sin(t)
    x=(r+3.85+gain)*np.sin(p)*np.cos(t)
    depth=(r+4.2+gain*.86)*np.cos(p)
    A=xyz(e['cx']+x,e['dc']+depth,e['cz']+z,e['s'])
    return A.reshape(-1,3),gridfaces(*t.shape,True)

def layers(e,G,anterior=False):
    """Signed globe clearance plus local tissue reserve bound the admissible plates."""
    n=G.shape[1]
    radius=e['radius']
    b=e['blink']
    def floor(A,extend=False):
        v=A-e['center']
        # Continue the spherical bearing with a tangent near its equator. A hard
        # sqrt cutoff previously buckled the posterior pad and lift triangles.
        if not extend:
            return e['dc']+np.sqrt(np.maximum((radius+.16)**2-v[...,0]**2-v[...,2]**2,0.))
        r=np.sqrt(v[...,0]**2+v[...,2]**2)
        R=radius+.16
        y=np.sqrt(np.maximum(R*R-r*r,0.))
        tangent=(R-.8*r)/.6
        result=e['dc']+np.where(r<.8*R,y,np.logaddexp(tangent*1.45,0)/1.45)
        if anterior:
            edge=-res['Orbit'][0][0,1]+.30
            result=np.logaddexp(result*2.8,edge*2.8)/2.8
        return result
    def under(A,nominal,offset=0.):
        inner=floor(A,extend=offset>0)+offset
        space=-A[...,1]-inner
        if space.min()<=.055:
            raise ValueError(f"{e['side']} layer reserve {space.min()}")
        thick=np.minimum(nominal,space*.65)
        inside=A.copy()
        inside[...,1]=-inner
        outside=inside.copy()
        outside[...,1]-=thick
        return solid(outside,inside)
    res={'Orbit':orbit(e)}
    ids=np.arange(n//12,n//2-n//12+1)
    top=G[6:16,ids,:].astype(float)
    bottom=G[6:16,n-ids,:].astype(float)
    res['UpperPlate']=under(top,e['plate'])
    res['LowerPlate']=under(bottom,.37*e['TL'])
    # The lift ribbon connects the plate footprint to a superior support point.
    C=top[-1]
    goal=G[band(44),ids,:].astype(float)
    t=np.linspace(0,1,26)[:,None,None]
    A=lerp(C,goal,t)
    x=C[:,0]-e['center'][0]
    span=np.maximum(0,1-(x/(radius*.9))**2)
    A[...,1]=-floor(A,extend=True)-(.12+.23*span)*(1-t[...,0])-.42*t[...,0]
    if anterior:
        # The first row docks at the plate end, not through its front wall.
        edge=res['UpperPlate'][0].reshape(2,*top.shape)[:,-1].mean(0)
        A[0]=edge
    res['Lift']=(A.reshape(-1,3),gridfaces(*A.shape[:2]))
    pad=G[band(41):band(48)+1,ids,:].astype(float)
    taper=.35+.65*np.sin(np.linspace(0,np.pi,len(pad)))[:,None]
    thickness=e['fat']*(1+.66*e['cover'])*(1-.29*b)*taper*(.52+.48*span[None,:])
    res['Pad']=under(pad,thickness,offset=.63)
    for tag,col,sign in [('Medial',0,-1),('Lateral',n//2,1)]:
        src=G[2,col].astype(float)
        dst=res['Orbit'][0][0 if sign==1 else 56]
        u=np.linspace(0,1,19)[:,None]
        path=lerp(src,dst,u)
        path[:,1]-=(1+e['q'](24))*np.sin(u[:,0]*np.pi)
        path[:,2]+=.46*sign*np.sin(u[:,0]*np.pi)
        path[0]=src
        res[tag]=tapered(path[None,:,:],np.full((1,len(path)),.20),8)
    return res
