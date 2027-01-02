"""R23 use true compatible adjoint, not unprojected approximate adjoint.
Krylov constraint projection uses actual rate and same pressure/mass pair.
No spectral reference or case-tuned weighting in RHS.
"""
from krylov_pv import KrylovPV
class ExactOne(KrylovPV):
 local_iterations=1
 def raw_adjoint(self,q):
  return self.curl_adjoint_area(q)
class ExactTwo(ExactOne):
 local_iterations=2
