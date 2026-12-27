"""Independent algebraic test of phase law and actual ice-state replay under W141 scheduler."""
import importlib.util, sys, numpy as np, json, hashlib
from pathlib import Path
P=Path('w142-climate')
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
c=load('climate142',P/'coupled-ice.py');clock=load('clock141','w141-hydro/clock-contract.py')
rng=np.random.default_rng(142)
rows=[]
def gate(name,ok,**detail):
 rows.append(dict(name=name,passed=bool(ok),**detail))
# Integer exact physical fixtures with independent expected enthalpy/temperature.
mass=20.;base=640000.
for label,w,h,b,expect in [
 ('liquid_at_5',mass,5*(base+4186*mass),base,(5,20,0)),
 ('freeze_half',mass,-334000*10,base,(0,10,10)),
 ('boundary_all_liquid',mass,0,base,(0,20,0)),
 ('boundary_all_solid',mass,-334000*20,base,(0,0,20)),
 ('solid_at_minus_7',mass,-334000*20-7*(base+2100*20),base,(-7,0,20)),
 ('no_water_soil',0,-8*base,base,(-8,0,0)),
 ('melt_3_of_8',8,-334000*5,0,(0,3,5))]:
 actual=c.phase(w,h,b)
 gate(label,np.allclose(actual,expect,atol=1e-10,rtol=0),actual=[float(x) for x in actual],expected=list(expect))
# Exact energy injections cross all phase boundaries then reverse.
w=37.;b=850.
h0=4*(b+4186*w)
# final -6 C all ice. Then start over from that H with positive same energy.
h1=-334000*w-6*(b+2100*w)
q=h1-h0
s0=c.phase(w,h0,b);s1=c.phase(w,h0+q,b);s2=c.phase(w,h1-q,b)
gate('cycle_full_freeze_then_melt',np.allclose(s1,[-6,0,w],atol=1e-9) and np.array_equal(s0,s2),energy_J_m2=q,state_after_freeze=[float(x) for x in s1],state_after_melt=[float(x) for x in s2])
# Random phase targets generated from independent analytic branch using arbitrary W/B.
W=rng.uniform(.01,10000.,2048);B=rng.uniform(0,640000.,2048);T=rng.uniform(-78,59,2048);I=np.where(T<0,W,0);mix=rng.random(2048)<.33;T[mix]=0;I[mix]=W[mix]*rng.random(sum(mix));L=W-I
H=B*T+4186*L*T+2100*I*T-334000*I
actual=c.phase(W,H,B)
err=max(np.max(np.abs(a-e)/np.maximum(abs(e),1.)) for a,e in zip(actual,(T,L,I)))
errh=np.max(np.abs(c.reconstruct(*actual,B)-H)/np.maximum(abs(H),1.))
gate('random_2048_analytic_phase_points',err<=1e-10 and errh<=1e-12,phase_relative_error=float(err),enthalpy_relative_error=float(errh),count=len(W))
# Inputs not permitted by phase contract.
for label,args in [('mass_negative',(-1,0,1)),('capacity_negative',(1,1,-1)),('capacity_nan',(1,1,np.nan)),('mass_nan',(np.nan,1,0)),('infinite_enthalpy',(1,np.inf,0)),('no_store',(0,0,0))]:
 rejected=False
 try:c.phase(*args)
 except RuntimeError:rejected=True
 gate(label,rejected)
# Face test independently derive edge conductance and equal-opposite rates.
T=np.arange(c.N,dtype=float)*.5;I=np.zeros(c.N);I[1]=917.;I[3]=1834.
a,q=c.surface_feedback(T,I)
q_expected=np.zeros(c.N)
for i in range(11):
 k=1/(1+(I[i]+I[i+1])/(917*2*2.2))
 f=k*(T[i]-T[i+1])
 q_expected[i]-=f;q_expected[i+1]+=f
gate('ice_resistance_and_equal_opposite_flux',np.allclose(q,q_expected,atol=1e-14) and abs(q.sum())<=1e-14,flux_sum=float(q.sum()),max_error=float(max(abs(q-q_expected))))
gate('ice_albedo_boundary',a[0]==.07 and abs(a[1]-.55)<1e-15 and a[12]==.18 and a[13]==.18)
# Actual solver cold-state checkpoint/restart in four physical clock configurations.
for mode in [56,365]:
 for dt in [3600,1800]:
  cl=clock.Clock(0,0,mode,dt);direct=c.initialise(1000.,True);direct['HS'][:6]=-334000*10.;s=c.load_bytes(c.state_bytes(direct));year=mode*c.DAY
  init=c.totals(s);target=86400+123;chunks=[15001,30217,10000,target-55218]
  saves=0
  max_energy=max_water=0.
  def evaluate():
   global max_energy,max_water
   r=c.totals(s)-init-np.array([0.,0.,s['SW']-s['OLR']])
   max_energy=max(max_energy,abs(r[2])/max(abs(init[2]),1.))
   max_water=max(max_water,abs(r[1])/init[1])
  for delta in chunks:
   due=cl.advance(delta)
   for _ in range(due//2):c.step(s,dt,year,5,-3,ocap=1000.);cl.commit(1);evaluate()
   cl=clock.Clock.load(cl.save(),mode,dt);s=c.load_bytes(c.state_bytes(s));saves+=1
  for _ in range(cl.pending()):c.step(s,dt,year,5,-3,ocap=1000.);cl.commit(1);evaluate()
  expected=target*mode//(56*dt)
  for _ in range(expected):c.step(direct,dt,year,5,-3,ocap=1000.)
  exact=all(np.array_equal(s[k],direct[k]) for k in s)
  gate(f'clock_actual_ice_replay_{mode}_{dt}',exact and cl.physical_steps==expected and s['time']==expected*dt and max_energy<=1e-9 and max_water<=1e-10 and np.any(s['max_ice']>0),steps=expected,all_fields_bit_exact=exact,reloads=saves,remaining_numerator=cl.state()['fractional_remainder_numerator'],energy_relative=float(max_energy),water_relative=float(max_water),freeze_mm=float(s['freeze'].sum()),melt_mm=float(s['melt'].sum()),max_ice_mm=float(s['max_ice'].max()))
(P/'phase-tests.json').write_text(json.dumps(dict(candidate_sha256=hashlib.sha256((P/'coupled-ice.py').read_bytes()).hexdigest(),clock_sha256=hashlib.sha256(Path('w141-hydro/clock-contract.py').read_bytes()).hexdigest(),tests=rows,pass_count=sum(x['passed'] for x in rows),fail_count=sum(not x['passed'] for x in rows)),indent=2,allow_nan=False))
print([(x['name'],x['passed']) for x in rows]);assert all(x['passed'] for x in rows)
