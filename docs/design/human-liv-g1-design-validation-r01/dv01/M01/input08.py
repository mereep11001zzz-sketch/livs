"""第8稿の支持面の強さ。左右を同時に指定する値と片側だけの係数を分ける。"""
from forms import ease
import numpy as np

FACTORS=('forehead','socket','cheek','ala','muzzle','jaw','throat',
         'shoulder','thorax','back','elbow','forearm','abdomen','pelvis','thigh','knee','calf','ankle','briefs')


def weights(changes=None,initial=1.):
    """0 は第7稿、1 は試案の全量。局所の指定は同じ値の左右同時指定より優先。"""
    if not 0.<=initial<=1.:
        raise ValueError(initial)
    out={code:float(initial) for k in FACTORS for code in (k,k+'.R',k+'.L')}
    edits={k:float(v) for k,v in (changes or {}).items()}
    for key in sorted(edits):
        value=edits[key]
        if key not in out:
            raise KeyError(key)
        if not 0.<=value<=1.:
            raise ValueError(key)
        if key in FACTORS:
            out[key+'.R']=out[key+'.L']=value
        out[key]=value
    return out


def level(controls,name,x,width):
    if controls is None:
        return 1.
    # 正中は両側同時指定を保持。片側だけの入力は正中を越えず C1 で消える。
    mid=controls[name]
    r=controls[name+'.R']
    l=controls[name+'.L']
    if r==l==mid:
        return mid
    return mid+(r-mid)*ease(x,0.,width)+(l-mid)*ease(-x,0.,width)
