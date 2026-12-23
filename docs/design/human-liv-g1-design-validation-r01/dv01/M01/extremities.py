"""手指と足趾。掌・足底に対し各指の節・長さ・方向を個別に与える。"""
from functools import lru_cache
import numpy as np
from scipy.interpolate import CubicSpline
from forms import at, ease, G, B, sq, softmin, softmax, section

# 指列方向 u、手背方向 v、高さ z、断面半幅、厚みの半径。
# 第一行は掌に入る部分。第二行以降は関節中心と末節腹の中心。
FINGERS = {
    "index": ((-26.,1.,834.,12.,12.),(-30.8,1.6,810.,11.15,11.35),
              (-32.6,-3.2,768.,10.45,10.3),(-34.,-13.2,742.,9.15,9.45),
              (-34.7,-22.5,727.,8.6,8.7)),
    "middle": ((-8.,3.2,834.,12.,13.),(-9.3,3.7,805.,11.8,12.),
               (-9.5,-2.6,758.,10.7,10.5),(-10.3,-16.3,731.,9.55,9.4),
               (-11.8,-30.4,716.2,8.9,9.1)),
    "ring": ((10.,2.8,837.,12.,12.),(12.,2.,808.,11.1,11.5),
             (12.6,-7.4,765.,10.05,10.1),(11.6,-23.2,742.,8.95,9.25),
             (9.9,-36.7,728.8,8.35,8.75)),
    "little": ((29.,-2.,842.,11.,11.),(31.8,-2.4,817.,10.,10.7),
               (32.,-11.1,782.,9.25,9.1),(30.3,-26.6,764.,8.5,8.1),
               (27.9,-38.5,755.,7.75,7.7)),
    "thumb": ((-16.,-8.,892.,17.8,17.),(-28.,-14.,869.,16.6,16.),
              (-45.4,-28.,835.,13.9,13.5),(-52.,-39.,804.,12.4,11.8),
              (-54.,-45.,786.,11.7,11.5)),
}

PALM = (
    (788.,-7.,13., 5.,-10.),
    (795.,-4.,31.,12.,-12.),
    (806.,.05,40.,17.,-16.),
    (819.,.6,43.5,18.,-20.5),
    (840.,1.,43.,19.,-23.),
    (862.,2.4,40.,21.,-25.),
    (880.,3.,35.,22.,-23.),
    (900.,5.,31.,22.,-23.),
    (922.,4.,25.,18.5,-19.),
    (936.,3.,11.,10.,-11.),
)

PALM_X = 320.
PALM_Y = 40.
C = np.cos(.365)
S = np.sin(.365)


def hand_to_world(u,v,z,side=1):
    return [side*(PALM_X+S*u+C*v), PALM_Y-C*u+S*v, z]


# 足の前を W、足背方を V、足外側を U とする。前端を外旋。
FOOT_X = 156.
TURN = np.radians(14.6)
FC = np.cos(TURN)
FS = np.sin(TURN)


def foot_to_world(u,v,w,side=1):
    return [side*(FOOT_X+u*FC+w*FS), w*FC-u*FS, v]


TOES = {
    "1": ((-28.,22.8,104.,18.5,17.),(-33.,19.1,143.,15.3,17.),
          (-34.5,16.8,176.,14.6,15.8),(-34.,13.2,196.,14.1,13.7)),
    "2": ((-9.,22.,109.,14.,15.),(-8.5,18.,147.,11.2,13.4),
          (-8.4,16.15,173.,10.05,11.5),(-8.1,11.1,190.,9.45,10.15),
          (-8.15,9.45,198.1,9.5,10.2)),
    "3": ((11.,21.,104.,12.6,14.),(12.7,16.1,144.,10.5,12.),
          (12.9,15.,168.,9.1,10.7),(12.6,10.5,182.5,8.85,9.6),
          (12.4,8.95,190.5,8.9,9.5)),
    "4": ((29.,20.,97.,11.,13.),(31.2,15.7,138.,10.05,11.6),
          (32.2,14.4,158.,9.,10.4),(32.,10.4,170.,8.7,9.45),
          (31.2,8.6,178.5,8.4,9.2)),
    "5": ((45.,19.,93.,9.85,12.),(47.5,15.15,128.,9.8,11.6),
          (50.3,13.65,145.,8.45,9.8),(50.5,10.,154.,8.1,9.),
          (49.8,8.2,161.8,8.2,8.9)),
}


@lru_cache(None)
def curve(table):
    rows = np.array(table)
    d = np.linalg.norm(np.diff(rows[:,:3], axis=0),axis=1)
    stations = np.cumsum(np.r_[0.,d])
    return CubicSpline(stations,rows,bc_type='natural'),stations


def digit(u,v,w,table,thumb=False):
    """中心線上の最近点で節断面を評価。掌・足底と同じ等値面に接続する。"""
    f,s = curve(table)
    hi = s[-1]
    start = np.array(table[0][:3])
    end = np.array(table[-1][:3])
    P = np.stack((u,v,w),axis=1)
    t = ((P-start) @ (end-start)) / sq(np.linalg.norm(end-start)) * hi
    for _ in range(3):
        t = np.clip(t,0.,hi)
        dP = f(t,1)[:,:3]
        t += np.einsum('ij,ij->i',P-f(t)[:,:3],dP) / np.einsum('ij,ij->i',dP,dP)
    t = np.clip(t,0.,hi)
    A = f(t)
    width,height = A[:,3].copy(),A[:,4].copy()
    if not thumb:
        width *= .933
    axis = f(t,1)[:,:3]
    axis /= np.linalg.norm(axis,axis=1)[:,None]
    normal = np.array([-.95,-.22,0.]) if thumb else np.array([0.,1.,0.])
    nv = normal - (axis @ normal)[:,None]*axis
    nv /= np.linalg.norm(nv,axis=1)[:,None]
    nu = np.cross(nv,axis)
    F = P-A[:,:3]
    x = np.einsum('ij,ij->i',F,nu)
    y = np.einsum('ij,ij->i',F,nv)
    h = np.einsum('ij,ij->i',F,axis)
    # 指腹、関節背面、屈側の浅いしわ。末節は爪床の幅で上面を平らにする。
    p = t + h - hi
    g = 1. + .08*G(p+3.,7.)*ease(-y,0.,5.)
    distal = table[-1][3]
    for level in s[1:-1]:
        g += .067*G(t-level,4.)*ease(y,0.,6.)
        g -= .067*G(t-level-.6,1.45)*ease(-y,0.,6.)
    radius = np.maximum(1.,height*g)
    nail = np.sqrt(sq(x/(distal*.69))+sq((p+distal*.36)/(distal*.99)))
    n = (.54*ease(nail,1.0,.79) - .49*G(nail-1.,.085))*ease(y,0.,4.)
    d = (np.sqrt((np.abs(x)/width)**2.28+sq((y-n)/radius)+sq(h/width))-1.)*height
    return d


def fingers_field(d,u,v,w,table,join):
    nearest = np.full_like(d,1.e4)
    for name, rows in table.items():
        R = np.asarray(rows)
        a,b,c = np.min(R[:,:3],axis=0)-2.*R[:,3:].max()
        i,j,k = np.max(R[:,:3],axis=0)+2.*R[:,3:].max()
        mask = (u>a)&(v>b)&(w>c)&(u<i)&(v<j)&(w<k)
        if mask.any():
            test = digit(u[mask],v[mask],w[mask],rows,name=='thumb')
            nearest[mask] = np.minimum(test,nearest[mask])
    return softmin(d,nearest,join)


def hands(x,y,z):
    ax = np.abs(x)
    u = S*(ax-PALM_X) - C*(y-PALM_Y)
    v = C*(ax-PALM_X) + S*(y-PALM_Y)
    # 第五中手骨側を短くし、母指球と小指球、掌のくぼみを連続させる。
    zw = z - 12.*ease(u,0.,41.)*ease(z,858.,812.)
    center, width, front, back = at(zw,PALM)
    front -= 5.6*sq((u+1.)/42.)
    back -= 8.9*B(u+21.,z-850.,16.,30.) + 4.35*B(u-24.,z-842.,12.,28.)
    back += 5.5*B(u-3.,z-833.,13.5,27.)
    for finger in ('index','middle','ring','little'):
        q = FINGERS[finger][1]
        front += 2.2*B(u-q[0],z-q[2],6.,8.9)
        front += 1.3*B(u-q[0]*(.76+.24*ease(z,872.,809.)),z-847.,2.95,32.)
    mid = .5*(front+back)
    d = section(u-center,v-mid,width,front-mid,2.42)
    d = np.maximum(d,np.maximum(788.-zw,z-936.))
    return fingers_field(d,u,v,z,FINGERS,3.85+12.*ease(z,789.,850.))


# 足の内外側で傾きの異なるアーチと踵。中央から足先だけへ一律に押し広げない。
FOOT = (
    (-68.,0., 2.,47.,36.),
    (-65.,0.,14.5,60.,21.),
    (-58.,0.,27.,76., 6.),
    (-47.,0.,33.,83., .1),
    (-31.,-.8,36.,82.,-1.9),
    (-12.,-.2,36.,83.,-1.7),
    (  8.,2.,36.,92., .2),
    ( 33.,5.1,37.5,83.,2.5),
    ( 54.,7.4,41.,71.,2.),
    ( 79.,7.,47.,62.,.35),
    (104.,5.2,52.,51.,-1.25),
    (124.,3.9,54.5,44.,-1.85),
    (139.,2.8,53.,39.,-1.35),
    (152.,.4,48.,32.,1.5),
    (159.,-1.,33.,23.,5.7),
    (164.,-2.,17.,18.,11.),
    (167.,-3.,2.,15.,13.),
)


def feet(x,y,z):
    u = (np.abs(x)-FOOT_X)*FC-y*FS
    w = (np.abs(x)-FOOT_X)*FS+y*FC
    v = z
    wl = w + 11.4*ease(u,20.,54.)*ease(w,83.,151.)
    center, width, top, sole = at(wl,FOOT)
    sole += 15.*G(w-49.,46.)*ease(-u,-12.,35.)
    sole -= 1.55*G(w-38.,38.)*G(u-28.,14.)
    top += (2.3-7.9*ease(u,7.,50.))*G(w-89.,53.)
    for q in (-29.,-9.,11.,30.,45.):
        top += 1.55*B(u-q*(.35+.65*ease(w,24.,139.)),w-91.,3.7,41.)
    mid = .5*(top+sole)
    power = 2.12+.92*ease(mid-v,-8.,5.)
    d = section(u-center,v-mid,width,top-mid,power)
    d = np.maximum(d,np.maximum(-68.-w, wl-167.))
    return fingers_field(d,u,v,w,TOES,6.2+8.6*ease(w,159.,130.))
