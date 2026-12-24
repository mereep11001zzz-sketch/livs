"""第9稿上で眉間の中心から左右へ扇状に移る支持面の1案。X/Z と明度は変更しない。"""
import numpy as np
from scipy.interpolate import RBFInterpolator

from forms import ease
from portrait import orbital,eye_center,EYE_SHEAR,EYE_R,FORWARD
from stance import HEAD


# (本人右への距離 mm, 高さ mm, 前方への変位 mm)。各線は表面上の支持の流れを表す。
# Y 断面の観察に基づく手動制御。左右の現形状の差を保持。正中の制御は1回だけ登録する。
RAILS={
    # 正中の縦断を一弧で受ける。上端を低くして根元の折れを斜面へ分配する。
    'center':[(0.,1685.,0.),(0.,1690.,.12),(0.,1694.,.99),(0.,1696.,1.16),
              (0.,1698.,.20),(0.,1701.,-.97),(0.,1705.,-1.19),(0.,1711.,-.58),
              (0.,1718.,-.09),(0.,1725.,0.)],
    # 眉間上部から眉頭の上へ。左右の縦の筋の上端を額に溶かす。
    'forehead':[(4.3,1718.,.28),(8.8,1714.,.81),(10.9,1710.4,1.01),
                (16.7,1709.1,1.18),(24.5,1709.9,1.19),(31.7,1711.1,.92),
                (42.,1713.6,.24),(51.,1715.,0.)],
    # 内側から外側へ下る鼻根の両側。垂直に皺を足さず眼窩上内側へ支えを渡す。
    'root':[(4.1,1698.9,.23),(7.3,1697.3,1.68),(9.8,1696.3,2.36),
            (12.5,1695.4,2.02),(15.6,1694.7,.60),(18.6,1694.3,.07)],
    # 鼻根の下方。内眼角と瞼の縁へ近づく前に減衰を始める。
    'lower':[(4.2,1693.8,.92),(8.,1692.8,1.15),(11.5,1692.,.52),
             (14.,1691.,.01),(17.8,1690.,0.),(22.,1690.,0.)],
    # 眉頭下から両瞼上方へ広がる支持。鼻根の両側で斜面を下げ、外へ返す。
    'roof':[(6.5,1700.3,-.06),(10.,1699.1,1.27),(13.,1698.2,1.89),
            (16.3,1697.6,1.67),(19.6,1698.3,1.21),(23.6,1699.7,.68),
            (28.,1700.9,.69),(35.,1702.5,.57),(43.5,1703.,.24),(51.,1702.,0.)],
    # 眉の厚みと前額面を介して上縁から反対勾配へ移す。
    'arch':[(4.4,1703.,-.68),(7.4,1705.8,.11),(11.,1707.,.48),
            (14.4,1702.5,-.16),(19.8,1703.,-.96),(23.7,1704.,-.95),
            (29.,1705.1,-.62),(35.,1706.4,-.18),(44.,1707.5,-.10)],
    'edge':[(7.1,1724.8,.02),(16.,1719.,.48),(24.,1718.,.47),(34.,1719.,.21),
            (43.,1720.,0.),(12.,1685.,0.),(24.,1687.,0.),(35.,1693.,0.),(48.,1696.,0.)]
}


def rails(p,anchors):
    points=[]
    for row in RAILS.values():
        for x,z,value in row:
            points.append((x,z,value))
            if x:
                points.append((-x,z,value))
    # 眉頭2点は、周囲に小さい不変穴を開けず曲面全体を拘束して通す。
    for side in ('left','right'):
        x,y,z=p[anchors['brow_inner_screen_'+side]]
        points.append((x,z,0.))
    return np.asarray(points,dtype=np.float64)


def sheet(points,sx,z):
    # 2次連続の放射基底を使う。1枚の曲面が正中をまたいで両側の全制御線を通る。
    def plane(x,h):
        return np.column_stack((x/11.,(h-1701.)/9.))
    solve=RBFInterpolator(plane(points[:,0],points[:,1]),points[:,2],kernel='cubic',degree=1)
    return solve(plane(sx,z))


def evaluate(p,controls):
    sx,y,z=p.T
    x=np.abs(sx)
    side=np.sign(sx)
    side[side==0]=1.
    # 非対象域の不必要な外挿を抑える。眼球・瞼の近接域は変位しない。
    guard=ease(z,1688.,1694.)*ease(z,1730.,1716.)*ease(x,51.,38.)*ease(y,119.,137.)
    margin=orbital(sx,z,side)[2]
    ex,ey,ez=eye_center(side)
    q=(y-ey-FORWARD-HEAD+EYE_SHEAR*(x-np.abs(ex)))
    r=EYE_R+.38
    shell=(np.sqrt(((sx-ex)/r[0])**2+(q/r[1])**2+((z-ez)/r[2])**2)-1.)*r[1]
    guard*=ease(margin,2.6,6.7)*ease(shell,1.65,5.1)
    # 目頭側では下端を斜行させ、上まぶたの端そのものから離す。
    level=ease(x,12.,34.)
    guard*=ease(z,1688.+8.5*level,1693.+8.5*level)
    return sheet(controls,sx,z)*guard,margin,shell


def patch(original,anchors):
    xyz=original.astype('f8')*1000.
    x,y,z=xyz.T
    ids=np.flatnonzero((abs(x)<51.)&(y>119.)&(z>1688.)&(z<1730.))
    controls=rails(xyz,anchors)
    dy,margin,shell=evaluate(xyz[ids],controls)
    latest=original.copy()
    latest[ids,1]=original[ids,1].astype('f8')+.001*dy
    assert np.array_equal(original[:,::2],latest[:,::2])
    points=list(anchors.values())
    assert len(points)==35 and np.array_equal(original[points],latest[points])
    changed=latest[ids,1]!=original[ids,1]
    touched=ids[changed].astype('<i4')
    applied=(latest[touched,1].astype('f8')-original[touched,1])*1000.
    assert np.isfinite(applied).all() and applied.size>0
    info=dict(count=len(touched),lower_Y_mm=float(applied.min()),upper_Y_mm=float(applied.max()),
              min_xyz_mm=xyz[touched].min(0).tolist(),max_xyz_mm=xyz[touched].max(0).tolist(),
              min_margin_parameter=float(margin[changed].min()),min_shell_parameter=float(shell[changed].min()),
              mean_abs_mm=float(abs(applied).mean()),anchors_unchanged=len(points))
    return latest,touched,controls,info
