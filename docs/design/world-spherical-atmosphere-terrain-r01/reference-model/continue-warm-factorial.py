import sys,os,json,time,hashlib
from pathlib import Path
import exoplasim as exo
import numpy as np
P=Path(__file__).parent
base=Path('/workspace/scratch/b46886e90ef6/w117-model-deps/py/exoplasim')
# All cases new start; same synthetic latitude-dependent warm SST. 14 months same, no seasonal fitting.
# Atmosphere initial q remains model-native zero; warm ocean puts flux into air dynamically.
nodes,w=np.polynomial.legendre.leggauss(32);lat=np.degrees(np.arcsin(nodes[::-1]))
sst=(276+24*np.cos(np.radians(lat))**2)[:,None]*np.ones((1,64))
source=P/'N032_surf_0169.sra'
case=sys.argv[1];days=42
params={'EE':(1.,365.25),'LE':(1250000/6371220,365.25),'EL':(1.,56.),'LL':(1250000/6371220,56.)}
r,y=params[case]
target=P/f'{case}-cont42d'; name=f'{case}-cont42d'
restart=P/f'{case}-14d'/'MOST_REST.00000'; assert restart.is_file()
common=dict(rotationperiod=1.,gravity=9.80665,obliquity=23.4,eccentricity=0.,fixedorbit=True,keplerian=True,meananomaly0=0.,aquaplanet=True,timestep=10.,writefrequency=1,snapshots=144,otherargs={"NSTPW@plasim_namelist":"144","NDIAG@plasim_namelist":"144","TGR@plasim_namelist":"288.0"},seaice=True,runsteps=days*144,resources=[str(source)],restartfile=str(restart))
assert source.is_file()
var=['lat','lon','lev','levp','time','ta','ua','va','hus','ps','tas','ts','pr','evap','prw','wap','lsm','sic','zdec','nu','lambda','rdist','zg','prl','prc','hfls','hfss','tso','rsut','rlut']
# postprocessor requires codes/keys supported; coordinates automatically included.
v=[x for x in var if x not in ('lat','lon','lev','levp','time')]
print('CONFIG',case,r,y,common,flush=True)
model=exo.Model(resolution='T21',layers=10,ncpus=1,precision=8,workdir=str(target),modelname=name,outputtype='.npz')
model.configure(radius=r,year=y,**common)
model.cfgpostprocessor(ftype='regular',variables=v,times=None,timeaverage=False)
model.cfgpostprocessor(ftype='snapshot',variables=v,times=None,timeaverage=False)
model.exportcfg(str(P/f'{name}.cfg'))
assert (target/source.name).read_bytes()==source.read_bytes()
assert (target/"plasim_restart").read_bytes()==restart.read_bytes()
t=time.monotonic();model.run(years=1,clean=False)
print('RUN_DONE',case,days,time.monotonic()-t,flush=True)
(P/f'{name}-runtime.json').write_text(json.dumps({'case':case,'physical_days_additional':days,'physical_days_total_target':14+days,'restart_sha256':hashlib.sha256(restart.read_bytes()).hexdigest(),'radius_Earth':r,'year_days':y,'common':common,'seconds':time.monotonic()-t,'workdir':str(target),'sst_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'source_version':'3.4.2'},indent=2))
