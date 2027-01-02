"""Independent native CPU sync/physics ledger audit. No native support library calls.
Reference integrator recomputes the documented reduced 32-substep force law
solely from actual commanded caps/positions and initial state; not external validation.
"""
import pathlib,json,math,argparse,struct
from verify_sync import Sync
from verify_frontier_r21 import sha,jwrite
H=pathlib.Path(__file__).resolve().parent;ORIGIN=5832819600
def expand(path):
 out=[]
 for line in path.read_text().splitlines():
  t=line.split()
  if not t or t[0][0]=='#':continue
  if t[0] in ('S','auth'):out.append(t)
  elif t[0]=='tick':out.extend([['F',t[1]]]*int(t[2]))
  elif t[0]=='alternate':out.extend([['F',str(1+i%2)] for i in range(int(t[1]))])
  else:raise ValueError(t)
 return out
def rnd(x):return math.floor(x+.5) if x>=0 else math.ceil(x-.5)
def physics(p,cmd,n=32):
 W=120.;g=9.81;m=W/g;I=m*(1./12.+.04);dt=1./(60*n);xl,cl,xr,cr=cmd
 def forces(s):
  z,theta,v,w=s[1:5];sin,cos=math.sin(theta),math.cos(theta)
  def point(x,y,cap,k,d):
   r=x-.7;gap=z+r*sin-y;vy=v+r*cos*w
   if gap>=0 or cap<=0:return 0.
   return min(cap,max(0.,-k*gap-d*vy))
  return [point(xl,1.,cl,10000.,240.),point(xr,1.,cr,10000.,240.),point(0,.4,100000.,40000.,420.),point(1,.4,100000.,40000.,420.)]
 s=p[:];total=[0.]*6
 for _ in range(n):
  f=forces(s);sn=f[0]+f[1]+f[2]+f[3];torque=math.cos(s[2])*((xl-.7)*f[0]+(xr-.7)*f[1]-.7*f[2]+.3*f[3])
  for i in range(4):total[i]+=f[i]
  total[4]+=f[0]>0;total[5]+=f[1]>0
  s[3]+=dt*(sn-W)/m;s[4]+=dt*torque/I;s[1]+=dt*s[3];s[2]+=dt*s[4]
 s[0]+=1
 for j in range(4):s[5+j]=total[j]/n
 s[9:13]=forces(s);s[13:15]=[total[4]/n,total[5]/n]
 s[15]=.5*m*s[3]*s[3]+.5*I*s[4]*s[4]+W*s[1]
 return s
def audit(directory,command,lib):
 rows=[json.loads(x) for x in (directory/'trace.jsonl').read_text().splitlines()];cmds=expand(command);assert len(rows)==len(cmds),(len(rows),len(cmds))
 a=Sync(lib);s=a.state();assert s.call('bind_clock',0,ORIGIN)==0 and s.call('register',201,1)==0
 checks=0;fails=[];p=[0.,1.,0.,0.,0.,0.,0.,0.,0.,0.,0.,0.,0.,0.,0.,120.];sessions=[];outcomes=[];denials=[];credit={};receipts=[];maxerr=0.;maxrel=0.;physics_ticks=0;bench_ticks=0
 def ck(v,n,t,detail=None):
  nonlocal checks
  checks+=1
  if not v:fails.append({'tick':t,'check':n,'detail':detail})
 def get(n,id,*args):
  try:return s.get(n,4 if n=='progress' else 12,201,1,id,*args)
  except AssertionError:return [0]*(4 if n=='progress' else 12)
 def do(n,t,id,actor,*args):return s.call(n,t,201,1,id,actor,10*id+actor,id,*args)
 def find(id):return next(x for x in sessions if x['session']==id)
 for r,raw in zip(rows,cmds):
  t=s.get('clock_status',4)[1];tick=r['tick'];cmd=raw[5:] if raw[0]=='auth' else raw;n=cmd[0];before=s.save();rc=0
  if r['action']=='request':
   ck(not r['advanced'] and tick==t,'authority denial no clock',tick)
  else:
   ck(n==r['action'],'command alignment',tick)
   h=sessions[-1] if sessions else None;id=h['session'] if h else None;b=h['baseline'] if h else None
   if n=='S':
    sid,base,c1,c2,x1,x2,d=map(int,cmd[1:]);sessions.append({'session':sid,'baseline':base,'baseline_set':False,'baseline_z_m':0.,'baseline_theta':0.,'capacity_mN':[c1,c2],'material_x_mm':[x1,x2],'deadline':ORIGIN+24*d});credit[sid]={'total':0,'streak':0,'max':0,'last':0,'bench_authorized':0,'actor_force':[0,0]}
   elif n=='I':
    who=int(cmd[1]);rc=do('invite',t,id,who,h['capacity_mN'][who-1],h['deadline'])
   elif n=='K':
    who,yes=map(int,cmd[1:]);rc=do('consent',t,id,who,yes)
    if rc==0 and not yes:credit[id]['streak']=0
   elif n=='B':
    who=int(cmd[1]);rc=do('begin',t,id,who,b,700,rnd(p[1]*1000))
    if not rc and not h['baseline_set']:h['baseline_set']=True;h['baseline_z_m']=p[1];h['baseline_theta']=p[2]
   elif n=='D':
    who,rid=map(int,cmd[1:3]);target=int(cmd[3]) if len(cmd)==4 else id;base=find(target)['baseline'];rc=do('contribute',t,target,who,base,rid)
    if not rc and not any(x['receipt']==rid for x in receipts):receipts.append({'tick':tick,'actor':who,'session':target,'receipt':rid,'progress':get('progress',target)})
   elif n=='C':
    who,rid=map(int,cmd[1:]);rc=-100
    if get('actor_status',id,who)[10]:rc=s.call('commit',t,201,1,id,b,rid)
    if not rc and not any(x['receipt']==rid for x in outcomes):outcomes.append({'tick':tick,'session':id,'receipt':rid,'progress':get('progress',id),'actual':p[:]})
   elif n=='R':
    who=int(cmd[1]);target=int(cmd[2]) if len(cmd)==3 else id;rc=do('release',t,target,who)
    if not rc and not get('status',target)[7]:credit[target]['streak']=0
   elif n=='F':
    mask=int(cmd[1]);use=[do('can_use',t,id,who) for who in (1,2)]
    caps=[h['capacity_mN'][j]/1000. if use[j]==0 and mask&(1<<j) else 0. for j in range(2)];exp=[h['material_x_mm'][0]/1000.,caps[0],h['material_x_mm'][1]/1000.,caps[1]]
    ck(r['use_rc']==use and r['cmd']==exp and r['requested_mask']==mask,'authority gates actual physical cap',tick)
    p=physics(p,exp);physics_ticks+=1
    err=max(abs(x-y) for x,y in zip(p,r['actual_state']));maxerr=max(maxerr,err);rel=max(abs(x-y)/max(1.,abs(y)) for x,y in zip(p,r['actual_state']));maxrel=max(maxrel,rel)
    ck(rel<1e-10,'independent 32-substep physical force and pose',tick,rel)
    # Trace actual measured values are authoritative input to C ABI; independent integration agrees.
    actual=r['actual_state'];contacts=[int(actual[13]==1 and actual[5]>0),int(actual[14]==1 and actual[6]>0)]
    force=[rnd(actual[5]*1000),rnd(actual[6]*1000),rnd((actual[7]+actual[8])*1000)]
    torque=math.cos(actual[2])*((exp[0]-.7)*actual[5]+(exp[2]-.7)*actual[6])
    geo=bool(all(contacts) and actual[7]==actual[8]==actual[11]==actual[12]==0 and abs(actual[5]+actual[6]-120)<.1 and abs(torque)<.1)
    stable=abs(actual[2])<.02 and abs(actual[3])<.001 and abs(actual[4])<.005 and .90<actual[1]<1.05
    ck(r['contacts']==contacts and r['reaction_mN']==force and r['geometry_ok']==geo and r['stable']==stable,'independent force/torque/pose/bench classification',tick)
    ck(tick==t+1 and s.call('sync',tick)==0,'exact shared world clock physical tick',tick)
    args=[tick,201,1,id,b,1,10*id+1,id,2,10*id+2,id,*contacts,*force,int(geo),int(stable)]
    sample_rc=s.call('sample',*args);ck(sample_rc==r['sample_rc'],'atomic C ABI actual sample result',tick,{'expected':sample_rc,'actual':r['sample_rc']})
    qualified=(sample_rc==0 and all(contacts) and all(0<force[j]<=h['capacity_mN'][j] for j in (0,1)) and 119000<=sum(force[:2])<=121000 and force[2]==0 and geo and stable)
    c=credit[id]
    if not sample_rc:
     if qualified:
      c['streak']=c['streak']+1 if c['last']==tick-1 else 1;c['total']+=1;c['max']=max(c['max'],c['streak'])
      for j in (0,1):c['actor_force'][j]+=force[j]
     else:c['streak']=0
     c['last']=tick;c['bench_authorized']+=force[2]>0
    else:c['streak']=0
    bench_ticks+=force[2]>0
    ck(get('progress',id)==[c['streak'],c['max'],c['total'],30 if get('status',id)[0] else 0],'independent consecutive and cumulative synchronized credit',tick)
    for j in (0,1):
     m=get('actor_status',id,j+1);ck(m[8:10]==[c['total'],c['actor_force'][j]],'per actor reaction ledger excludes bench',tick)
   if n!='F':ck(tick==t and not r['advanced'],'nonphysical authority no clock advance',tick)
   ck(rc==r['rc'],'exact C ABI authority result',tick,{'expected':rc,'actual':r['rc'],'cmd':cmd})
   if rc<0:denials.append({'tick':tick,'cmd':cmd,'rc':rc})
  ck(r['clock']==s.get('clock_status',4),'shared clock exact',tick)
  expected=[{k:v for k,v in h.items() if k!='deadline'}|{'group':get('status',h['session']),'progress':get('progress',h['session']),'members':[get('actor_status',h['session'],j) for j in (1,2)]} for h in sessions]
  # Baseline from reference double arithmetic; these compare bit-exact or very small tolerance.
  rx=r['sessions'];ck(len(rx)==len(expected),'session count exact',tick)
  for h,w in zip(expected,rx):
   for k in ['baseline_z_m','baseline_theta']:
    ck(abs(h[k]-w[k])<1e-10,k+' actual prior pose',tick)
   ck({k:v for k,v in h.items() if k not in ['baseline_z_m','baseline_theta']}=={k:v for k,v in w.items() if k not in ['baseline_z_m','baseline_theta']},'all session/member authority state exact',tick)
  ck(max(abs(x-y)/max(1.,abs(y)) for x,y in zip(p,r['actual_state']))<1e-10,'physical state no unauthorized change',tick)
 final=(directory/'sync.bin').read_bytes();ck(s.save()==final,'exact native sync checkpoint bytes',-1);q=a.state();ck(q.load(final)==0 and q.save()==final,'checkpoint exact reopen',-1)
 phys=(directory/'support.bin').read_bytes();v=struct.unpack('<16d',phys);ck(max(abs(x-y)/max(1.,abs(y)) for x,y in zip(p,v))<1e-10,'independent final reduced solver state',-1)
 return {'checks':checks,'failures':fails,'physics_ticks':physics_ticks,'bench_ticks':bench_ticks,'max_absolute_physics_error':maxerr,'max_relative_physics_error':maxrel,'credit':credit,'receipts':receipts,'outcomes':outcomes,'denials':denials,'final_sessions':rows[-1]['sessions'],'sync_sha256':sha(final),'physical_sha256':sha(phys),'trace_sha256':sha((directory/'trace.jsonl').read_bytes())}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--directory',type=pathlib.Path,required=True);p.add_argument('--command',type=pathlib.Path,required=True);p.add_argument('--lib',type=pathlib.Path,default=H/'liblivs_route_r21.so');p.add_argument('--out',type=pathlib.Path,required=True);x=p.parse_args();r=audit(x.directory,x.command,x.lib);jwrite(x.out,r);print(r);raise SystemExit(bool(r['failures']))
