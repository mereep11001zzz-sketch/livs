"""Same geography, uniform wind 10m/s, no radiative/freshwater/phase forcing; 1-day response."""
import numpy as np,json
from coupled import Grid,phase
from transport import Transport,RHO,CP
out=[]
for H,dt in [(15,60),(30,25),(30,12.5)]:
 g=Grid(H,H*2,21600);t=Transport(g);t.u[:]=10
 M=g.s*RHO*25;S=.035*M;E=CP*10*M;n=round(86400/dt)
 for _ in range(n):E,M,S=t.ocean_step(E,M,S,dt,phase)
 h=np.divide(M-g.s*RHO*25,RHO*t.wfrac,out=np.zeros_like(M),where=t.wet)
 rho=np.hypot(t.ou,t.ov);im=np.unravel_index(np.argmax(rho),rho.shape);ih=np.unravel_index(np.argmax(abs(h)),h.shape)
 out.append({'H':H,'dt':dt,**t.metrics(),'end_velocity_max_mps':float(rho[im]),'end_velocity_max_wet_fraction':float(g.s[im]),'end_height_at_max_abs_m':float(h[ih]),'end_height_max_wet_fraction':float(g.s[ih]),'end_height_location_lat_lon':[float(np.degrees(g.lat[ih[0]])),float(np.degrees(g.lon[ih[1]]))]})
print(json.dumps(out,indent=2));open('ocean-wind-fixture.json','w').write(json.dumps(out,indent=2)+'\n')
