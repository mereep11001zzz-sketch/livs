"""Independent trajectory and local bounded ray/sweep candidate check (not global route)."""
import argparse,pathlib,json,math
import numpy as np
from audit_exclusive import pp,dist,visible,fixture
from geometry_observation import transform_body,transform_door,box_contact
from verify_frontier_r20 import jwrite,sha
def side_clear(row,fix,side,fixed=False):
 a,b=pp(row,1),pp(row,2);room,parts=fix;horizon=800 if fixed else max(50,min(800,750-abs(b[2]-a[2])))
 target=[b[0],b[1],b[2]+horizon*side]
 if target[2]-150< -2000 or target[2]+150>2500 or not visible(row,fix,b,target,None,False,2,1.):return False,'ray_or_boundary'
 points=[]
 for j in range(math.ceil(horizon/50)+1):
  z=b[2]+min(horizon,50*j)*side
  if math.hypot(b[0]-a[0],z-a[2])<450:return False,'peer'
  points.extend([[b[0],b[1]+dy,z] for dy in [-550,0,550]])
 p=np.array(points);rad=175.1
 if np.any((p[:,0]-rad< -1500)|(p[:,0]+rad>5000+room[2])|((p[:,0]-rad<5000)&((p[:,2]-rad< -2000)|(p[:,2]+rad>2500)))|((p[:,0]+rad>5000)&((p[:,2]-rad<room[1])|(p[:,2]+rad>room[3])))):return False,'sweep_boundary'
 for j,key in enumerate(('A','B')):
  if np.any(box_contact(transform_door(p,j,row[key]['angle']),np.array([0,0,-20]),np.array([950,2050,20]))):return False,'door'
 for lo,hi in parts:
  if np.any(box_contact(p,lo,hi)):return False,'fixture'
 for j in [0,1,3,4]:
  size=np.array([250,400,250]);loc=transform_body(p,row['bodies'][j]['pose'])
  if np.any(box_contact(loc,-size,size)):return False,'box'
 return True,'clear'
def predicted(a,b,v):
 x,z=a[0]-b[0],a[2]-b[2];dx,dz=(v[0]-v[2])*.15,(v[1]-v[3])*.15
 f=max(0,min(1,-(x*dx+z*dz)/max(1e-12,dx*dx+dz*dz)))
 return math.hypot(x+f*dx,z+f*dz)
def main():
 p=argparse.ArgumentParser();p.add_argument('--directory',type=pathlib.Path,required=True);p.add_argument('--manifest',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);p.add_argument('--fixed-horizon',action='store_true');o=p.parse_args();rows=[json.loads(x) for x in (o.directory/'trace.jsonl').read_text().splitlines()];f=fixture(o.manifest);phase=0;side=0;checks=0;fail=[];events=[];prev=None;sweeps=0;gaps=[]
 def ck(x,k,t,details=None):
  nonlocal checks
  checks+=1
  if not x:fail.append({'tick':t,'test':k,'details':details})
 for r in rows:
  gaps.append(r['actual_gap_mm'])
  if r['action']=='J' and prev is not None:
   t=r['tick'];a,b=pp(prev,1),pp(prev,2);v=[1200 if a[0]<950 else 0,0,-1200 if b[0]>-950 else 0,0];pred=predicted(a,b,v);cmd=v[:]
   if phase==0 and pred<450 and dist(a,b)<=1200:
    phase=1;pos,reason=side_clear(prev,f,1,o.fixed_horizon);neg,nreason=side_clear(prev,f,-1,o.fixed_horizon);sweeps+=2;side=1 if pos else -1 if neg else 0;events.append({'tick':t,'side':side,'positive':reason,'negative':nreason})
   if phase==1:
    if abs(b[2]-a[2])>=650:phase=2
    else:
     cmd=[0]*4
     if side:
      good,reason=side_clear(prev,f,side,o.fixed_horizon);sweeps+=1
      if good:cmd[3]=side*1200
     else:
      pos,reason=side_clear(prev,f,1,o.fixed_horizon);neg,nreason=side_clear(prev,f,-1,o.fixed_horizon);sweeps+=2;side=1 if pos else -1 if neg else 0
   if phase==2:
    cmd=v[:]
    if pred<450:cmd=[0]*4
   ck(abs(pred-r['predicted_gap_mm'])<1e-6,'independent swept peer gap',t)
   ck(v==r['requested'],'local goal-only desired direction',t)
   ck(cmd==r['cmd'] and phase==r['autonomous_mode'] and side==r['sidestep_side'],'independent local bounded ray/sweep and phase',t,{'cmd':cmd,'phase':phase,'side':side,'native':r['cmd']})
  prev=r
 out={'checks':checks,'failures':fail,'sweep_queries':sweeps,'switch_events':events,'min_actual_gap_mm':min(gaps),'final_poses':[pp(rows[-1],j)[:3] for j in [1,2]],'trace_sha256':sha((o.directory/'trace.jsonl').read_bytes())};jwrite(o.out,out);print(out);return bool(fail)
if __name__=='__main__':raise SystemExit(main())
