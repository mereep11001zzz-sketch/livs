"""Actual minimal coupled step exercised under rational scheduler; not production server."""
import importlib.util,sys,json,random,numpy as np,hashlib
from pathlib import Path
P=Path('w141-hydro')
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
clock=load('clock141',P/'clock-contract.py');c=load('coupled141',P/'coupled.py')
rows=[]
for mode in [56,365]:
 for dt in [3600,1800]:
  cl=clock.Clock(0,0,mode,dt);direct=c.initialise();s=c.initialise();year=mode*c.DAY
  target=86400+123;chunks=[15001,30217,10000,target-55218]
  executed=0;saves=0
  for delta in chunks:
   due=cl.advance(delta);n=due//2
   for _ in range(n):c.step(s,dt,year,5,-3);cl.commit(1);executed+=1
   # nonzero step backlog may survive both scheduler and solver checkpoint
   q=cl.save();b=c.state_bytes(s);cl=clock.Clock.load(q,mode,dt);s=c.load_bytes(b);saves+=1
  due=cl.pending()
  for _ in range(due):c.step(s,dt,year,5,-3);cl.commit(1);executed+=1
  expected=target*mode//(56*dt)
  for _ in range(expected):c.step(direct,dt,year,5,-3)
  assert executed==expected and s['time']==expected*dt and cl.physical_steps==expected
  assert all(np.array_equal(s[k],direct[k]) for k in s)
  rows.append(dict(mode=mode,dt_s=dt,calendar_seconds=target,steps=executed,reloads=saves,pending_fraction_numerator=cl.state()['fractional_remainder_numerator'],all_solver_state_fields_bit_exact=True,solver_checkpoint_sha256=hashlib.sha256(c.state_bytes(s)).hexdigest(),scope='scheduler calls actual W141 synthetic solver; not server atomic integration'))
(P/'clock-coupled-entry-test.json').write_text(json.dumps(rows,indent=2));print(rows)
