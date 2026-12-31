"""Small independent matched fixtures for shared face transport; no product acceptance."""
import json, numpy as np
from coupled import Grid,phase
from transport import Transport,CP,CI,LF,M0,C0,RHO
g=Grid(15,30,21600); shape=(g.H,g.W)
m=g.s*RHO*25; salt=m*.035
q=np.full(shape,10.); A=np.full(shape,C0*10.); E=CP*m*10.
tests={}
def record(k,passed,**e): tests[k]={'pass':bool(passed),**e}
t=Transport(g);a,qq,e,mm,ss=t.step(A.copy(),q.copy(),E.copy(),m.copy(),salt.copy(),3600,phase,60)
d=max(float(np.max(abs(x-y))) for x,y in ((a,A),(qq,q),(e,E),(mm,m),(ss,salt)))
record('uniform_rest',d<1e-7 and t.max_air_speed<1e-9 and t.max_current<1e-9,max_state_difference=d,air_speed=t.max_air_speed,current=t.max_current)
# Pressure response; independent analytical initial impulse in a known west-east thermal slope.
t=Transport(g);aa=A.copy();aa[:,5]+=C0*2
gx,gy=t.gradient(287*(M0+q)*(aa/C0+273.15))
t.air_step(aa,q,1.)
u_expected=-gx/M0
mask=np.abs(u_expected)>1e-9;ratio=float(np.mean(t.u[mask]/u_expected[mask]))
record('pressure_gradient_response',.95<ratio<1.05,mean_ratio=ratio,positive_response=float(t.max_air_speed))
# Donor mass/tracer conservation in externally imposed uniform wind and passive thermal field.
t=Transport(g);t.u[:]=2;vapor=q.copy();vapor[7,8]=20.
a,qq=t.air_step(A.copy(),vapor,30)
err=abs(float(qq.sum()-vapor.sum()))
record('moisture_flux',err<1e-8 and qq[7,9]>q[7,9] and qq[7,8]<20,water_error=err,neighbor_gain=float(qq[7,9]-q[7,9]))
# Sea ice transport under imposed wind with no forced thermal correction.
t=Transport(g);t.u[:]=8;ii=np.where(g.s>.05,.03*m,0);li=m-ii
T=np.where(g.s>0,-54*salt/np.maximum(li,1e-30),0)
iceE=(CP*li+CI*ii)*T-LF*ii
e,mm,ss=t.ocean_step(iceE,m.copy(),salt.copy(),60,phase)
iceflux=t.max_ice_mass_flux
err=[abs(float((x-y).mean())) for x,y in ((e,iceE),(mm,m),(ss,salt))]
leak=max(float(np.max(abs(x[~t.wet]-y[~t.wet]))) for x,y in ((e,iceE),(mm,m),(ss,salt)))
record('wet_face_ice_transport',iceflux>0 and max(err)<1e-7 and leak==0,ice_flux=iceflux,mean_heat_water_salt_errors=err,dry_face_change=leak)
# Sensitivity to a zero wind control, and invalid CFL deliberately refused.
t0=Transport(g);e0,m0,s0=t0.ocean_step(iceE,m.copy(),salt.copy(),60,phase)
record('wind_off_control',t0.max_ice_mass_flux==0 and t0.max_ocean_mass_flux==0,ice_flux=t0.max_ice_mass_flux,liquid_flux=t0.max_ocean_mass_flux)
try:
 Transport(g).air_step(A,q,3600);reject=False
except FloatingPointError:reject=True
record('invalid_cfl_rejected',reject)
print(json.dumps(tests,indent=2));open('fixture-results.json','w').write(json.dumps(tests,indent=2)+'\n')
assert all(x['pass'] for x in tests.values()),tests
