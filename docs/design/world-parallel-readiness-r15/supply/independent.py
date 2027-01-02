from model import *
from scipy.integrate import quad,solve_ivp
from dynamics import COEF
def linear_integral(hlo,hhi,z0,z1):
 # integral over t∈[0,1] of [hhi-max(hlo,z(t))]_+^(3/2), closed form.
 a,b=sorted((z0,z1));H=hhi-hlo
 if H<=0:return 0.
 if a==b:return max(hhi-max(hlo,a),0)**1.5
 submerged=np.clip(hlo-a,0,b-a)*H**1.5
 lo=max(a,hlo);hi=min(b,hhi);partial=0. if hi<=lo else .4*((hhi-lo)**2.5-(hhi-hi)**2.5)
 return float((submerged+partial)/(b-a))
def profile_exact(hi,lo,points):
 return np.mean([linear_integral(lo,hi,a,b) for a,b in zip(points[:-1],points[1:])])
rows=[]
for a,b in [(0,0),(0,3),(-2,1),(3,0)]:
 for lo,hi in [(0,0),(0,.5),(-1,2),(2,3),(4,5),(1,0)]:
  exact=linear_integral(lo,hi,a,b)
  ref=quad(lambda t:max(hi-max(lo,a+(b-a)*t),0)**1.5,0,1,epsabs=1e-11,points=[x for x in [(lo-a)/(b-a),(hi-a)/(b-a)] if 0<x<1] if a!=b else None)[0]
  err=abs(exact-ref);assert err<1e-9
  rows.append(dict(z0=a,z1=b,downstream_stage_m=lo,upstream_stage_m=hi,exact_integral=exact,quadrature_integral=ref,absolute_error=err,passed=True))
write('EDGE-ANALYTIC.tsv',rows)
# known V=A d for flat reservoir, V=A d^2 / 2 below ramp top (z=x ∈[0,1]), h exact.
def h1(v,A,kind):
 if kind=='flat':return v/A
 return np.sqrt(2*v/A) if v<.5*A else v/A+.5
def cv(h,A,kind):
 if kind=='flat':return A*max(h,0)
 return A*h*h/2 if h<1 else A*(h-.5)
tests=[]
for kind in ('flat','ramp'):
 for crest in (0.,.5,1.5):
  A1,A2=2.,3.;initial=np.array([3.,0.]);w=.02
  def rhs(t,v):
   H1,H2=[h1(max(0.,x),a,kind) for x,a in zip(v,(A1,A2))]
   q=COEF*w*max(H1-max(H2,crest),0)**1.5
   return [-q,q]
  ref=solve_ivp(rhs,(0,10),initial,rtol=1e-11,atol=1e-12,max_step=.01).y[:,-1]
  for dt in (.25,.125,.0625):
   v=initial.copy()
   for _ in range(round(10/dt)):
    q=min(v[0],rhs(0,v)[1]*dt);v[0]-=q;v[1]+=q
   mass=abs(float(v.sum()-initial.sum()));error=float(abs(v-ref).sum());assert mass<1e-12 and all(v>=0)
   tests.append(dict(kind=kind,crest_m=crest,dt_s=dt,known_initial_m3=3.,independent_scipy_final_m3=ref.tolist(),conservative_final_m3=v.tolist(),L1_m3=error,mass_residual_m3=mass,actual_qualified=False))
dump('INDEPENDENT-RESERVOIR-ODE.json',tests)
