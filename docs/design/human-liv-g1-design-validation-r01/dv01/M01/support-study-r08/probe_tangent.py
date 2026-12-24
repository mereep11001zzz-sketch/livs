"""鼻背と鼻柱、下口唇とオトガイの間に支持を分けた対照。HG とは独立。"""
from pathlib import Path
import sys
import numpy as np
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probe_taper import probe
from forms import B,G,ease


def lower(x,y,z):
    # 短い区間で下唇だけを押し込まない。口角から下後方へ広がる面に受ける。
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
    # 鼻尖の前後を鼻柱からの弧と鼻背から下る接面に分けて連続させる。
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


def profile(prior,now):
    out=now.copy()
    x,y,z=now.astype('f8').T*1000.
    a=(np.abs(x)<46.)&(y>106.)&(z>1559.)&(z<1612.)
    b=(np.abs(x)<19.)&(y>151.)&(z>1636.)&(z<1670.)
    out[a,1]=(y[a]+lower(np.abs(x[a]),y[a],z[a]))*.001
    out[b,1]=(y[b]+tip(x[b],y[b],z[b]))*.001
    return out


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    probe(*args,'HH',profile,['art','side','mouth','mirror','front','right','left','under'])
