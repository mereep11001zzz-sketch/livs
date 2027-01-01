from pathlib import Path
from collections import defaultdict
import csv,json,math,sys
P=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent/'results'
groups=defaultdict(dict)
for r in csv.DictReader((P/'pose.csv').open()):
 k=int(r.pop('mode')),int(r.pop('profile')),r.pop('phase')
 groups[k][int(r.pop('tick')),int(r.pop('body'))]=r
checks=[]
def check(n,x,limit,ok):
 checks.append(dict(name=n,actual=x,limit=limit,status='PASS' if ok else 'FAIL'))
def v(g,t,b,k):return float(g[t,b][k])
def ph(m,p):return groups[m,p,'continuous']
for m in range(3):
 for p in range(3):
  a=ph(m,p)
  check(f'case {m}/{p} full replay exact',a==groups[m,p,'replay'],True,a==groups[m,p,'replay'])
  for (mode,pr,phase),b in groups.items():
   if (mode,pr)!=(m,p) or not phase.startswith('restore-'):continue
   exact=all(a[k]==x for k,x in b.items())
   check(f'case {m}/{p} {phase} exact post-restore body+contact',exact,True,exact)
  check(f'case {m}/{p} all finite',all(math.isfinite(float(x)) for r in a.values() for x in r.values()),True,all(math.isfinite(float(x)) for r in a.values() for x in r.values()))
  pstate=[r for (t,b),r in a.items() if b==0]
  upright=max(abs(float(r[k])) for r in pstate for k in ('qx','qy','qz'))
  check(f'case {m}/{p} explicit rotational constraint',upright,1e-8,upright<=1e-8)
  end=max(abs(v(a,500,b,k)) for b in range(2) for k in ('vx_mm_s','vy_mm_s','vz_mm_s'))
  check(f'case {m}/{p} release settles mm/s',end,.01,end<=.01)
  if p==1:
   d=max(abs(v(a,t,b,'x_mm')-v(a,0,b,'x_mm')) for t in range(501) for b in range(2))
   check(f'case {m} no-input control stays within numeric tolerance mm',d,.01,d<.01)
a=ph(0,2);free=ph(1,2);block=ph(2,2);rev=ph(0,0)
first=next(t for t in range(501) if int(a[t,0]['added']))
check('actual pair contact from commanded motion',first,'>0 <=120',0<first<=120)
box=v(a,500,1,'x_mm')-v(a,0,1,'x_mm')
check('dynamic furniture moves mm',box,100,box>100)
slower=v(free,120,0,'x_mm')-v(a,120,0,'x_mm')
check('contact reduces proxy movement vs far control mm',slower,100,slower>100)
delta=v(block,500,1,'x_mm')-v(block,0,1,'x_mm')
check('static furniture does not move mm',delta,0,delta==0)
maxx=max(v(block,t,0,'x_mm') for t in range(501))
check('static front surface minus proxy radius stop mm',maxx,850.1,maxx<=850.1)
check('far control no pair contact',max(int(r['added']) for r in free.values()),0,all(int(r['added'])==0 for r in free.values()))
# Independent steady-state force balance, Coulomb kinetic friction against floor. Values not target speed.
for g,mass,name in ((free,60,'isolated'),(a,72,'pushing')):
 expected=1000*(1-.5*mass*9.81/500)
 actual=v(g,120,0,'vx_mm_s')
 check(name+' force balance steady velocity mm/s',actual,expected,abs(actual-expected)<.1)
expected=1000*(-.8+.5*60*9.81/500)
actual=v(rev,210,0,'vx_mm_s')
check('reverse force balance velocity mm/s',actual,expected,abs(actual-expected)<.5)
check('reverse separates after contact',v(rev,500,1,'x_mm')-v(rev,500,0,'x_mm'),400,v(rev,500,1,'x_mm')-v(rev,500,0,'x_mm')>400)
out=dict(checks=checks,passed=sum(x['status']=='PASS' for x in checks),failed=sum(x['status']=='FAIL' for x in checks),cases=9,ticks=500,checkpoint_cuts=90,first_contact_tick=first,dynamic_box_displacement_mm=box,contact_reduced_proxy_travel_mm=slower,blocked_proxy_x_mm=maxx,free_steady_velocity_mm_s=v(free,120,0,'vx_mm_s'),push_steady_velocity_mm_s=v(a,120,0,'vx_mm_s'),production_authorization=False,scope='60kg translational capsule proxy, actual Jolt floor/box contacts, bounded force drive; not character anatomy or actual player body')
(P/'RESULT.json').write_text(json.dumps(out,indent=2)+'\n')
print({k:v for k,v in out.items() if k!='checks'})
print([x for x in checks if x['status']=='FAIL'])
