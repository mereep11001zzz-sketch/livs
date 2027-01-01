"""Fixed-reservoir spectral sublimation: exact individual D^2 solution
versus retained interval mean. Diagnostic, not full microphysics."""
import numpy as np,json,math
from moving_column import edges
from vapor_physics import props,saturation
from scipy.special import ndtri
rho=917.;T=258.15;p=85000.;S=-.4;R=props(T,p,saturation(T,True)*(1+S),True)[-1]
x=ndtri((np.arange(100000)+.5)/100000);w=np.full(len(x),1./len(x))
rows=[]
for median,sigma in [(20e-6,.35),(200e-6,.5),(1000e-6,.6)]:
 D=median*np.exp(sigma*x);q=math.pi/6*rho*D**3
 # finite support chosen independently of grid, same input used each time
 good=(D>=.5e-6)&(D<=.008);D=D[good];w0=w[good]/w[good].sum();m=q[good]
 for fraction in (.25,.75,1.,1.5):
  dt=fraction*median**2*rho*R/(8*abs(S))
  def evolve(d):return np.maximum(0.,d*d+8*S*dt/(rho*R))**.5
  target=evolve(D);Nref=w0[target>0].sum();Mref=np.dot(w0,math.pi/6*rho*target**3);M0=np.dot(w0,m)
  for B in (32,48,64,96):
   pos=np.searchsorted(edges(B),m);count=np.bincount(pos,weights=w0,minlength=len(edges(B)));mass=np.bincount(pos,weights=w0*m,minlength=len(edges(B)))
   mask=count>0;diam=(6*mass[mask]/count[mask]/(math.pi*rho))**(1/3);fin=evolve(diam)
   N=count[mask][fin>0].sum();M=np.dot(count[mask],math.pi/6*rho*fin**3)
   # error as fractions of initial totals, no unstable relative-to-near-zero
   rows.append(dict(median=median,sigma=sigma,fraction=fraction,dt=dt,B=B,number_reference=Nref,number_approx=N,mass_reference=Mref/M0,mass_approx=M/M0,number_abs_error=abs(N-Nref),mass_abs_error=abs(M-Mref)/M0,passed=None))
json.dump(rows,open('spectral-results.json','w'),indent=2)
for B in (32,48,64,96):
 z=[r for r in rows if r['B']==B]
 print(B,'max errors',max(r['number_abs_error'] for r in z),max(r['mass_abs_error'] for r in z))
