"""Independent pure Python exact integer ledger oracle on seeded dynamic observations."""
import argparse,pathlib,random,math
from verify_carry import Carry,L
from verify_frontier_r24 import jwrite
H=pathlib.Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--lib',type=pathlib.Path,default=H/'liblivs_route_r24.so');p.add_argument('--out',type=pathlib.Path,default=H);o=p.parse_args();a=Carry(o.lib);tests=[];rows=[]
 def ck(n,x):tests.append({'test':n,'pass':bool(x)})
 for seed in range(2400,2416):
  rng=random.Random(seed);s=a.state();assert s.call('bind_clock',0,0)==0 and s.call('configure',0,201,10,140000,100,7,0,0,400,0,10)==0
  for ac,cp in [(1,60000),(2,100000)]:assert s.call('invite',0,201,10,ac,1000+ac,1,cp,1000000)==0
  for ac in (1,2):assert s.call('consent',0,201,10,ac,1000+ac,1,1)==0
  for ac in (1,2):assert s.call('begin',0,201,10,ac,1000+ac,1,100,0,0)==0
  rev=1;obs=0;assert s.call('plan',0,201,10,100,rev,obs,400,0)==0
  total=moving=streak=maxstreak=fresh=0;x=z=0;force=[0,0]
  for t in range(1,201):
   # Explicit new evidence revision; ordinary sample never invents route status.
   if t>1 and rng.random()<.07:
    obs=rng.randrange(3);rev+=1;fresh=streak=0;assert s.call('plan',t-1,201,10,100,rev,obs,400,0)==0
   assert s.call('sync',t)==0
   # Drive + rest; model deliberately includes unqualified measured displacement and unknown.
   nx=x if rng.random()<.6 else max(-50,min(415,x+rng.randrange(-5,31)));nz=z
   if t>170:nx=400;nz=0
   f1=49000 if rng.random()<.9 else rng.randrange(0,70000);f2=91000 if rng.random()<.9 else rng.randrange(0,110000)
   gr=[1 if rng.random()<.93 else rng.randrange(3) for _ in range(2)]
   tr=[1 if rng.random()<.93 else rng.randrange(3) for _ in range(2)]
   c=[1 if rng.random()<.97 else 0 for _ in range(2)]
   bench=0 if rng.random()<.96 else 5;geom=int(rng.random()<.96);stable=int(rng.random()<.97);sweep=1 if rng.random()<.98 else rng.randrange(3);settled=int(t>170)
   assert s.call('sample',t,201,10,100,rev,1,1001,1,2,1002,1,*c,f1,f2,bench,geom,stable,*gr,*tr,sweep,settled,nx,nz)==0
   moved=(x,z)!=(nx,nz);qual=obs==0 and c==[1,1] and 0<f1<=60000 and 0<f2<=100000 and 139900<=f1+f2<=140100 and bench==0 and geom==stable==sweep==1 and gr==tr==[1,1]
   if qual:
    total+=1;moving+=moved;fresh+=moved;force[0]+=f1;force[1]+=f2
   elif moved:fresh=0
   at=(nx-400)**2+nz*nz<=100 and nx*nx+nz*nz>100
   streak=streak+1 if qual and settled and at and fresh else 0;maxstreak=max(maxstreak,streak);x,z=nx,nz
   st=s.get('status',16,201,10);q=s.get('plan_status',5,201,10);po=(L*6)();assert s.call('pose_status',201,10,po)==0
   ck(f'{seed}/{t} exact counters pose and revision',st[8:15]==[rev,obs,total,moving,streak,maxstreak,t] and list(po)==[0,0,x,z,400,0] and q[:2]==[rev,obs])
   ck(f'{seed}/{t} exact actor ledger',all(s.get('actor_status',12,201,10,i+1)[8:10]==[total,force[i]] for i in (0,1)))
   if t%50==0:
    b=s.save();ss=a.state();ck(f'{seed}/{t} exact append-only snapshot',ss.load(b)==0 and ss.save()==b);s=ss
  rows.append({'seed':seed,'revision':rev,'actual_mm':[x,z],'total':total,'moving':moving,'max_settle':maxstreak})
 jwrite(o.out/'CARRY-ORACLE-TESTS.json',{'pass':sum(x['pass'] for x in tests),'fail':sum(not x['pass'] for x in tests),'tests':tests,'sequences':rows});print([x for x in tests if not x['pass']][:10]);return int(any(not x['pass'] for x in tests))
if __name__=='__main__':raise SystemExit(main())
