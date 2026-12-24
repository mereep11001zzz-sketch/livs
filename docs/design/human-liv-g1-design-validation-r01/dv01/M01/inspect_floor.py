"""鼻柱から人中への弧の試験。原本には保存しない。inspect_nose.py 専用。"""
from functools import partial
import numpy as np
import anatomy, nets, portrait, stance, landmarks
from forms import B, G, ease, loft, softmin, softmax, sq


# A は鼻背の下端と小鼻を同時に上げる。B/C は鼻背を共有し、基底の別の弧を使う。
DORSUM_A = (
    (1623.,0.,4.4,89.1,86.), (1627.6,0.,4.5,92.9,87.),
    (1630.,0.,4.8,95.,88.), (1632.5,0.,5.3,97.5,88.),
    (1635.,0.,6.1,101.6,88.), (1637.,0.,6.8,105.,88.),
    (1639.,0.,7.5,109.,88.), (1641.,0.,8.4,115.1,88.),
) + tuple(p for p in portrait.DORSUM if p[0] >= 1644.)

ENDS = ((1623.,0.,5.4,89.,81.), (1626.,0.,5.95,92.2,83.))
TIP = ((1645.,0.,11.27,119.87,86.), (1647.,0.,12.40,121.4,85.),
       (1650.,0.,12.50,121.6,85.))
FLOORS = {
    'B': ENDS + (
        (1629.,0.,6.1,95.5,84.), (1631.,0.,6.27,97.9,84.),
        (1633.,0.,6.64,100.56,84.), (1635.,0.,7.03,103.81,84.),
        (1637.,0.,7.69,107.25,85.), (1639.,0.,8.15,110.69,85.),
        (1641.,0.,8.84,114.13,86.), (1643.,0.,9.82,117.37,86.),
    ) + TIP,
    'C': ENDS + (
        (1629.,0.,6.5,95.4,84.), (1631.,0.,6.88,97.7,84.),
        (1633.,0.,7.12,99.8,84.), (1635.,0.,7.28,102.02,84.),
        (1637.,0.,7.4,104.86,85.), (1639.,0.,7.65,108.96,85.),
        (1641.,0.,8.43,113.59,86.), (1643.,0.,9.82,117.77,86.),
    ) + TIP,
}


def test_surface(case, d, x, y, z, side):
    ax = np.abs(x-.25)
    zz = z + side*.24
    spine = DORSUM_A if case == 'A' else portrait.DORSUM
    n = loft(x-.22, y+1.9*G(z-1653.,20.)+2.1*G(z-1693.,10.), z, spine)
    if case == 'A':
        h = zz-1648.87
        p = ax-12.70+1.96*ease(h,-2.,11.)+.030*sq(h)*ease(h,-1.,10.)
        w = 7.72-.95*ease(h,2.,12.)
        q = (y-103.8+.12*h+.020*sq(h))/12.28
        r = (h-.095*(y-103.8))/(7.84+2.96*ease(h,-1.,7.))
        roll = 4.15+3.8*ease(z,1647.,1661.)
        join = 4.25+5.2*ease(z,1648.,1672.)+5.*ease(z,1682.,1706.)
        join += 2.24*B(ax,z-1636.,9.,7.5)+.4*B(ax-9.3,z-1640.,6.5,5.5)
        join -= 2.45*B(ax-18.85,z-1648.,5.5,6.4)
    else:
        # 鼻背と底面は Z 1641〜1649 mm で合流。小鼻の外側で頬への溝を区別する。
        floor = loft(x-.22, y, z, FLOORS[case])
        mix = ease(z,1641.,1649.)
        n = floor*(1.-mix)+n*mix
        h = zz-1648.67
        p = ax-12.55+1.98*ease(h,-2.,11.)+.032*sq(h)*ease(h,-1.,10.)
        w = 7.76-1.03*ease(h,2.,12.)
        q = (y-102.45+.29*h+.019*sq(h))/13.45
        tilt = .235 if case == 'B' else .213
        r = (h-(.105+tilt*ease(h,1.,-6.))*(y-102.35))/(7.68+3.36*ease(h,-2.,7.))
        roll = 5.25+2.95*ease(z,1648.,1662.)
        join = 4.15+5.2*ease(z,1648.,1672.)+5.*ease(z,1682.,1706.)
        if case == 'B':
            relief = 2.15*B(ax,z-1634.,6.8,7.3)+2.82*B(ax-10.,z-1640.2,6.2,5.35)
            relief -= 2.9*B(ax-18.9,z-1648.,5.1,6.4)
        else:
            relief = 3.36*B(ax,z-1632.8,7.8,6.8)+2.21*B(ax-10.2,z-1639.8,6.2,5.15)
            relief -= 3.34*B(ax-19.4,z-1648.6,5.7,7.2)
        join += relief*ease(z,1659.,1652.)
    wing = (np.sqrt(sq(p/w)+sq(q)+sq(r))-1.)*8.7
    d = softmin(d,softmin(n,wing,roll),join)
    # 鼻孔の軸と奥行は第4稿のまま。
    u = ax-10.83+.10*(zz-1643.36)+.09*(y-110.8)
    v = .80*(zz-1643.36)+.60*(y-110.8)-.068*u+.043*sq(u)
    a = -.60*(zz-1643.36)+.80*(y-110.8)
    hole = (np.sqrt(sq(u/4.26)+sq(v/1.72)+sq((a+1.13)/6.52))-1.)*3.6
    return softmax(d,-hole,1.76)


def sample(case, dest):
    """同一格子で閉じた頭部だけを一時生成。比較対照 local は第4稿の規定形。"""
    if case not in ('local','A','B','C'):
        raise ValueError(case)

    def upper(x,y,z):
        return np.maximum(anatomy.body(x,y,z),1502.-z)

    source = portrait.nose
    try:
        if case != 'local':
            portrait.nose = partial(test_surface,case)
        v,q,t = nets.build(upper,anatomy.detail,
                           [(-152.,152.),(-136.,182.),(1460.,1849.)],scale=1.22)
    finally:
        portrait.nose = source
    if nets.topology(v,q,t,'head') != (2,0,True):
        raise ValueError('頭部の閉曲面・向き・オイラー標数を確認')
    v = nets.relax(v,q,t,[.73,.66,.55,.47,.34],n=5)
    v[:,2] += (1800.-np.max(v[:,2]))*anatomy.ease(v[:,2],1784.,1799.4)
    face = {key:stance.placed(pt) for key,pt in landmarks.face_points(v).items()}
    v[:,1] += stance.shift(v[:,0],v[:,2])
    np.savez(dest,v=v,q=q,t=t)
    return face
