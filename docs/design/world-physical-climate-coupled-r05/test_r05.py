"""Closed pair, phase repartition, active-ice and layer tests."""
import numpy as np,json
from coupled import Grid,phase
from transport import Transport,pair,repartition,RHO,CP,LF
from pathlib import Path
def pair_test():
 a=np.array([12.,-2.,5.,4.]);b=np.array([1.,5.,5.,-1.]);ma=np.array([8000.,25*RHO,150*RHO,0.]);mb=np.array([25*RHO,150*RHO,917.,100.])
 na,nb,h,p=pair(a,b,ma,mb,np.array([.1,.05,.2,.3]),3600.)
 exact=float(np.max(abs(ma*a+mb*b-ma*na-mb*nb)))
 err=float(np.max(abs(.5*(ma*a*a+mb*b*b)-.5*(ma*na*na+mb*nb*nb)-h)))
 return {'type':'pair exchange','max_momentum_error':exact,'max_energy_error':err,'min_heat':float(h.min()),'inactive_exact':bool(na[-1]==a[-1] and nb[-1]==b[-1]),'equal_velocity_exact':bool(na[2]==a[2] and nb[2]==b[2]),'pass':exact<1e-8 and err<1e-8 and bool(np.all(h>=-1e-8)) and na[-1]==a[-1] and nb[-1]==b[-1] and na[2]==a[2] and nb[2]==b[2]}
def partition_test():
 s=np.array([2.,1.,-3.,0.]);i=np.array([0.,4.,2.,0.]);m=np.array([25.,18.,20.,0.]);j=np.array([0.,7.,5.,25.]);newj=np.array([5.,0.,20.,20.])
 ns,ni,nm,h,p=repartition(s,i,m,j,newj)
 E0=.5*(m*s*s+j*i*i);E1=.5*(nm*ns*ns+newj*ni*ni)
 pe=float(np.max(abs(m*s+j*i-nm*ns-newj*ni)));ee=float(np.max(abs(E0-E1-h)))
 return {'type':'phase repartition','max_momentum_error':pe,'max_energy_error':ee,'min_heat':float(h.min()),'pass':pe<1e-10 and ee<1e-10 and bool(np.all(h>=-1e-10)) and np.allclose(nm+newj,m+j)}
def ocean(H,dt,kind):
 g=Grid(H,2*H,21600);t=Transport(g)
 M=g.s*RHO*25;S=.035*M;E=CP*M*10;Ed=g.s*CP*RHO*150*6;heat=np.zeros_like(E)
 if kind=='ice':
  E=-LF*M*.25; t.u[:]=10
 if kind=='wind':t.u[:]=10
 if kind=='wave':
  t.eta=(.10*np.exp(-((np.degrees(g.lat)[:,None]+15)**2+(np.degrees(g.lon)[None,:]+140)**2)/(2*9**2)))*t.wet
  t.eta-=t.wet*np.sum(t.eta*t.wfrac)/np.sum(t.wfrac)
 ref=float(E.mean()+Ed.mean()+t.mechanical());m0=float(M.mean());s0=float(S.mean());e0=t.mechanical();emax=mmax=smax=0.
 for i in range(round(86400/dt)):
  E,M,S,Ed,h=t.ocean_step(E,M,S,Ed,dt,phase);heat+=h
  emax=max(emax,abs(float(E.mean()+Ed.mean()+heat.mean()+t.mechanical())-ref))
  mmax=max(mmax,abs(float(M.mean())-m0));smax=max(smax,abs(float(S.mean())-s0))
 passes=emax<1e-3 and mmax<1e-7 and smax<1e-8 and t.max_wave_energy_error<1e-12 and t.max_stress_impulse_error<1e-8 and t.max_repartition_impulse_error<1e-8 and t.max_eta_volume_error<1e-10 
 if kind=='rest':passes=passes and t.max_surface_current==0 and t.max_deep_current==0 and t.max_ice_current==0
 if kind=='ice':passes=passes and t.max_ice_current>0 and t.max_ice_face_fraction>.1 and t.heat_atm_ice>0 and t.heat_water_ice>0
 if kind in ('wind','ice'):passes=passes and t.max_surface_current>t.max_deep_current and t.heat_water_deep>0
 return {'H':H,'dt':dt,'fixture':kind,'max_total_energy_error_Jm2':emax,'max_water_error':mmax,'max_salt_error':smax,'max_surface':t.max_surface_current,'max_deep':t.max_deep_current,'max_ice':t.max_ice_current,'max_ice_fraction':t.max_ice_face_fraction,'max_wave_energy_error':t.max_wave_energy_error,'max_pair_error':t.max_stress_impulse_error,'max_phase_error':t.max_repartition_impulse_error,'heat_atm_ice':t.heat_atm_ice,'heat_water_ice':t.heat_water_ice,'heat_water_deep':t.heat_water_deep,'max_eta':t.max_height,'pass':bool(passes)}
r={'pair':pair_test(),'phase':partition_test(),'ocean':[ocean(H,dt,c) for H,dt in [(15,60),(30,25),(30,12.5)] for c in ['rest','wave','wind','ice']]}
r['all_limited_pass']=bool(r['pair']['pass'] and r['phase']['pass'] and all(x['pass'] for x in r['ocean']))
Path('test-r05.json').write_text(json.dumps(r,indent=2,default=lambda x:x.item())+'\n');print(json.dumps(r,indent=2,default=lambda x:x.item()))
