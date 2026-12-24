"""鼻尖と下唇の支持面を変えた一時診断。眼窩の試案を同時に入れない。"""
from pathlib import Path
import sys
import numpy as np
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probe_taper import probe
from head_planes import surface
from forms import B,ease


# 下唇の外半分から顎・頬の下へ。正中は合わせ目と下端を保存。
LOWER_X=(0.,5.,10.,16.,21.,26.,31.,36.,43.)
LOWER=(
    (1559.,  .0, .0, .0, .0, .0, .0, .0, .0, .0),
    (1565., .42,.23,.03,.42,.61,.43,.29,.16, .0),
    (1574., .75,.07,-.29,.22,1.45,1.89,.97,.33, .0),
    (1583., .27,-.07,-.06,.70,1.64,2.02,1.15,.52, .0),
    (1590.,-.61,-.52,.24,1.07,1.87,1.88,1.13,.65, .0),
    (1595.,-.82,-.54,.43,1.41,1.69,1.41,.81,.52, .0),
    (1600.,-.19,.03,.71,1.66,1.82,1.13,.65,.39, .0),
    (1603., .00,.15,.62,1.24,1.81,1.18,.52,.21, .0),
    (1607.,-.22,-.24,-.38,-.33,.86,1.14,.38,.15, .0),
    (1610.,-.32,-.52,-.91,-1.45,-.26,.97,.13,.09, .0),
    (1613.,-.05,-.17,-.37,-.61,-.21,.54,.07,.04, .0),
    (1616., .00,.00,.00,.00,.00,.00,.00,.00, .0),
)


def lower(x,y,z):
    # 従来の柔らかな合わせ目・両端は非介入。曲面の外は接線を揃えて減衰。
    mix=ease(z,1559.,1568.)*ease(z,1614.,1610.)*ease(x,43.,33.)*ease(y,109.,125.)
    mix*=1.-ease(x,23.,29.)*ease(z,1606.,1612.)
    keep=ease(np.square(x/5.)+np.square((z-1603.)/4.),.04,1.)
    return mix*keep*surface(LOWER_X,LOWER,x,z)


def tip(x,y,z):
    # 頂点を動かさず、鼻先を取り囲む弧から鼻背へ滑らかに奥行を戻す。
    u=x-.22
    a=z-1649.
    r=(u/6.8)**2+(a/5.65)**2
    rim=1.63*r*np.exp(-r)*ease(r,.0005,.09)
    upper=.72*B(u,a-6.8,7.4,5.9)*ease(a,.4,6.)
    col=.55*B(u,a+5.3,5.8,3.9)*ease(a,-.4,-4.)
    outside=.82*B(np.abs(u)-10.9,a-4.7,5.8,6.7)*ease(np.abs(u),2.,10.)
    protect=1.-ease(np.abs(u),5.,8.)*ease(z,1648.,1645.)
    w=ease(np.abs(u),18.,11.)*ease(z,1637.,1644.)*ease(z,1669.,1660.)*ease(y,151.,163.)
    return w*protect*(rim+upper+col-outside)


def profile(prior,now):
    out=now.copy()
    x,y,z=now.astype('f8').T*1000.
    a=(np.abs(x)<43.)&(y>109.)&(z>1559.)&(z<1614.)
    b=(np.abs(x)<19.)&(y>151.)&(z>1637.)&(z<1669.)
    out[a,1]=(y[a]+lower(np.abs(x[a]),y[a],z[a]))*.001
    out[b,1]=(y[b]+tip(x[b],y[b],z[b]))*.001
    return out


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    probe(*args,'HG',profile,['art','side','mouth','mirror','front','right','left','under'])
