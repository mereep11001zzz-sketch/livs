"""Independent spectral-in-latitude reference for nonlinear spherical axisymmetric SW.
Physical variables h, east velocity cos(phi)U, north velocity cos(phi)V; t*=Omega t.
No LIVS mesh/reconstruction imports. Use Chebyshev collocation and DOP853.
"""
from pathlib import Path
import json,time
import numpy as np
from scipy.integrate import solve_ivp
from scipy.interpolate import BarycentricInterpolator
from numpy.polynomial.legendre import leggauss
P=Path(__file__).parent;C=json.load(open(P/'PLAN.json'));g=C['gravity'];S=C['planet_equatorial_speed'];H=3000.
def initial(x,c):
 a,b=c['U0'],c['U2'];U=a+b*x*x
 # steady zonal balance gh_mu = -mu(U²+2SU), then independent height and meridional perturbation.
 h=H-((a*a+2*S*a)*x*x/2+(2*a*b+2*S*b)*x**4/4+b*b*x**6/6)/g
 h+=c['h_perturb_m']*(.5*(3*x*x-1)+.15*np.sin(2.7*x));V=c['V_perturb_m_s']*(1+.3*x-.2*x*x)
 return np.array([h,U,V])
def nodes(N):
 x=np.cos(np.pi*np.arange(N+1)/N);w=np.ones(N+1);w[[0,-1]]=2;w*=(-1.)**np.arange(N+1);dx=x[:,None]-x[None,:]
 D=(w[:,None]/w[None,:])/(dx+np.eye(N+1));D-=np.diag(D.sum(axis=1));assert np.max(abs(D@x-1))<1e-10
 return x,D
def integrate(N,c,rtol,atol):
 x,D=nodes(N);q=1-x*x;y=initial(x,c);T=C['horizon']
 def rhs(t,w):
  h,U,V=w.reshape(3,-1);return np.array([-D@(q*h*V)/S, -q*V*(D@U)/S+2*x*U*V/S+2*x*V, -q*V*(D@V)/S+x*(V*V-U*U)/S-2*x*U-g*(D@h)/S]).ravel()
 sol=solve_ivp(rhs,[0,T],y.ravel(),method='DOP853',rtol=rtol,atol=atol,max_step=C['reference_max_step'],t_eval=np.linspace(0,T,41));assert sol.success,sol.message
 states=sol.y.T.reshape(-1,3,N+1);qx,qw=leggauss(max(180,N*2));mass=[];energy=[];pv=[]
 for state in states:
  h,U,V=BarycentricInterpolator(x,state,axis=1,rng=0)(qx);vort=BarycentricInterpolator(x,-D@(q*state[1]),rng=0)(qx)+2*S*qx
  mass.append(np.dot(qw,h));energy.append(np.dot(qw,.5*h*(1-qx*qx)*(U*U+V*V)+.5*g*h*h));pv.append(np.dot(qw,vort*vort/(2*h)))
 yend=states[-1];data=dict(name=c['name'],N=N,rtol=rtol,atol=atol,nfev=sol.nfev,x=x.tolist(),h=yend[0].tolist(),U=yend[1].tolist(),V=yend[2].tolist(),mass_relative=float(max(abs(np.asarray(mass)-mass[0]))/mass[0]),energy_relative=float(max(abs(np.asarray(energy)-energy[0]))/energy[0]),pv_enstrophy_relative=float(max(abs(np.asarray(pv)-pv[0]))/pv[0]),min_depth=float(states[:,0].min()),max_change_h=float(abs(yend[0]-y[0]).max()))
 return data
if __name__=='__main__':
 runs=[]
 for c in C['cases']:
  for N,rtol in [(48,1e-10),(72,1e-10),(96,1e-10),(96,1e-12)]:
   r=integrate(N,c,rtol,rtol/10);runs.append(r);print(c['name'],N,rtol,r['nfev'],r['mass_relative'],r['energy_relative'],r['pv_enstrophy_relative'],flush=True);(P/'REFERENCE-RESULTS.json').write_text(json.dumps(runs,indent=2)+'\n')
