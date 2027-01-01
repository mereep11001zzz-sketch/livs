"""R13 local candidate. All dimensions SI. Separate dry ice/rime mass and
deposition envelope volume. Geometry derived from pinned Yang habits;
rime envelope/area interpolation and fragility are research hypotheses."""
from dataclasses import dataclass,replace
import math,json,numpy as np
from pathlib import Path
from scipy.interpolate import PchipInterpolator
RHO_I=917.;G=9.81;LF=333700.
TABLE=json.loads(Path(__file__).with_name('yang-geometry.json').read_text())
def interp(x,y,q,pchip=False):
 if q<x[0] or q>x[-1]:raise ValueError('outside measured/table support')
 return float(np.exp(PchipInterpolator(np.log(x),np.log(y))(np.log(q)))) if pchip else float(np.exp(np.interp(np.log(q),np.log(x),np.log(y))))
def habit_geometry(h,d,subset=None,pchip=False):
 t=TABLE[h];x=np.array(t['D_um'])*1e-6;m=np.array(t['V_um3'])*1e-18*RHO_I;a=np.array(t['A_um2'])*1e-12
 if subset is not None:x,m,a=x[subset],m[subset],a[subset]
 return interp(x,m,d,pchip),interp(x,a,d,pchip)
def dry_geo(h,m):
 t=TABLE[h];x=np.array(t['D_um'])*1e-6;mm=np.array(t['V_um3'])*1e-18*RHO_I;a=np.array(t['A_um2'])*1e-12
 if not np.all(np.diff(mm)>0):raise ValueError('nonmonotone mass table')
 d=interp(mm,x,m)
 return d,interp(x,a,d)
def speed(m,d,a,T,p):
 ar=a/(math.pi*d*d/4)
 if not 0<ar<=1+1e-8 or not (T>0 and p>0 and m>0):raise ValueError('invalid geometry')
 rho=p/(287.05*T);mu=1.72e-5*393/(T+120)*(T/273.)**1.5
 X=8*rho*m*G/(math.pi*mu**2*math.sqrt(ar))
 # stable sqrt(1+y)-1 evaluation
 y=4*math.sqrt(X/.35)/64;z=y/(math.sqrt(1+y)+1)
 Re=16*z*z
 return Re*mu/(rho*d)
def deposition_density(T,d,v):
 if T>=273.15 or T<=0 or d<=0 or v<0:raise ValueError('not dry cloud riming domain')
 ri=max(1.,min(12.,.5e6*d*v/max(.001,273.15-T)))
 return 1000*(.051+.114*ri-.0055*ri**2) if ri<=8 else 611+72.25*(ri-8)
@dataclass(frozen=True)
class Ice:
 dry:float
 rime:float
 rvol:float
 habit:str
 @property
 def mass(self):return self.dry+self.rime
 @property
 def fraction(self):return self.rime/self.mass
 def validate(self):
  if self.dry<0 or self.rime<0 or self.mass<=0 or self.rvol<0 or (self.rime==0)!=(self.rvol==0):raise ValueError('invalid ice state')
  if self.rime and not 50-1e-9<=self.rime/self.rvol<=900+1e-9:raise ValueError('rime density outside P3 candidate domain')
  return self
 def geometry(self):
  self.validate()
  if self.dry:
   d0,a0=dry_geo(self.habit,self.dry);V0=math.pi/6*d0**3
  else:d0=a0=V0=0.
  # candidate: rime fills dry envelope pores first; growth expands only for excess volume.
  # rime volume includes voids inside rime, dry Vsolid does not.
  envelope=max(V0,self.dry/RHO_I+self.rvol)
  d=(6*envelope/math.pi)**(1/3)
  f=min(1.,self.rvol/max(V0-self.dry/RHO_I,1e-60))
  ar0=a0/(math.pi*d0*d0/4) if d0 else 1.
  a=math.pi*d*d/4*(ar0+(1-ar0)*f)
  assert self.mass/RHO_I<=envelope*(1+1e-10)
  return dict(D=d,A=a,bulk_density=self.mass/envelope,area_ratio=a/(math.pi*d*d/4),rime_density=(self.rime/self.rvol if self.rime else None))
 def accrete(self,dm,T,dropD,v,heat_capacity_J_per_K=None):
  if dm<0:raise ValueError('negative accretion')
  if heat_capacity_J_per_K is not None:
   dm=min(dm,max(0.,273.15-T)*heat_capacity_J_per_K/LF)
  rho=deposition_density(T,dropD,v)
  return replace(self,rime=self.rime+dm,rvol=self.rvol+dm/rho).validate(),dm,dm*LF
 def join(self,other,habit):
  return Ice(self.dry+other.dry,self.rime+other.rime,self.rvol+other.rvol,habit).validate()
 def scale(self,f):
  if not 0<f<=1:raise ValueError('invalid mass fraction')
  return Ice(self.dry*f,self.rime*f,self.rvol*f,self.habit).validate()
def cke(a,b,v):return .5*a*b/(a+b)*v*v
def ph17_expected(m1,m2,dsmall,v,rime_fraction,asperity_density,C=3.86e4):
 # Published functional form, ACP2024 A3 sensitivity only: C as selected by that
 # study; A not fixed by available evidence, swept explicitly, not calibrated.
 K=cke(m1,m2,v);cap=math.pi*dsmall*dsmall*asperity_density
 gamma=.5-.25*rime_fraction
 return -cap*math.expm1(-(C*K/cap)**gamma),K
def fragment(parent,other,v,A_density,fragment_mass,eta,work_surface):
 # Two parent particles remain as residuals, plus expected secondary count
 # from the smaller. Candidate physical budget; fractional number is an ensemble mean.
 # Energy closure uses selected work-area sensitivity, not measured fracture mechanics.
 small,big=sorted([parent,other],key=lambda i:i.mass)
 d=small.geometry()['D'];n,K=ph17_expected(small.mass,big.mass,d,v,small.fraction,A_density)
 if fragment_mass>=small.mass:raise ValueError('fragment must be smaller')
 frag=small.scale(fragment_mass/small.mass)
 # New exposed area approximation of two surfaces: 2*pi*d_eq^2/4 per fragment
 deq=(6*fragment_mass/(math.pi*RHO_I))**(1/3)
 unit_work=work_surface*math.pi*deq**2/2
 n_limit_mass=.5*small.mass/fragment_mass
 n_limit_energy=eta*K/unit_work
 emitted=min(n,n_limit_mass,n_limit_energy)
 left=small.scale(1-emitted*fragment_mass/small.mass)
 return left,big,frag,emitted,dict(expected=n,energy=K,emitted=emitted,work=emitted*unit_work,available=eta*K,mass_limit=n_limit_mass,energy_limit=n_limit_energy)
class Cohorts:
 """Each cohort has exact mass, N, interval index as lookup only. No nodal 
 projection. Genuine boundary crossings remain explicit. No claim of bounded
 long-run complexity; subsequent compression requires independent tests."""
 def __init__(self,p):self.p=np.array(p);self.c=[];self.overflow=[]
 def add(self,n,m):
  if n<0 or m<0:raise ValueError
  if not n or not m:return
  if m>self.p[-1]:self.overflow.append((n,m));return
  self.c.append((n,m,int(np.searchsorted(self.p,m))))
 def grow(self,delta):
  old=self.c;assert not self.overflow
  self.c=[];total=sum(n*m**(1/3) for n,m,_ in old)
  for n,m,_ in old:self.add(n,m+delta*m**(1/3)/total)
 def totals(self):return sum(n*m for n,m,_ in self.c)+sum(n*m for n,m in self.overflow),sum(n for n,_,_ in self.c)+sum(n for n,_ in self.overflow)
