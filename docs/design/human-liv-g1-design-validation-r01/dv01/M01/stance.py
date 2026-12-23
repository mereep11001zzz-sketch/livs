"""自然立位の重心線案。足首の床投影は動かさず、前後のみを設計する。"""
import numpy as np
from forms import at, ease

# 高さ・同じ高さでの整列前からの前方移動量。頭部は変形させず並進。
CHAIN = ((0.,0.),(135.,0.),(350.,11.),(541.,27.),(693.,24.),
         (880.,20.),(1010.,22.),(1125.,26.),(1320.,26.),(1438.,26.),
         (1510.,31.),(1540.,32.),(1820.,32.))
HEAD = CHAIN[-1][1]


def shift(x,z):
    depth, = at(np.asarray(z),CHAIN,True)
    # 肘から掌は体幹の前方寄り。下着および大腿とは別の姿勢提案。
    arm = ease(np.abs(x),213.,246.)*ease(z,1320.,1100.)*ease(z,625.,695.)
    wrist = 5.8+10.5*ease(z,1116.,879.)
    return depth+arm*wrist


def placed(p):
    if p is None:
        return None
    x,y,z = p
    return [float(x),float(y+shift(x,z)),float(z)]


def apply(V,A,Vtr):
    # Aの肩まわりの変形は局所座標で計算した差分をそのまま保つ。
    delta=shift(V[:,0],V[:,2])
    V[:,1]+=delta
    A[:,1]+=delta
    Vtr[:,1]+=shift(Vtr[:,0],Vtr[:,2])
