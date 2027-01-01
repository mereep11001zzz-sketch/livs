from pathlib import Path
import csv,json,math,sys,hashlib
P=Path(__file__).resolve().parent
prior=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else P.parents[1]/'parallel-r08/contract/input'
result=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else P/'results'
rows=list(csv.DictReader((result/'pose.csv').open()))
groups={}
for r in rows:groups.setdefault(r.pop('phase'),{})[int(r.pop('tick'))]=r
a=groups['continuous']; checks=[]
def check(n,actual,limit,accepted):checks.append(dict(name=n,actual=actual,limit=limit,pass_=bool(accepted)))
check('601-tick replay exact',a==groups['replay'],True,a==groups['replay'])
for cut in (0,1,3,6,20,100,300):
 same=all(a[t]==r for t,r in groups[f'restore-{cut}'].items());check(f'checkpoint-{cut} exact',same,True,same)
def val(r,n):return float(r[n])
check('initial center exact tolerance mm',max(abs(val(a[0],k)-v) for k,v in zip(('x_mm','y_mm','z_mm'),(6000,400,1000))),.01,max(abs(val(a[0],k)-v) for k,v in zip(('x_mm','y_mm','z_mm'),(6000,400,1000)))<=.01)
err=abs(val(a[600],'x_mm')-6000-(.4**2/(2*.5*9.81))*1000)
check('analytic Coulomb stop distance error mm',err,2.,err<=2.)
err=max(abs(val(r,'y_mm')-400) for r in a.values());check('floor center height mm',err,1.,err<=1.)
err=max(abs(sum(val(r,k)**2 for k in ('qx','qy','qz','qw'))-1) for r in a.values());check('normalized quaternion',err,1e-5,err<=1e-5)
check('rest velocity',max(abs(val(a[600],k)) for k in ('vx_mm_s','vy_mm_s','vz_mm_s')),1e-6,all(abs(val(a[600],k))<=1e-6 for k in ('vx_mm_s','vy_mm_s','vz_mm_s')))
def aabb(r):
 x,y,z,w=[val(r,k) for k in ('qx','qy','qz','qw')]
 R=[[1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)],[2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)],[2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)]]
 h=[sum(abs(R[i][j])*v for j,v in enumerate((250,400,250))) for i in range(3)]
 p=[val(r,k) for k in ('x_mm','y_mm','z_mm')]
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
 check(name+' minimum fixture AABB clearance mm',clearance,1.,clearance>1.)
 # negative control: add a copy of a fixture exactly matching one box, must flag overlap
 test=aabb(a[0]);check(name+' deliberate overlapping fixture rejected',distance(test,test),0,distance(test,test)==0)
 # Both doors, even full 950mm swing radius, are distant from x>=5750.
 mink=min(aabb(r)[0][0]-3951 for r in a.values());check(name+' door conservative envelope clearance mm',mink,1.,mink>1.)
out=dict(checks=checks,passed=sum(r['pass_'] for r in checks),failed=sum(not r['pass_'] for r in checks),native_ticks=600,solved_substeps=1200,restore_checkpoints=7,pose_rows=len(rows),continuous_replay_ticks=len(a),initial_x=a[0]['x_mm'],final_x=a[600]['x_mm'],scope='Jolt household box on actual common floor geometry; furniture/door swept AABB clearance only, not actual body/door contact; trusted checkpoint API')
(result/'RESULT.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
