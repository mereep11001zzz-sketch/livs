from model import *
from dynamics import simulate
r=[]
for mode in ('truth','corner_fan','edge_fan','coons'):
 for dt in (1,.5):
  x=simulate('reservoir_sill',mode,dt,initial_water=1000000.,n=256 if mode=='truth' else 128,knots=1024);r.append(x)
  print(mode,dt,x['outflow_m3'],flush=True);dump('FINITE-OVERFLOW.json',r)
# Same high initial stock, all boundary closed; no leakage.
r.append(simulate('reservoir_sill','truth',.5,closed=True,initial_water=1000000.,n=256,knots=1024));dump('FINITE-OVERFLOW.json',r)
assert r[0]['outflow_m3']>0 and r[-1]['outflow_m3']==0
