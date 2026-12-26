import sys,os,json,time
from pathlib import Path
import exoplasim as exo
import numpy as np
root=Path('/workspace/scratch/b46886e90ef6/w117-model-deps');p=Path(__file__).parent
case=sys.argv[1];mode=sys.argv[2] if len(sys.argv)>2 else 'smoke'
params={'radius':1.0,'year':365.25} if case=='earth' else {'radius':1250/6371,'year':56.0}
# matched synthetic all-ocean conditions. No LIVS land mask/terrain, no equilibrium claim.
common=dict(rotationperiod=1.,gravity=9.80665,obliquity=23.4,eccentricity=0.,fixedorbit=True,keplerian=True,meananomaly0=0.,aquaplanet=True,timestep=10.,writefrequency=4,snapshots=144,otherargs={"NSTPW@plasim_namelist":"144","NDIAG@plasim_namelist":"144"},seaice=True)
if mode=='smoke':common['runsteps']=576 # 4 Earth-day equivalent, distinct orbital years
elif mode=='matched56':common['runsteps']=8064 # 56 days
else:raise ValueError(mode)
name=f'{case}-{mode}-v3'
work=root/name;work.mkdir(exist_ok=True)
print('CONFIG',name,params,common,flush=True)
model=exo.Model(resolution='T21',layers=10,ncpus=1,precision=8,workdir=str(work),modelname=name,outputtype='.npz')
model.configure(**common,**params)
model.exportcfg(str(p/f'{name}.cfg'))
t=time.monotonic()
model.run(years=1)
print('RUN_DONE',name,time.monotonic()-t,flush=True)
print('OUTPUT_FILES',[str(f) for f in work.glob('*')],flush=True)
(p/f'{name}-runtime.json').write_text(json.dumps({'case':name,'params':params,'common':common,'seconds':time.monotonic()-t,'workdir':str(work),'source_version':'3.4.2'},indent=2))
