"""R08: use least-squares radial curl for rotational force, without changing mass/pressure pairing."""
import numpy as np
from scipy.sparse import diags
from local_adjoint import Adj
class CurlCorrected(Adj):
 fraction=.5
 curl_mix=1.
 def __init__(self,m,omega):
  super().__init__(m,omega)
  # radial curl: p_x(d_y u_z-d_z u_y)+p_y(d_z u_x-d_x u_z)+p_z(d_x u_y-d_y u_x)
  x,y,z=self.p.T;Gx,Gy,Gz=self.G
  self.C=[diags(y)@Gz-diags(z)@Gy,diags(z)@Gx-diags(x)@Gz,diags(x)@Gy-diags(y)@Gx]
 def vert(self,u):
  old=super().vert(u)
  if self.curl_mix==0.:return old
  raw=sum(M@u[:,k] for k,M in enumerate(self.C))
  # Enforce globally zero integral of curl for closed sphere; no circulation theorem claimed.
  raw-=np.dot(self.A,raw)/self.A.sum()
  return (1-self.curl_mix)*old+self.curl_mix*raw
