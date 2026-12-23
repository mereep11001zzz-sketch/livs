"""手指と足趾。掌・足底に対し各指の節・長さ・方向を個別に与える。"""
from functools import lru_cache
import numpy as np
from scipy.interpolate import CubicSpline
from forms import at, ease, G, B, sq, softmin, softmax, section

# 指列方向 u、手背方向 v、高さ z、断面半幅、厚みの半径。
# 第一行は掌に入る部分。第二行以降は関節中心と末節腹の中心。
FINGERS = {
    "index": ((-27.,1.5,834.,12.5,12.),(-31.7,2.5,810.,11.4,11.65),
              (-33.4,-2.45,767.5,10.55,10.65),(-36.9,-11.2,741.1,9.35,9.6),
              (-40.6,-22.35,726.9,8.7,8.9)),
    "middle": ((-8.,3.4,834.,12.,13.),(-9.7,3.9,805.,11.9,12.),
               (-9.9,-2.8,758.,10.8,10.5),(-12.4,-14.6,730.9,9.6,9.55),
               (-16.1,-25.15,716.15,8.95,9.1)),
    "ring": ((11.,2.5,837.,12.,12.),(12.1,2.1,808.,11.05,11.45),
             (13.8,-6.35,765.7,10.05,10.25),(11.85,-18.95,743.6,9.1,9.25),
             (6.15,-31.2,729.3,8.35,8.75)),
    "little": ((30.4,-1.7,841.,11.,11.),(32.8,-1.9,817.,10.,10.6),
               (35.4,-9.4,781.9,9.25,9.1),(34.3,-20.4,763.7,8.6,8.3),
               (29.9,-31.9,753.4,7.8,7.75)),
    "thumb": ((-15.,-7.,892.,20.,17.8),(-29.,-13.8,869.,18.4,17.6),
              (-46.4,-23.4,835.,15.75,15.1),(-54.7,-29.5,805.,12.8,12.5),
              (-58.95,-32.8,782.1,12.2,11.85)),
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

PALM_X = 328.
PALM_Y = 40.
C = np.cos(.62)
S = np.sin(.62)


def hand_to_world(u,v,z,side=1):
    return [side*(PALM_X-7.5*ease(z,836.,922.)+S*u+C*v), PALM_Y-C*u+S*v, z]


# 足の前を W、足背方を V、足外側を U とする。前端を外旋。
FOOT_X = 156.
TURN = np.radians(15.2)
FC = np.cos(TURN)
FS = np.sin(TURN)


def foot_to_world(u,v,w,side=1):
    return [side*(FOOT_X+u*FC+w*FS), w*FC-u*FS, v]


TOES = {
    "1": ((-29.4, 22.8, 111.5, 19.0, 17.0),
          (-34.2, 19.1, 153.4, 16.6, 17.5),
          (-35.95, 16.6, 186.4, 15.7, 15.7),
          (-35.9, 13.95, 209.0, 16.14, 14.4)),
    "2": ((-9.2, 22.0, 116.5, 14.0, 15.0),
          (-8.5, 18.0, 157.4, 11.25, 13.2),
          (-8.3, 17.0, 183.4, 10.2, 11.75),
          (-7.9, 11.4, 197.4, 9.55, 10.25),
          (-8.45, 9.66, 204.9, 9.93, 10.24)),
    "3": ((11.0, 21.0, 111.5, 12.6, 14.0),
          (12.7, 16.2, 154.4, 10.6, 12.0),
          (12.95, 15.3, 175.4, 9.3, 10.55),
          (12.7, 10.5, 187.55, 8.84, 9.65),
          (12.35, 9.19, 195.8, 8.92, 9.69)),
    "4": ((29.0, 20.0, 104.5, 11.0, 13.0),
          (31.2, 15.9, 148.4, 10.05, 11.4),
          (32.2, 14.7, 163.4, 8.9, 10.35),
          (31.9, 10.3, 173.4, 8.45, 9.2),
          (31.4, 8.9, 183.3, 8.21, 9.22)),
    "5": ((45.0, 19.0, 100.5, 9.85, 12.0),
          (47.5, 15.6, 136.4, 9.65, 11.6),
          (50.5, 12.85, 149.4, 8.75, 9.75),
          (50.2, 10.23, 156.5, 8.12, 9.15),
          (49.1, 8.84, 166.4, 8.72, 9.42)),
}


@lru_cache(None)
def curve(table):
    rows = np.array(table)
    d = np.linalg.norm(np.diff(rows[:,:3], axis=0),axis=1)
    stations = np.cumsum(np.r_[0.,d])
    return CubicSpline(stations,rows,bc_type='natural'),stations


def digit(u,v,w,table,thumb=False,toe=False,mark=False):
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
    if toe:
        width *= .962 if table is TOES['1'] else .933
    elif not thumb:
        width *= .945
    axis = f(t,1)[:,:3]
    axis /= np.linalg.norm(axis,axis=1)[:,None]
    normal = np.array([-.91,.34,0.]) if thumb else np.array([0.,1.,0.])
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
        g += (.087 if toe else .054)*B(x,t-level,distal,5.18)*ease(y,0.,6.)
        g -= (.078 if toe else .055)*B(x,t-level-.6,distal,1.87)*ease(-y,0.,6.)
    radius = np.maximum(1.,height*g)
    length=.625 if toe else .792
    nail = ((np.abs(x)/(distal*.712))**2.65 + (np.abs(p+distal*.23)/(distal*length))**2.65)**(1./2.65)
    if mark:
        return (.069*ease(nail,1.01,.86)-.064*G(nail-1.04,.15))*ease(y,.24*distal,.56*distal)
    n = (.89*ease(nail,1.0,.83) - .92*G(nail-1.,.144))*ease(y,0.,4.)
    for level in s[1:-1]:
        if not toe and level==s[1]:
            continue
        crease = t-level-.57+.024*sq(x)
        n -= (.58 if toe else .42)*G(crease,1.08)*ease(y,0.,5.)*G(x,distal*.88)
        if not toe:
            n -= .30*G(crease+3.7,1.1)*ease(y,0.,5.)*G(x,distal*.78)
            n += .48*G(crease-2.1,1.01)*ease(-y,0.,4.)*G(x,distal*.86)
    n -= height*.150*G(x,.65*distal)*ease(nail,1.22,.79)*ease(y,1.,5.)
    # 近位節の腹と関節の間を絞り、力を抜いたときの節ごとの曲がりを出す。
    for a,b in zip(s[1:-1],s[2:]):
        width *= 1. - (.042 if toe else .031)*G(t-(a+b)*.5,.25*(b-a))
    if toe:
        # 趾腹の丸みと、爪床に向かう上側の扁平な面を違える。
        f = ease(p,-distal*1.4,-distal*.47)
        h *= 1. + .13*f
        n -= f*ease(y,1.,7.)*height*(.16 + .068*G(x,distal*.62))
        radius *= 1. + .065*f*ease(-y,1.,5.)
        width *= 1. - .042*G(p+distal*1.33,3.8) + .023*G(p,distal*.64)
        # 母趾から小趾へ幅と丸みを分け、爪側を扁平にした末節を地面に返す。
        factor = 2.28 + (.45 if table is TOES['1'] else .33)*f
        back = 2. + .50*f
    else:
        factor = 2.28 + .25*ease(p,-distal*1.3,-distal*.49)
        back = 2.

    d = (np.sqrt((np.abs(x)/width)**factor+sq((y-n)/radius)+(np.abs(h)/width)**back)-1.)*height
    return d


def fingers_field(d,u,v,w,table,join):
    nearest = np.full_like(d,1.e4)
    for name, rows in table.items():
        R = np.asarray(rows)
        a,b,c = np.min(R[:,:3],axis=0)-2.*R[:,3:].max()
        i,j,k = np.max(R[:,:3],axis=0)+2.*R[:,3:].max()
        mask = (u>a)&(v>b)&(w>c)&(u<i)&(v<j)&(w<k)
        if mask.any():
            test = digit(u[mask],v[mask],w[mask],rows,name=='thumb',table is TOES)
            nearest[mask] = np.minimum(test,nearest[mask])
    return softmin(d,nearest,join)


def hands(x,y,z):
    ax = np.abs(x) + 7.5*ease(z,836.,922.)
    u = S*(ax-PALM_X) - C*(y-PALM_Y)
    v = C*(ax-PALM_X) + S*(y-PALM_Y)
    # 第五中手骨側を短くし、母指球と小指球、掌のくぼみを連続させる。
    zw = z - 12.*ease(u,0.,41.)*ease(z,858.,812.)
    center, width, front, back = at(zw,PALM)
    front -= 4.4*sq((u+1.)/42.)
    back -= 13.5*B(u+21.,z-850.,17.6,33.) + 4.86*B(u-24.,z-842.,13.,29.)
    front += 4.2*B(u+25.,z-837.,15.,23.)
    # 母指球を包む弧・小指球と掌中央の違い・指根側を横切る浅い折り目。
    arc=-17.+.53*(z-825.)-.004*sq(z-834.)
    back += 2.96*B(u-arc,z-850.,2.68,25.)
    back -= 2.78*B(u+20.,z-861.,15.,23.) + 1.85*B(u-21.,z-852.,14.,26.)
    back += 1.69*B(u-8.,z-824.-.24*u-.003*sq(u),27.,2.18)
    back += 1.04*B(u-3.,z-838.-.54*u,24.,1.84)
    back += 1.2*B(u+3.,z-886.-.05*u+.004*sq(u),29.,2.4)
    back += 6.11*B(u-3.,z-833.,13.5,27.)
    back += 1.26*B(u+10.,z-830.+.35*u+.009*sq(u),21.4,2.24)
    back += .94*B(u-1.,z-889.-.03*u+.003*sq(u),24.,2.01)
    for finger in ('index','middle','ring','little'):
        q = FINGERS[finger][1]
        front += 4.16*B(u-q[0],z-q[2],7.089,10.16)
        back -= 2.01*B(u-q[0],z-q[2]-2.5,7.9,8.2)
        front += 2.25*B(u-q[0]*(.73+.27*ease(z,874.,812.)),z-848.,3.88,35.4)
    mid = .5*(front+back)
    d = section(u-center,v-mid,width,front-mid,2.42)
    d = np.maximum(d,np.maximum(788.-zw,z-936.))
    return fingers_field(d,u,v,z,FINGERS,6.12+12.48*ease(z,791.,846.))


# 足の内外側で傾きの異なるアーチと踵。中央から足先だけへ一律に押し広げない。
FOOT = (
    (-71.,0., 2.,42.,38.),
    (-67.,0.,14.1,59.,25.),
    (-60.,0.,22.9,75., 9.),
    (-48.,0.,30.9,83., .6),
    (-31.,-.8,36.,82.,-1.9),
    (-12.,-.2,36.,83.,-1.7),
    (  8.,2.,36.,92., .2),
    ( 33.,5.1,37.5,83.,2.5),
    ( 54.,7.4,41.,71.,2.),
    ( 83.,7.,47.,62.,.35),
    (110.,5.2,52.,51.,-1.25),
    (132.,3.9,54.5,44.,-1.85),
    (148.,2.8,53.,39.,-1.35),
    (162.,.46,48.8,32.5,1.55),
    (171.,-.8,39.,26.,4.7),
    (179.,-4.,23.,18.,8.9),
    (183.,-5.,2.,15.,13.),
)


def feet(x,y,z):
    u = (np.abs(x)-FOOT_X)*FC-y*FS
    w = (np.abs(x)-FOOT_X)*FS+y*FC
    v = z
    # 中足骨頭から近位趾節へ、母趾と小趾側で異なる指股の深さをとる。
    wl = w + 15.3*ease(u,12.,53.)*ease(w,87.,161.)
    wl -= 4.6*B(u-2.,w-174.,31.,23.)
    center, width, top, sole = at(wl,FOOT)
    sole += 18.8*G(w-49.,45.)*ease(-u,-13.,33.)
    sole += 4.65*B(u+8.5,w-50.,27.,36.) + 1.15*B(u-18.,w-43.,27.,32.)
    sole -= 1.45*G(w-38.,38.)*G(u-28.,14.)
    # 踵から拇趾球へ渡る内側の絞り、第一・第五中足骨頭の下の異なる張り。
    width -= 4.62*G(w-46.,41.)*ease(-u,0.,27.)
    sole += 1.53*G(w-61.,32.)
    sole -= 2.86*B(u+31.,w-144.,17.,20.)+1.94*B(u-34.,w-124.,14.,21.)
    sole += 2.38*B(u-2.,w-159.+.15*u,33.,5.5)
    sole += 1.67*B(u-3.,w-107.+.36*u,37.,9.)
    sole += .95*B(u+5.,w-74.+.45*u,30.,3.4)
    sole += .74*B(u+1.,w-14.-.17*u,26.,4.2)
    top += (2.3-7.9*ease(u,7.,50.))*G(w-93.,54.)
    for q, rise, length in ((-29.,3.12,53.),(-9.,2.55,43.),(11.,2.2,44.),(30.,1.93,44.),(45.,1.43,36.)):
        top += rise*B(u-q*(.37+.63*ease(w,23.,140.)),w-99.,4.05,length)
    top -= 2.11*B(u+16.,w-128.,4.24,34.)
    top += 3.30*B(u+25.,w-66.,13.,21.)
    mid = .5*(top+sole)
    power = 2.09+(.77-.62*G(w+23.,52.))*ease(mid-v,-8.,5.)
    d = section(u-center,v-mid,width,top-mid,power)
    d = np.maximum(d,np.maximum(-71.-w, wl-183.))
    return fingers_field(d,u,v,w,TOES,6.55+8.9*ease(w,176.,139.))


def nail_tone(ax,y,z):
    """同じ末節の断面から爪床上面だけの無彩色明度差を取る。局所座標で評価。"""
    tone=np.zeros_like(z)
    for is_hand,table in ((True,FINGERS),(False,TOES)):
        if is_hand:
            X = ax + 7.5*ease(z,836.,922.)
            u = S*(X-PALM_X) - C*(y-PALM_Y)
            v = C*(X-PALM_X) + S*(y-PALM_Y)
            w = z
        else:
            u = (ax-FOOT_X)*FC-y*FS
            w = (ax-FOOT_X)*FS+y*FC
            v = z
        for name,rows in table.items():
            eu,ev,ew,r,_=rows[-1]
            m=(sq(u-eu)+sq(v-ev)+sq(w-ew))<sq(2.35*r)
            if m.any():
                tone[m]+=digit(u[m],v[m],w[m],rows,name=='thumb',not is_hand,mark=True)
    return tone
