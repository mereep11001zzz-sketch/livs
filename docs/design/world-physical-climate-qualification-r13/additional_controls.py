import json,itertools,subprocess,math,numpy as np
from ice_model import *
r=[];inputs=[]
# Deposition history: unequal densities mixed as volume, not arithmetic mean.
for h,seq in itertools.product(['plate','column_8elements','solid_column','droxtal'],[(0,1,2),(2,1,0),(0,2,1)]):
 m,_=habit_geometry(h,1e-3);x=Ice(m,0,0,h);spec=[(253.15,10e-6,.5),(263.15,20e-6,2.),(271.15,30e-6,3.)];a=[]
 for i in seq:
  T,d,v=spec[i];x,dm,heat=x.accrete((i+1)*.15*m,T,d,v);a.append((dm,deposition_density(T,d,v)))
 expected=sum(q for q,_ in a)/sum(q/rho for q,rho in a)
 # convert to mixing-ratio scale since the P3 function is bulk per dry-air kg.
 scale=1e-4/x.mass;inputs.append((263.15,20e-6,1.,x.mass*scale,x.rime*scale,x.rvol*scale))
 r.append(dict(habit=h,seq=seq,rime_mass=x.rime,rime_volume=x.rvol,rho=x.rime/x.rvol,expected=expected,arithmetic_mean=sum(q*rho for q,rho in a)/sum(q for q,_ in a),**x.geometry()))
q=subprocess.run(['./p3_reference'],input='\n'.join(' '.join(map(str,x)) for x in inputs)+'\n',text=True,capture_output=True,check=True)
for x,line in zip(r,q.stdout.splitlines()):
 x['P3_density']=float(line.split()[-1]);x['error']=abs(x['P3_density']-x['rho'])
json.dump(r,open('rime-history-results.json','w'),indent=2)
# Reference geometry/optics: exact same tabulated max D, not same mass.
o=[]
for h,t in TABLE.items():
 D=np.array(t['D_um'])*1e-6;V=np.array(t['V_um3'])*1e-18;A=np.array(t['A_um2'])*1e-12;Q=np.array(t['Qext'])
 for d in (100e-6,300e-6,1e-3,3e-3):
  mm,aa=habit_geometry(h,d);q=interp(D,Q,d)
  o.append(dict(habit=h,D=d,lambda_um=t['wavelength_um'],m=mm,A=aa,extinction_per_kg=q*aa/mm,effective_radius=3*mm/(4*RHO_I*aa)))
json.dump(o,open('dry-optical-geometry.json','w'),indent=2)
print('history max density error',max(x['error'] for x in r),'optical',len(o))
