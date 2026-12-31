"""Matched unforced sea-height perturbation. Mechanical energy diagnostic only.
The ocean candidate is not a full-depth shallow-water solver."""
import numpy as np,json
from coupled import Grid,phase
from transport import Transport,RHO,G,CP
def run(H,dt,hours=24):
 g=Grid(H,H*2,21600);t=Transport(g)
 lat=np.degrees(g.lat)[:,None];lon=np.degrees(g.lon)[None,:]
 # Choose a known ocean cell using same geographic target across grids: max open fraction
 # around 15S, 140W. Width fixed in physical angular coordinates.
 envelope=np.exp(-((lat+15)**2+(lon+140)**2)/(2*9**2))
 eta=.10*envelope*t.wet
 M=g.s*RHO*25+RHO*t.wfrac*eta;S=.035*M;E=CP*10*M
 def diag():
  h=np.divide(M-g.s*RHO*25,RHO*t.wfrac,out=np.zeros_like(M),where=t.wet)
  return float(np.mean(.5*g.s*RHO*G*h*h+.5*M*(t.ou**2+t.ov**2))),float(abs(h).max()),float(np.hypot(t.ou,t.ov).max())
 e0,h0,v0=diag();maxe=e0;maxh=h0;maxv=0;records=[]
 n=int(round(hours*3600/dt));s0=S.sum();m0=M.sum()
 for i in range(n):
  E,M,S=t.ocean_step(E,M,S,dt,phase)
  e,h,v=diag();maxe=max(maxe,e);maxh=max(maxh,h);maxv=max(maxv,v)
  if i%max(1,int(3600/dt))==0 or i==n-1:records.append([i*dt/3600,e/e0,h,v])
 return {'H':H,'dt':dt,'hours':hours,'initial_height_m':h0,'max_height_m':maxh,'max_current_mps':maxv,'max_mechanical_energy_ratio':maxe/e0,'final_mechanical_energy_ratio':diag()[0]/e0,'mass_residual_kg_m2':abs(M.sum()-m0)/M.size,'salt_residual_kg_m2':abs(S.sum()-s0)/S.size,'hourly_sample':records}
if __name__=='__main__':
 r=[run(15,60),run(30,25),run(30,12.5)]
 result={'cases':r,'expected':'unforced damped closed ocean should not gain mechanical energy; numerical tolerance to be demonstrated, not calibrated','qualified':False}
 print(json.dumps({k:v for k,v in result.items() if k!='cases'}));print(json.dumps([{k:v for k,v in x.items() if k!='hourly_sample'} for x in r],indent=2));open('ocean-wave-fixture.json','w').write(json.dumps(result,indent=2)+'\n')
