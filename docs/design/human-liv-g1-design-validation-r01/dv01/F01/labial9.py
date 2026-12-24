"""F01 | Lower lip, oral corners and mental pad, measured in mm.
The local abscissa of the chin already contains the slight F01 deviation.
Only anterior depth changes. Height and mouth width are fixed.
"""
import numpy as np
from portrait import lower_plane
from scipy.interpolate import RectBivariateSpline
from field import gate

# Z, then columns sampled in distance to the lower-face midline.
AXES=np.array([0.,5.,10.,15.,20.,25.,31.,37.,42.])
TABLE=np.array([
 [1465,0.,0.,0.,0.,0.,0.,0.,0.,0.],
 [1471,.13,.14,.19,.30,.33,.26,.13,.03,0.],
 [1477,.69,.68,.62,.74,.81,.68,.41,.15,0.],
 [1483,1.39,1.37,1.3,1.24,1.08,.91,.52,.18,0.],
 [1489,1.98,1.96,1.84,1.64,1.51,1.21,.69,.22,0.],
 [1494,2.13,2.12,2.04,1.96,1.77,1.35,.79,.26,0.],
 [1498,1.18,1.19,1.45,1.88,1.87,1.51,.89,.30,0.],
 [1502,.39,.16,.17,.96,1.94,1.54,.91,.28,0.],
 [1505,.16,-.12,-.31,.60,1.58,1.27,.72,.21,0.],
 [1508,.21,.22,.01,.24,.91,.86,.57,.18,0.],
 [1512,.12,.06,-.15,.28,1.04,.89,.57,.16,0.],
 [1517,.08,.13,.28,.69,1.05,.87,.51,.11,0.],
 [1522,.06,.16,.37,.68,.85,.58,.20,.06,0.],
 [1528,0.,0.,0.,0.,0.,0.,0.,0.,0.]])

def chin(p):
    x,y,z=p.T
    ids=np.flatnonzero((y>95.)&(np.abs(x)<45.)&(z>1465.)&(z<1528.))
    x,y,z=p[ids].T
    a=lower_plane(x,z)[0]
    dd=TABLE[:,1:].copy()
    fit=RectBivariateSpline(TABLE[:,0],np.r_[-AXES[:0:-1],AXES],np.c_[dd[:,:0:-1],dd])
    support=gate(np.abs(a),42.,32.)*gate(y,95.,116.)*gate(z,1465.,1475.)*gate(z,1528.,1520.)
    dy=support*fit.ev(z,a)
    d=np.column_stack((np.zeros_like(a),dy,np.zeros_like(a)))
    ok=np.abs(dy)>1.e-5
    return ids[ok],d[ok]
