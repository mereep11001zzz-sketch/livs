"""R22 diagonal local curl metric, fixed geometry and current J.
The raw curl is an approximation to projected curl; actual C' rates still
enforce work/enstrophy and line minimization. No benchmark data enter metric.
"""
import numpy as np
from krylov_pv import KrylovPV
class DiagonalPV(KrylovPV):
 def __init__(self,m,omega):
  super().__init__(m,omega)
  # Gram blocks for each cell's three Cartesian velocity coefficients.
  # W=A, C_raw=A^-1 B VC; diagonal block of C_raw^T W C_raw.
  cols=[(self.B@v).multiply(1/np.sqrt(self.A)[:,None]).tocsr() for v in self.VC]
  self.curl_gram=np.stack([np.asarray(x.multiply(y).sum(axis=0)).ravel() for x in cols for y in cols],axis=1).reshape(-1,3,3)
 def residual_direction(self,v,h,J,J2):
  metric=np.einsum('ni,nij,nj->n',J,self.curl_gram,J)
  # True diagonal normal-equation preconditioner for scalar acceleration
  # along J. Limit near-stationary degeneracy with baseline directional
  # norm floor; no active-cell fitting.
  den=np.maximum(metric,np.finfo(float).eps*np.trace(self.curl_gram,axis1=1,axis2=2)*J2)
  c=np.divide(self.A*np.sum(v*J,axis=1),den,out=np.zeros(len(h)),where=(J2>1e-24)&(den>1e-60))
  return c[:,None]*J
class ThreeDirection(DiagonalPV):
 local_iterations=3
