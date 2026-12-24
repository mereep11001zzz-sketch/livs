"""HE の目頭の下で 3.5 mm だけで消える補正を、眉弓由来の成分で長く消す対照。"""
from pathlib import Path
import sys
import numpy as np
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probe_taper import probe
import head_planes
from forms import B,ease


def falloff(prior,now):
    """眼窩の力点から頬の方向へ、元の広い支持面の減衰をそのまま用いる。"""
    sx,y,z=prior.astype('f8').T*1000.
    x=np.abs(sx)
    gate=(x>2.)&(x<24.)&(z>1670.)&(z<1704.)&(y>83.)
    a,b,c=x[gate],y[gate],z[gate]
    weight=.97*B(a-12.,c-1684.,6.3,11.7)
    weight*=ease(a,2.,8.)*ease(a,24.,18.)*ease(c,1704.,1699.)
    diff=head_planes.ridge(a,b,c,np.sign(sx[gate]),'D')
    out=now.copy()
    out[gate,1]=(now[gate,1].astype('f8')-weight*diff*.001)
    return out


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    probe(*args,'HF',falloff,['frontal','turnedL','turnedR','reflectedL','art','orbit','left','mirror'])
