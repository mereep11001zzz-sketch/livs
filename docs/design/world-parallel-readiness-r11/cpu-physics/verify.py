from pathlib import Path
import csv,json,math,sys
P=Path(__file__).resolve().parent
prior=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else P.parents[1]/'parallel-r10/contract/input'
result=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else P/'results'
groups={}
for row in csv.DictReader((result/'pose.csv').open()):
 mode=int(row.pop('mode'));phase=row.pop('phase');tick=int(row.pop('tick'));body=int(row.pop('body'));groups.setdefault(mode,{}).setdefault(phase,{})[(tick,body)]=row
checks=[]
def check(n,actual,limit,ok):checks.append(dict(name=n,actual=actual,limit=limit,status='PASS' if ok else 'FAIL'))
def numerical(r):return {k:v for k,v in r.items() if k not in ('added','persisted')}
for mode,g in groups.items():
 same=g['continuous']==g['replay'];check(f'mode {mode} replay all body state exact',same,True,same)
 for phase,r in g.items():
  if phase.startswith('restore-'):
   same=all(numerical(g['continuous'][k])==numerical(v) for k,v in r.items());check(phase+' exact pose and velocity',same,True,same)
def value(g,t,b,k):return float(g[(t,b)][k])
a=groups[0]['continuous'];neg=groups[1]['continuous']
ct=sorted(set(t for (t,b),r in a.items() if int(r['added'])>0))
check('proxy-box physical pair callback',ct[0] if ct else None,'exists',bool(ct))
peak=max(value(a,t,1,'vx_mm_s') for t in range(601));check('box receives positive velocity mm/s',peak,50.,peak>50.)
loss=value(neg,3,0,'vx_mm_s')-value(a,3,0,'vx_mm_s');check('proxy slows beyond separated control during impact mm/s',loss,20.,loss>20.)
check('separated negative pair callback',max(int(r['added']) for r in neg.values()),0,all(int(r['added'])==0 for r in neg.values()))
err=abs(value(neg,60,1,'x_mm')-1600);check('separated box no movement mm',err,.01,err<.01)
err=abs(value(neg,60,0,'x_mm')-800-1000*1.2**2/(2*.5*9.81));check('separated Coulomb analytic stop error mm',err,6.,err<=6.)
rest=max(abs(value(a,600,b,k)) for b in (0,1) for k in ('vx_mm_s','vy_mm_s','vz_mm_s'));check('actual both rest',rest,1e-6,rest<=1e-6)
for mode in (2,3):
 g=groups[mode]['continuous'];v=[value(g,60,i,'vx_mm_s')/1000 for i in (0,1)];p=60*v[0]+12*v[1];e=.5*60*v[0]**2+.5*12*v[1]**2
 err=max(abs(x-1) for x in v);check(f'mode {mode} ideal inelastic common speed error m/s',err,.001,err<=.001)
 err=abs(p-72)/72;check(f'mode {mode} momentum relative error',err,1e-5,err<=1e-5)
 ratio=e/(.5*60*1.2**2);check(f'mode {mode} analytic translational kinetic ratio',ratio,60/72,abs(ratio-60/72)<=.001)
def box_aabb(r):
 x,y,z,w=[float(r[k]) for k in ('qx','qy','qz','qw')]
 R=[[1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)],[2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)],[2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)]]
 h=[sum(abs(R[i][j])*v for j,v in enumerate((250,400,250))) for i in range(3)]
 p=[float(r[k]) for k in ('x_mm','y_mm','z_mm')]
 return [p[i]-h[i] for i in range(3)],[p[i]+h[i] for i in range(3)]
def bounds(r,b):
 if b==1:return box_aabb(r)
 p=[float(r[k]) for k in ('x_mm','y_mm','z_mm')];h=[150,700,150]
 return [p[i]-h[i] for i in range(3)],[p[i]+h[i] for i in range(3)]
def distance(x,y):
 l,h=x;fl,fh=y;return math.sqrt(sum(max(0.,fl[i]-h[i],l[i]-fh[i])**2 for i in range(3)))
for name in ['A-alt78','B-full-test-room']:
 parts=[]
 for line in (prior/(name+'-fixture.tsv')).read_text().splitlines():
  t=line.split()
  if t[0]=='PART' and t[-1]=='SOLID':
   lo=list(map(int,t[2:5]));hi=list(map(int,t[5:8]));lo[0]+=5000;hi[0]+=5000;parts.append((lo,hi))
 clearance=min(distance(bounds(r,b),p) for (t,b),r in a.items() for p in parts)
 check(name+' both physical proxies fixture envelope clearance mm',clearance,1.,clearance>1.)
# Door swept maximum conservative 951mm +/- in z; test full clearance at both doors (z < -951).
clearance=min(-951-bounds(r,b)[1][2] for (t,b),r in a.items());check('doors conservative envelope clearance mm',clearance,1.,clearance>1.)
# floor y0 within -1 mm rigid proxy tolerance, distinct from C body 1 micrometre qualification
bottom=min(bounds(r,b)[0][1] for (t,b),r in a.items());check('floor envelope penetration mm',bottom,-1.,bottom>=-1.)
qe=max(abs(sum(float(r[k])**2 for k in ('qx','qy','qz','qw'))-1) for r in a.values());check('quaternion norm',qe,1e-5,qe<=1e-5)
upright=max(abs(float(r[k])) for (t,b),r in a.items() if b==0 for k in ('qx','qy','qz'));check('explicit rotational constraint',upright,1e-8,upright<1e-8)
out=dict(checks=checks,passed=sum(r['status']=='PASS' for r in checks),failed=sum(r['status']=='FAIL' for r in checks),native_ticks=600,substeps=1200,checkpoint_cuts=11,actual_pair_contact_first_tick=ct[0] if ct else None,box_peak_velocity_mm_s=peak,proxy_extra_deceleration_mm_s=loss,final_x_mm=[value(a,600,b,'x_mm') for b in (0,1)],scope='actual dynamic upright translational capsule proxy vs dynamic box; not anatomical or player force model; separate floor arena')
(result/'RESULT.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:v for k,v in out.items() if k!='checks'},indent=2));print('Failed:',[r for r in checks if r['status']=='FAIL'])
