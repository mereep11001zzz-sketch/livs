"""Independent actual-grid ocean/stress and air rest fixtures for R04."""
import numpy as np,json
from coupled import Grid,phase
from transport import Transport,C0,CP,RHO,LV,M0
from pathlib import Path

def ocean(H, dt, perturbation):
 g=Grid(H,2*H,21600);t=Transport(g)
 E=CP*g.s*RHO*25*10;M=g.s*RHO*25;S=.035*M
 heat=np.zeros_like(E)
 if perturbation=='wind':t.u[:]=10
 if perturbation=='wave':
  t.eta=(.1*np.exp(-((np.degrees(g.lat)[:,None]+15)**2+(np.degrees(g.lon)[None,:]+140)**2)/(2*9**2)))*t.wet
  t.eta-=t.wet*np.sum(t.eta*t.wfrac)/np.sum(t.wfrac)
 ref=float(E.mean()+t.mechanical());m0=float(M.mean());s0=float(S.mean());e0=t.mechanical()
 mmax=smax=emax=0.
 for i in range(round(86400/dt)):
  E,M,S,h=t.ocean_step(E,M,S,dt,phase);heat+=h
  emax=max(emax,abs(float(E.mean()+heat.mean()+t.mechanical())-ref))
  mmax=max(mmax,abs(float(M.mean())-m0));smax=max(smax,abs(float(S.mean())-s0))
 return {'H':H,'dt':dt,'fixture':perturbation,'max_total_energy_residual_Jm2':emax,'max_water_residual_kg_m2':mmax,
 'max_salt_residual_kg_m2':smax,'initial_mechanical_Jm2':e0,'final_mechanical_Jm2':t.mechanical(),
 'max_current_mps':t.max_current,'max_eta_m':t.max_height,'max_wave_relative_energy_error':t.max_wave_energy_error,
 'max_pair_impulse_error':t.max_stress_impulse_error,'max_eta_volume_error_m':t.max_eta_volume_error,'air_residual_wind_mps':float(np.mean(t.u)),
 'passed_limited':bool(emax<1e-4 and mmax<1e-8 and smax<1e-8 and t.max_wave_energy_error<1e-12 and t.max_stress_impulse_error<1e-8 and t.max_eta_volume_error<1e-10 and (perturbation!='rest' or t.max_current==0 and t.max_height==0))}
def air_rest(H,dt):
 g=Grid(H,2*H,21600);t=Transport(g);A=C0*np.full(t.m.shape,20.);q=np.full(t.m.shape,10.);a0=A.copy();q0=q.copy()
 for _ in range(round(86400/dt)):A,q=t.air_step(A,q,dt)
 return {'H':H,'dt':dt,'max_A_error':float(abs(A-a0).max()),'max_q_error':float(abs(q-q0).max()),'max_velocity':t.max_air_speed,'passed_limited':bool(np.array_equal(A,a0) and np.array_equal(q,q0) and t.max_air_speed==0)}
r={'ocean':[ocean(H,dt,c) for H,dt in [(15,60),(30,25),(30,12.5)] for c in ['rest','wave','wind']],
'air_rest':[air_rest(H,dt) for H,dt in [(15,60),(30,25),(30,12.5)]]}
r['limited_all_pass']=all(x['passed_limited'] for x in r['ocean']+r['air_rest'])
Path('test-r04.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r,indent=2))
