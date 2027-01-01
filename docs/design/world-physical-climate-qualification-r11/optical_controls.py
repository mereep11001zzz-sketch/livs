"""Independent sphere calculation and actual Yang shape table slice.
Mie model assumes homogeneous sphere. No replacing actual snow with spheres.
"""
import json,pathlib,numpy as np,miepython
from scipy.special import spherical_jn,spherical_yn,roots_laguerre
R=pathlib.Path('reference')
def ri(phase):
 f=R/('Hale.yml' if phase=='liquid' else 'Warren-2008.yml')
 return np.array([[float(v) for v in t.split()] for t in f.read_text().splitlines() if len(t.split())==3 and t.strip()[0].isdigit()])
def index(phase,lam):
 a=ri(phase);assert a[0,0]<=lam<=a[-1,0];return np.interp(np.log(lam),np.log(a[:,0]),a[:,1])-1j*np.exp(np.interp(np.log(lam),np.log(a[:,0]),np.log(np.maximum(a[:,2],1e-30))))
def independent(m,x):
 # convention exp(-i omega t), outgoing h1, positive imaginary absorption.
 m=np.conj(m);n=np.arange(1,int(x+4*x**(1/3)+15)+1)
 j=spherical_jn(n,x);jd=spherical_jn(n,x,True);y=spherical_yn(n,x);yd=spherical_yn(n,x,True)
 p=x*j;pd=j+x*jd;h=x*(j+1j*y);hd=j+1j*y+x*(jd+1j*yd)
 jm=spherical_jn(n,m*x);jmd=spherical_jn(n,m*x,True);pm=m*x*jm;pmd=jm+m*x*jmd
 an=(m*pm*pd-p*pmd)/(m*pm*hd-h*pmd)
 bn=(pm*pd-m*p*pmd)/(pm*hd-m*h*pmd)
 qext=2/x**2*np.sum((2*n+1)*np.real(an+bn));qsca=2/x**2*np.sum((2*n+1)*(abs(an)**2+abs(bn)**2))
 return qext,qsca
checks=[];spectral=[];habits=[]
for phase in ['liquid','ice']:
 for lam in [.55,1.6,3.8,10.,20.,100.]:
  m=index(phase,lam)
  for x in [.1,1.,5.,20.,50.]:
   a=np.array(miepython.efficiencies_mx(m,x)[:2]);b=np.array(independent(m,x))
   checks.append(dict(phase=phase,lambda_um=lam,x=x,m=[m.real,m.imag],mie=a.tolist(),scipy=b.tolist(),relative=float(np.max(abs(a-b)/np.maximum(abs(b),1e-12)))))
  for L in [30.,100.,500.,1000.]:
   for n in [32,64,128]:
    x,w=roots_laguerre(n);D=x*L
    qe,qs,qb,g=miepython.efficiencies(m,D,lam)
    # Cross section m²/kg after number quadrature; physical mass denominator.
    rho=1000 if phase=='liquid' else 917
    area=np.pi/4*(D*1e-6)**2;mass=np.pi/6*(D*1e-6)**3*rho
    ext=float(np.dot(w,area*qe)/np.dot(w,mass));sca=float(np.dot(w,area*qs)/np.dot(w,mass));asym=float(np.dot(w,area*qs*g)/np.dot(w,area*qs))
    spectral.append(dict(phase=phase,lambda_um=lam,L_um=L,n=n,ext_m2kg=ext,sca_m2kg=sca,asym=asym))
# Independent, raw actual Yang habit data, at common volume-equivalent diameters.
for habit in ['solid_column','plate','column_8elements','plate_10elements','droxtal']:
 data=np.loadtxt(R/'grips/data/MIR'/habit/'Rough050/isca.dat')
 for lam in [.55,1.6,3.8,10.,20.]:
  wav=np.unique(data[:,0]);lam0=wav[np.argmin(abs(wav-lam))]
  d=data[data[:,0]==lam0];D,V,A,Q,ssa,g=d[:,1:].T
  Dv=(6*V/np.pi)**(1/3);ix=np.argsort(Dv)
  for target in [100.,300.,1000.,2000.]:
   if not Dv.min()<=target<=Dv.max():
    habits.append(dict(habit=habit,target_Dv_um=target,wavelength_um=float(lam0),supported=False));continue
   interp=lambda y:float(np.interp(np.log(target),np.log(Dv[ix]),y[ix]))
   v=interp(V);area=interp(A);ext=interp(A*Q)/(917*v*1e-18)*1e-12
   sca=interp(A*Q*ssa)/(917*v*1e-18)*1e-12
   habits.append(dict(habit=habit,target_Dv_um=target,wavelength_um=float(lam0),supported=True,max_dimension_um=interp(D),volume_um3=v,area_um2=area,effective_radius_um=.75*v/area,ext_m2kg=ext,ssa=sca/ext,g=interp(A*Q*ssa*g)/interp(A*Q*ssa)))
json.dump(dict(mie_checks=checks,spectral=spectral,habits=habits),open('optical-controls.json','w'),indent=2)
print('Mie independent checks',len(checks),'max relative',max(x['relative'] for x in checks))
print('PSD quadratures',len(spectral),'actual Yang habit rows',len(habits),'supported',sum(x['supported'] for x in habits))
