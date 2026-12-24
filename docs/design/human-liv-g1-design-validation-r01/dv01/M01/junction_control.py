"""第8稿からの個別の補正。既存の体表上で前後方向にだけ移す。"""
import numpy as np
import head_planes
import portrait
from forms import ease,B,G,softmax
from input08 import level
from stance import shift


FACTORS=('inner_orbit','nasal','lower_face','axilla','brow_form','brow_value')
TRIALS={
    'R08':(),
    'HF':('inner_orbit',),
    'HH':('nasal','lower_face'),
    'PD':('axilla',),
    'form':('brow_form',),
    'value':('brow_value',),
    'lowerOnly':('brow_value',),
    'both':('brow_form','brow_value'),
    'chin':('lower_face',),
    'nose':('nasal',),
}


def broad_test(key):
    return key in ('both','value')


def weights(selected,changes=None):
    """第8稿を全項目0とし、試案の強さを1とする。片側は正中で共通値に戻る。"""
    if not set(selected)<=set(FACTORS):
        raise ValueError(selected)
    values={key:float(tag in selected) for tag in FACTORS for key in (tag,tag+'.R',tag+'.L')}
    for k,v in sorted((changes or {}).items()):
        if k not in values:
            raise KeyError(k)
        x=float(v)
        if not 0.<=x<=1.:
            raise ValueError(v)
        if k in FACTORS:
            values[k+'.L']=values[k+'.R']=x
        values[k]=x
    return values


def has(controls,name):
    return any(controls[name+suffix] for suffix in ('','.R','.L'))


def orbital(sx,y,z):
    """HF。目頭で折れていた眉弓の面からの寄与だけを、頬側へ長く減衰する。"""
    x=abs(sx)
    strength=.97*B(x-12.,z-1684.,6.3,11.7)
    strength*=ease(x,2.,8.)*ease(x,24.,18.)*ease(z,1704.,1699.)
    return -strength*head_planes.ridge(x,y,z,np.sign(sx),'D')


def lower(x,y,z):
    """HH。唇の縁を押し込まず、口角から下後方へ広がる面を支える。"""
    gate=ease(z,1559.,1569.)*ease(z,1612.,1601.)*ease(x,46.,34.)*ease(y,106.,128.)
    mass=1.95*B(x-24.5,z-1585.+.45*(x-24.),10.8,19.)
    mass+=.85*B(x-31.,z-1592.+.04*(x-31.),10.,18.)
    mass+=.72*B(x-15.,z-1598.,12.,12.)
    mass*=ease(x,1.5,10.)
    groove=G(x,12.)*G(z-1594.,8.)*ease(z,1603.,1595.)
    chin=.49*B(x,z-1576.,4.5,12.)-.24*B(x-9.,z-1582.,9.,11.)
    chin*=ease(z,1602.,1594.)
    return gate*(mass-.55*groove+chin)


def tip(x,y,z):
    """HH。鼻尖の位置を維持し、鼻背から下る面と鼻柱からの返りを分ける。"""
    u=x-.22
    width=np.abs(u)
    h=z-1649.
    rise=.86*B(u,h-8.,7.,6.1)*ease(h,1.,7.)
    fall=1.15*B(u,h+7.,5.4,4.35)*ease(h,-.3,-6.5)
    side=.42*B(width-5.4,h-.5,5.,7.6)*ease(width,.7,4.9)
    transition=-.52*B(width-12.6,h-4.,4.5,5.4)*ease(width,3.,10.)
    protect=1.-ease(width,4.,9.)*ease(z,1648.9,1645.)
    w=ease(width,17.,11.)*ease(z,1636.,1642.)*ease(z,1670.,1662.)*ease(y,151.,163.)
    return w*protect*(rise+fall+side+transition)


def front_arm(sx,y,z):
    """PD。第7稿相当の立位で胸筋と三角筋の間に共通の支持を設ける。"""
    x=np.abs(sx)
    inside=ease(x,162.,186.)*ease(x,270.,241.)*ease(z,1254.,1286.)*ease(z,1386.,1355.)
    front=ease(y-shift(x,z),21.,58.)
    lateral=x-211.8+.68*(z-1318.)
    support=3.56*B(lateral,z-1318.,19.6,33.)
    support-=.49*B(lateral-27.,z-1329.,21.,38.)
    support-=.53*B(lateral+25.,z-1307.,20.,33.)
    return inside*front*support


def eyebrow(sx,y,z,old,broad=False):
    """眉頭を包む丸い終端。元の眉弓の立体と無彩色の両方を同じ縁に収める。"""
    x=abs(sx)
    s=np.sign(sx)
    d=portrait.eyebrow(sx,z,s)
    # もとの明度境界は |X| 10.2 と Z 1698。両者を斜めの丸い断面に預ける。
    rz=(z-1704.33+.31*s-.055*(x-12.))
    rx=(x-15.48-.095*rz)
    curve=(np.hypot(rx/5.34,rz/6.43)-1.)*5.6
    a=ease(x,21.,14.2)
    terminal=d+(softmax(curve,d,1.66)-d)*a
    terminal=softmax(terminal,(1698.43-z)*.96,1.46)
    stop=ease(x,29.,19.)*ease(y,134.,143.)*ease(z,1695.,1698.)*ease(z,1718.,1712.)
    round_new=ease(terminal,1.64,-2.02)
    round_old=ease(d,1.25,-1.15)
    # 頂点を尖らせず、先端内側の支持を上端へ幅広く戻す。X と Z には触らない。
    middle=.88*B(x-15.9,rz-.36,5.2,5.65)-.47*B(x-13.,rz+3.91,4.8,3.6)
    center=((x-10.4)/3.8)**2+((z-1704.08)/3.1)**2
    relief=stop*ease(center,.05,1.)*(.84*(round_new-round_old)+middle)
    # 旧属性が既に持つ量のうち残す割合。既存の明度を暗くする操作はない。
    band=ease(terminal,.28,-1.72)*ease(z,1698.,1699.46)
    amount=.368*ease(d,.36,-.55)
    remove=np.minimum(np.maximum(.44-old,0.),amount)*(1.-band)*stop
    if not broad:
        # 眉の上端と縦の太みを保ち、眼窩の陰に続く下縁だけ明度の段を弱める。
        remove*=.86*ease(z,1704.75,1700.2)
    return relief,remove


def solve(prior,body,clay,controls,broad=False):
    """入力配列を保持。身体は両姿勢とも同じ番号の立位を参照し、結果を別配列で返す。"""
    raw=prior['Standing'].astype('f8')*1000.
    new=body['Standing'].astype('f8')*1000.
    value=clay.copy().reshape(-1)
    dy=np.zeros(len(raw))
    sx,y,z=raw.T
    x=abs(sx)
    if has(controls,'inner_orbit'):
        a=(x>2.)&(x<24.)&(z>1670.)&(z<1704.)&(y>83.)
        dy[a]+=orbital(sx[a],y[a],z[a])*level(controls,'inner_orbit',sx[a],7.)
    if has(controls,'axilla'):
        a=(x>162.)&(x<270.)&(z>1254.)&(z<1386.)
        dy[a]+=front_arm(sx[a],y[a],z[a])*level(controls,'axilla',sx[a],27.)
    sx,y,z=new.T
    x=abs(sx)
    if has(controls,'lower_face'):
        a=(x<46.)&(y>106.)&(z>1559.)&(z<1612.)
        dy[a]+=lower(x[a],y[a],z[a])*level(controls,'lower_face',sx[a],12.)
    if has(controls,'nasal'):
        a=(x<19.)&(y>151.)&(z>1636.)&(z<1670.)
        dy[a]+=tip(sx[a],y[a],z[a])*level(controls,'nasal',sx[a],7.)
    if has(controls,'brow_form') or has(controls,'brow_value'):
        a=(x<29.)&(y>134.)&(z>1695.)&(z<1718.)
        delta,tone=eyebrow(sx[a],y[a],z[a],value[a].astype('f8'),broad)
        dy[a]+=delta*level(controls,'brow_form',sx[a],9.)
        value[a]=value[a].astype('f8')+tone*level(controls,'brow_value',sx[a],9.)
    result={k:body[k].copy() for k in ('Standing','A')}
    for k,v in result.items():
        v[:,1]=v[:,1].astype('f8')+dy*.001
    return result,value.reshape(clay.shape)
