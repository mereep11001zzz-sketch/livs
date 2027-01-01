from pathlib import Path
import csv,json,math,sys
P=Path(__file__).resolve().parent
prior=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else P.parents[1]/'parallel-r09/contract/input'
result=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else P/'results'
reference=Path(sys.argv[3]).resolve() if len(sys.argv)>3 else P/'reference/results'
def read(path):
 g={}
 for row in csv.DictReader((path/'pose.csv').open()):
  mode=int(row.pop('mode'));phase=row.pop('phase');tick=int(row.pop('tick'));body=int(row.pop('body'))
  g.setdefault(mode,{}).setdefault(phase,{})[(tick,body)]=row
 return g
base=read(result);ref=read(reference)
checks=[]
def check(n,actual,limit,accepted):
 checks.append(dict(name=n,actual=actual,limit=limit,status='PASS' if accepted else 'FAIL'))
def numerical(r):return {k:v for k,v in r.items() if k not in ('added','persisted')}
for family,group in [('native',base),('ref',ref)]:
 for mode,g in group.items():
  check(f'{family} mode{mode} sequential replay exact',g['continuous']==g['replay'],True,g['continuous']==g['replay'])
  for phase,rows in g.items():
   if not phase.startswith('restore-'):continue
   same=all(numerical(g['continuous'][k])==numerical(v) for k,v in rows.items())
   check(f'{family} {phase} poses/velocity exact',same,True,same)
def value(g,t,b,key):return float(g[(t,b)][key])
a=base[0]['continuous'];negative=base[1]['continuous']
contact_ticks=sorted(set(t for (t,b),r in a.items() if int(r['added'])>0))
check('real dynamic-pair contact callback',contact_ticks[0] if contact_ticks else None,'exists',bool(contact_ticks))
max2=max(value(a,t,1,'vx_mm_s') for t in range(601))
check('second body receives positive velocity on contact mm/s',max2,10,max2>10)
check('first loses velocity beyond no-contact matched control at impact',value(negative,6,0,'vx_mm_s')-value(a,6,0,'vx_mm_s'),50,value(negative,6,0,'vx_mm_s')-value(a,6,0,'vx_mm_s')>50)
check('separated negative no contact',max(int(r['added']) for r in negative.values()),0,all(int(r['added'])==0 for r in negative.values()))
check('separated second stays within 0.01 mm',abs(value(negative,60,1,'x_mm')-6800),.01,abs(value(negative,60,1,'x_mm')-6800)<.01)
check('actual two bodies at rest',max(abs(value(a,600,b,k)) for b in (0,1) for k in ('vx_mm_s','vy_mm_s','vz_mm_s')),1e-6,all(abs(value(a,600,b,k))<1e-6 for b in (0,1) for k in ('vx_mm_s','vy_mm_s','vz_mm_s')))
# Independent equal-mass, frictionless 1D exchange benchmark; default restitution speed cutoff retained.
for label,g,expected in [('default e1 cutoff',base[2]['continuous'],(0.,800.)),('inelastic e0',base[3]['continuous'],(400.,400.)),('explicit e1 low cutoff reference',ref[2]['continuous'],(0.,800.))]:
 v=[value(g,60,b,'vx_mm_s') for b in (0,1)]
 error=max(abs(v[i]-expected[i]) for i in (0,1))
 check(label+' expected equal-mass velocity error mm/s',error,1.,error<=1.)
 rel=abs(sum(v)-800)/800;check(label+' momentum relative error',rel,1e-5,rel<=1e-5)
 ratio=sum(x*x for x in v)/800**2;expect=.5 if label=='inelastic e0' else 1.
 check(label+' x kinetic energy ratio',ratio,expect,abs(ratio-expect)<=.005)
check('ref case change does not alter real scene',base[0]==ref[0],True,base[0]==ref[0])
def aabb(r):
 x,y,z,w=[float(r[k]) for k in ('qx','qy','qz','qw')]
 R=[[1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)],[2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)],[2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)]]
 h=[sum(abs(R[i][j])*v for j,v in enumerate((250,400,250))) for i in range(3)]
 p=[float(r[k]) for k in ('x_mm','y_mm','z_mm')]
 return [p[i]-h[i] for i in range(3)],[p[i]+h[i] for i in range(3)]
def distance(box,fixture):
 l,h=box;fl,fh=fixture
 return math.sqrt(sum(max(0.,fl[i]-h[i],l[i]-fh[i])**2 for i in range(3)))
for name in ['A-alt78','B-full-test-room']:
 parts=[]
 for line in (prior/(name+'-fixture.tsv')).read_text().splitlines():
  t=line.split()
  if t[0]=='PART' and t[-1]=='SOLID':
   lo=list(map(int,t[2:5]));hi=list(map(int,t[5:8]));lo[0]+=5000;hi[0]+=5000;parts.append((lo,hi))
 clearance=min(distance(aabb(r),p) for r in a.values() for p in parts)
 check(name+' both OBB envelopes fixture clearance mm',clearance,1.,clearance>1.)
check('floor envelope min mm',min(aabb(r)[0][1] for r in a.values()),-1.,min(aabb(r)[0][1] for r in a.values())>=-1.)
qerror=max(abs(sum(float(r[k])**2 for k in ('qx','qy','qz','qw'))-1) for r in a.values());check('quaternion norms',qerror,1e-5,qerror<=1e-5)
out=dict(checks=checks,passed=sum(r['status']=='PASS' for r in checks),failed=sum(r['status']=='FAIL' for r in checks),native_ticks=600,substeps=1200,checkpoint_cuts=9,actual_pair_contact_first_tick=contact_ticks[0] if contact_ticks else None,actual_body1_peak_velocity_mm_s=max2,final_x_mm=[value(a,600,b,'x_mm') for b in (0,1)],scope='two dynamic household objects; direct Jolt impulse coupling, fixture clearance based on envelopes; no person/object reciprocal force or complete product')
(result/'RESULT.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:v for k,v in out.items() if k!='checks'},indent=2));print('Failed:',[r for r in checks if r['status']=='FAIL'])
