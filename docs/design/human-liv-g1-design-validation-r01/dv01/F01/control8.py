"""F01 DV01-08 | Bounded independent support weights.

All geometry queries use the original F01 side, in world mm. .R is the
subject's right (+X). Midline controls are distinct wherever a support rolls
across both sides. No user-facing slider, clinical range or motion is implied.
"""
import numpy as np
from field import gate

FACE=('H03.malar','H02.temple','H02.upper','H02.lower','H02.medial',
      'H02.edge','H02.cant','H03.buccal','H05.oral','H05.jaw')
FIGURE=('U01.crest','U01.axilla','U02.posterior','U03.radial','U03.carpus',
        'T03.ilium','L01.thigh','L01.patella','L02.tibia','L02.heel')
CLOTH=('C01.Bra','C01.Briefs')
MID={'H05.oral':6.,'H05.jaw':9.,'C01.Bra':19.}
KEYS=tuple(f'{patch}.{side}' for patch in FACE+FIGURE+CLOTH
           for side in ('RLM' if patch in MID else 'RL'))


def validate(coefficients):
    if coefficients is None:
        return
    for name,x in coefficients.items():
        if name not in KEYS or isinstance(x,bool) or not 0.<=float(x)<=1.:
            raise ValueError(f'Unsupported patch or trial coefficient {name}={x}')


def gain(key,x,coefficients):
    if coefficients is None:
        return 1.
    left,right=(float(coefficients.get(key+'.'+side,0.)) for side in ('L','R'))
    k=np.where(x>0,right,left)
    if key in MID:
        centre=float(coefficients.get(key+'.M',0.))
        k=centre+gate(np.abs(x),0.,MID[key])*(k-centre)
    return k


def offset(key,p,d,coefficients):
    if coefficients is None:
        return d
    return gain(key,p[:,0],coefficients)[:,None]*d
