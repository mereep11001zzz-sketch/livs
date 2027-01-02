"""Independent native replay of cooperative authority and real per-actor direct contact/drive."""
import pathlib,argparse,json,math
from verify_coop import Coop
from verify_frontier_r20 import sha,jwrite
from audit_exclusive import expand,pp,objp,dist,ORIGIN
H=pathlib.Path(__file__).resolve().parent
def rnd(x):return math.floor(x+.5) if x>=0 else math.ceil(x-.5)
def audit(directory,command,lib):
 rows=[json.loads(x) for x in (directory/'trace.jsonl').read_text().splitlines()];cmds=expand(command);assert len(rows)==len(cmds),(len(rows),len(cmds))
 a=Coop(lib);s=a.state();assert s.call('bind_clock',0,ORIGIN)==0 and s.call('register',101,1,2,2)==0
 checks=0;fails=[];prev=None;session=20001;baseline=20011;generation=1;bp=None;receipts=[];outcomes=[];denied=[];credits=[0,0];actual_ops=0
 def ck(v,n,t,detail=None):
  nonlocal checks
  checks+=1
  if not v:fails.append({'tick':t,'check':n,'detail':detail})
 def get(n,*args):
  try:return s.get(n,12,101,1,session,*args)
  except AssertionError:return [0]*12
 def grant(actor):return 20100+actor if generation==1 else 20100+actor+(generation-1)*100
 def do(n,t,actor,*args):return s.call(n,t,101,1,session,actor,grant(actor),generation,*args)
 for r,raw in zip(rows,cmds):
  t=s.get('clock_status',4)[1];tick=r['tick'];cmd=raw[6:] if raw[0]=='auth' else raw;n=cmd[0];before=s.save();rc=0
  if r['action']=='request':
   ck(not r['advanced'] and tick==t,'authority denial no clock',tick);ck(r['coop']==get('status') and r['members']==[get('actor_status',j) for j in (1,2)],'authority denial no coop change',tick);prev=r;continue
  ck(n==r['action'],'input command alignment',tick)
  if n=='I':
   actor,d=map(int,cmd[1:]);rc=do('invite',t,actor,ORIGIN+24*d)
  elif n=='K':
   actor,yes=map(int,cmd[1:]);rc=do('consent',t,actor,yes)
  elif n=='B':
   actor=int(cmd[1]);rc=-100
   old=prev or r
   if dist(pp(old,actor),objp(old,101))<=600:
    pose=objp(old,101);rc=do('begin',t,actor,baseline,rnd(pose[0]),rnd(pose[2]))
    if not rc and bp is None:bp=pose[:3]
  elif n=='D':
   actor,receipt=map(int,cmd[1:]);rc=do('contribute',t,actor,baseline,receipt)
   if not rc and not any(x['receipt']==receipt for x in receipts):receipts.append({'tick':tick,'actor':actor,'receipt':receipt,'qualified_steps':get('actor_status',actor)[7],'session':session})
  elif n=='U':
   actor,receipt=map(int,cmd[1:]);rc=-100;pose=objp(prev or r,101)
   if get('actor_status',actor)[8] and bp is not None and dist(pose,bp)>=100:
    rc=s.call('commit',t,101,1,session,baseline,receipt,rnd(pose[0]),rnd(pose[2]))
    if not rc and not any(x['receipt']==receipt for x in outcomes):outcomes.append({'tick':tick,'receipt':receipt,'session':session,'displacement_mm':dist(pose,bp),'pose_mm':pose[:3],'baseline_mm':bp})
  elif n=='L':
   actor=int(cmd[1]);rc=do('release',t,actor)
  elif n=='H':
   # New session command: confirmed schema must match source before use.
   session,baseline=map(int,cmd[1:]);generation+=1;bp=None
  elif n=='E':
   expected=list(map(int,cmd[1:]));use=[do('can_use',t,j) for j in (1,2)]
   for j in (1,2):
    if use[j-1] or dist(pp(prev,j),objp(prev,101))>600:expected[(j-1)*2:j*2]=[0,0]
   ck(r['use_rc']==use and r['cmd']==expected,'native prephysical actor distance + consent/generation gate',tick,{'expected':expected,'use':use})
   ck(tick==t+1 and s.call('sync',tick)==0,'single shared 24q clock step',tick)
   credit=[0,0]
   for j in (1,2):
    if expected[(j-1)*2] or expected[(j-1)*2+1]:
     k=2 if j==1 else 6;contact=int(bool(r['pair_contacts'][k] or r['pair_contacts'][k+1]));drive=int(r['drive_N'][j-1]>0);credit[j-1]=contact*drive;credits[j-1]+=credit[j-1]
     ck(do('step',tick,j,contact,drive)==0,'native postphysical per actor measured contribution',tick)
   ck(r['credit']==credit,'no borrowed contact or drive proof',tick)
   actual_ops+=bool(expected[0] or expected[1] or expected[2] or expected[3])
  elif n in ('M','F','Y','W','J'):
   if not r['advanced']:rc=-100
   else:ck(tick==t+1 and s.call('sync',tick)==0,'single shared 24q clock step',tick)
  else:
   if n in ('P','Q','R','A','V','C'):rc=-100 if r['result']=='exclusive_policy_denied' else r['rc']
   else:rc=r['rc']
  if n not in ('M','F','Y','W','J','E'):ck(not r['advanced'] and tick==t,'nonphysical authority no clock advance',tick)
  ck(rc==r['rc'],'exact C ABI result',tick,{'expected':rc,'actual':r['rc'],'cmd':cmd})
  if rc<0:denied.append({'tick':tick,'cmd':cmd,'rc':rc})
  ck(r['coop']==get('status'),'group state exact',tick)
  ck(r['members']==[get('actor_status',j) for j in (1,2)],'two individual member state exact',tick)
  ck(r['clock']==s.get('clock_status',4),'authoritative calendar exact',tick)
  if bp is not None:ck(r['coop_baseline']==bp,'actual shared baseline pose exact',tick)
  if prev and r['advanced']:
   for j in (1,2):ck(dist(pp(prev,j),pp(r,j))<=50,'finite actor movement from actual physics',tick)
  prev=r
 final=(directory/'coop.bin').read_bytes();ck(s.save()==final,'byte exact native coop checkpoint',-1);q=a.state();ck(q.load(final)==0 and q.save()==final,'exact checkpoint reopen',-1)
 return {'checks':checks,'failures':fails,'credits':credits,'actual_drive_ticks':actual_ops,'contribution_receipts':receipts,'outcomes':outcomes,'denials':denied,'final_group':get('status'),'final_members':[get('actor_status',j) for j in (1,2)],'coop_sha256':sha(final),'trace_sha256':sha((directory/'trace.jsonl').read_bytes())}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--directory',type=pathlib.Path,required=True);p.add_argument('--command',type=pathlib.Path,required=True);p.add_argument('--lib',type=pathlib.Path,default=H/'liblivs_route_r20.so');p.add_argument('--out',type=pathlib.Path,required=True);x=p.parse_args();r=audit(x.directory,x.command,x.lib);jwrite(x.out,r);print(r);raise SystemExit(bool(r['failures']))
