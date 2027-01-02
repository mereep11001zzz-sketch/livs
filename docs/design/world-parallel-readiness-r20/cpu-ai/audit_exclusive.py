"""Replay explicit shared-slot authority and independent measured physical proof/cues from native traces."""
import pathlib,json,argparse,math
import numpy as np
from verify_slot import Slots,Req
from verify_frontier_r20 import sha,jwrite
from geometry_observation import fixture,slab,transform_door,transform_body
H=pathlib.Path(__file__).resolve().parent;ORIGIN=5832819600
def expand(path):
 out=[]
 for line in path.read_text().splitlines():
  t=line.split()
  if not t or t[0][0]=='#':continue
  if t[0]=='auth':out.append(t)
  elif t[0]=='batch':out.append(['Q','0',t[2]])
  elif t[0]=='tick':out.extend([t[1:6]]*int(t[6]))
  elif t[0]=='auto':out.extend([['J']]*int(t[1]))
  elif t[0]=='wait':out.extend([['W']]*int(t[1]))
  else:raise ValueError(t)
 return out
def pp(r,a):return r['bodies'][2 if a==1 else 5]['pose']
def objp(r,o):return r['bodies'][3 if o==101 else 4]['pose']
def dist(a,b):return math.hypot(a[0]-b[0],a[2]-b[2])
def visible(r,fix,eye,target,skip_obj,show_peer,actor,limit=.8):
 room,parts=fix;eye=np.asarray(eye[:3]);p=np.asarray([target[:3]])
 # independent union interval and slab visibility
 old=slab(eye,p,np.array([-1500,-100000,-2000]),np.array([5000,100000,2500]));new=slab(eye,p,np.array([5000,-100000,room[1]]),np.array([5000+room[2],100000,room[3]]))
 covered=-1.
 for lo,hi,hit in (old,new):
  if hit[0] and lo[0]<=1e-12:covered=max(covered,hi[0])
 for lo,hi,hit in (old,new):
  if hit[0] and lo[0]<=covered+1e-12:covered=max(covered,hi[0])
 if covered<limit-1e-12:return False
 def hide(e,p,lo,hi):
  a,b,hit=slab(e,p,np.asarray(lo),np.asarray(hi));return bool(hit[0] and a[0]<limit-1e-12)
 for j,k in enumerate(('A','B')):
  ang=r[k]['angle']
  if hide(transform_door(eye,j,ang),transform_door(p,j,ang),[0,0,-20],[950,2050,20]):return False
 for lo,hi in parts:
  if lo[1]<=700<=hi[1] and hide(eye,p,lo,hi):return False
 for j in (0,1,3,4,5 if actor==1 else 2):
  if j==({101:3,102:4}.get(skip_obj,-1)) or (j in (2,5) and not show_peer):continue
  bp=r['bodies'][j]['pose'];size=np.array([150,700,150] if j in (2,5) else [250,400,250])
  if hide(transform_body(eye,bp),transform_body(p,bp),-size,size):return False
 return True
def cue(r,fix,actor,obj):
 a,b=pp(r,actor),pp(r,3-actor);o=objp(r,obj);vis=dist(a,o)<=1200 and visible(r,fix,a,o,obj,True,actor)
 busy=vis and dist(b,o)<=600 and dist(a,b)<=1200 and visible(r,fix,a,b,obj,False,actor)
 return [int(vis),int(busy)]
def audit(directory,command,manifest,lib):
 rows=[json.loads(x) for x in (directory/'trace.jsonl').read_text().splitlines()];cmds=expand(command);assert len(rows)==len(cmds),(len(rows),len(cmds))
 new_schema=any('started' in p for row in rows for p in row['proofs']);fix=fixture(manifest);a=Slots(lib);s=a.state();assert s.call('bind_clock',0,ORIGIN)==0
 for i in [101,102]:assert s.call('register',i,1)==0
 checks=0;fails=[];previous=None;proofs={};grants=[];denied=[];receipts=[];cues=[];maxstep=0.;concurrent=0;pending_ren=0
 def ck(v,n,t,detail=None):
  nonlocal checks
  checks+=1
  if not v:fails.append({'tick':t,'check':n,'detail':detail})
 def plan(i):
  try:return s.get('plan_status',12,i)
  except AssertionError:return [0]*12
 def held(actor):
  return next((x for x in proofs.values() if x['actor']==actor and s.get('status',8,x['object'],1)[4]==x['token']),None)
 def request(actor,rid):
  p=plan(actor);return Req(actor,p[0],p[1],p[2],p[3],p[4],p[6],1,rid)
 for row,raw in zip(rows,cmds):
  t=s.get('clock_status',4)[1];tick=row['tick'];cmd=raw[6:] if raw[0]=='auth' else raw;n=cmd[0];before=s.save()
  if row['action']=='request':
   ck(not row['advanced'] and tick==t,'authority/actor denial no clock',tick)
   ck(row['slots']==[s.get('status',8,i,1) for i in [101,102]] and row['plans']==[plan(i) for i in [1,2]],'denied authority no mutation',tick)
   previous=row;continue
  ck(row['action']==n,'command trace alignment',tick,[n,row['action']])
  rc=0
  if n=='P':
   who,task,obj,g,l,imp,d=map(int,cmd[1:]);rc=s.call('plan',who,task,obj,1,g,l,imp,ORIGIN+24*d)
  elif n=='Q':
   who,rid=map(int,cmd[1:]);rs=[request(who,rid)] if who else [request(1,rid),request(2,rid+1)]
   if who:rc,code,token=s.claim(t,rs[0]);outs=[(code,token)]
   else:rc,outs=s.batch(t,rid,rs)
   for rq,(code,token) in zip(rs,outs):
    ck(row['codes'][rq.actor-1]==code,'actual adjudication result',tick)
    if not code and token not in proofs:
     base=objp(previous or row,rq.instance)[:3];proofs[token]={'actor':rq.actor,'task':rq.task,'object':rq.instance,'grant':rq.grant,'lease':rq.lease,'token':token,'receipt':0,'force':0,'contact':0,'baseline':base};grants.append({'tick':tick,'actor':rq.actor,'object':rq.instance,'token':token});
     if new_schema:proofs[token]['started']=False
    elif code:denied.append({'tick':tick,'actor':rq.actor,'object':rq.instance,'code':code})
  elif n=='R':
   who,task,obj,g,l=map(int,cmd[1:]);rc=s.call('release',t,who,task,obj,1,g,l)
  elif n=='A':
   who,task,obj,g,l,d=map(int,cmd[1:]);rc=s.call('alternative',t,who,task,obj,1,g,l,ORIGIN+24*d)
  elif n=='V':
   who,epoch,approve=map(int,cmd[1:]);rc=s.call('resolve',t,who,epoch,approve)
  elif n=='O':
   who,obj=map(int,cmd[1:]);expect=cue(previous or row,fix,who,obj)
   rc=0;actual=s.observe(who,obj,*expect)
   ck(row['cues']==actual==expect,'independent actor-only cue geometry',tick,{'expect':expect,'native':row['cues']});ck(s.save()==before,'observation no authoritative mutation',tick);cues.append({'tick':tick,'actor':who,'object':obj,'cue':actual})
  elif n=='C':
   who,rid=map(int,cmd[1:]);p=held(who);result='denied_physical_proof'
   if p and s.call('can_use',t,who,p['task'],p['object'],1,p['grant'],p['lease'])==0 and p['force'] and p['contact'] and dist(objp(previous or row,p['object']),p['baseline'])>=100:
    if not p['receipt'] and all(x['receipt']!=rid for x in proofs.values()):p['receipt']=rid;result='committed';receipts.append({'tick':tick,'actor':who,'object':p['object'],'receipt':rid,'delta_mm':dist(objp(previous or row,p['object']),p['baseline']),'contact':p['contact']})
    elif p['receipt']==rid:result='duplicate'
   ck(result==row['result'],'object/actor-specific physical proof',tick,{'expected':result,'actual':row['result']})
  if n=='X':
   who,task,obj,g,l=map(int,cmd[1:]);rc=s.call('can_use',t,who,task,obj,1,g,l)
  if n in ('M','F','Y','W','J'):
   if n=='Y' and previous:
    a0,b0=pp(previous,1),pp(previous,2);raw=list(map(int,cmd[1:]));x=a0[0]-b0[0];z=a0[2]-b0[2];dx=(raw[0]-raw[2])*.15;dz=(raw[1]-raw[3])*.15
    u=max(0.,min(1.,-(x*dx+z*dz)/max(1e-12,dx*dx+dz*dz)));pred=math.hypot(x+u*dx,z+u*dz)
    ck(abs(pred-row['predicted_gap_mm'])<1e-6,'independent local predicted separation',tick)
    ck(row['cmd']==([0]*4 if pred<450 else raw),'local yield decision not global lock',tick)
   if n=='F':
    expected=list(map(int,cmd[1:]))
    for who in [1,2]:
     p=held(who)
     if not p or s.call('can_use',t,who,p['task'],p['object'],1,p['grant'],p['lease']) or dist(pp(previous,who),objp(previous,p['object']))>600:expected[2*(who-1):2*who]=[0,0]
    ck(row['cmd']==expected,'actual per-Liv physical gate',tick)
    for who in [1,2]:
     if expected[2*(who-1)] or expected[2*(who-1)+1]:
      p=held(who)
      if new_schema and not p['started']:p['started']=True;p['baseline']=objp(previous,p['object'])[:3]
      p['force']+=int(row['drive_N'][who-1]>0);k=(2 if who==1 else 6)+(2 if p['object']==102 else 0);p['contact']+=int(bool(row['pair_contacts'][k] or row['pair_contacts'][k+1]))
   ck(s.call('sync',tick)==0 and tick==t+1,'exact single authoritative time tick',tick)
   if previous:
    for who in [1,2]:
     step=dist(pp(previous,who),pp(row,who));maxstep=max(maxstep,step);ck(step<=50,'finite physical actor displacement',tick,step)
   if plan(1)[7] and held(2):pending_ren+=1
  else:ck(not row['advanced'] and tick==t,'nonphysical command no clock advance',tick)
  ck(rc==row['rc'],'exact C ABI rc',tick,{'expected':rc,'actual':row['rc']})
  ck(row['clock']==s.get('clock_status',4),'common clock exact',tick)
  ck(row['plans']==[plan(i) for i in [1,2]],'actor-specific plan/consult exact',tick)
  ck(row['slots']==[s.get('status',8,i,1) for i in [101,102]],'shared per-instance slot exact',tick)
  ck(row['proofs']==list(proofs.values()),'actual measured baseline/receipt and independent force/contact ledger',tick)
  concurrent+=int(bool(row['slots'][0][0] and row['slots'][1][0] and row['advanced']))
  previous=row
 final=(directory/'slot.bin').read_bytes();ck(s.save()==final,'shared authority final checkpoint exact',-1);q=a.state();ck(q.load(final)==0 and q.save()==final,'independent exact reopen',-1)
 return {'checks':checks,'failures':fails,'grants':grants,'denials':denied,'receipts':receipts,'cues':cues,'concurrent_physical_ticks':concurrent,'Ren_held_while_Aya_pending_ticks':pending_ren,'max_physical_step_mm':maxstep,'final_clock':s.get('clock_status',4),'final_plans':[plan(i) for i in [1,2]],'final_slots':[s.get('status',8,i,1) for i in [101,102]],'slot_sha256':sha(final),'trace_sha256':sha((directory/'trace.jsonl').read_bytes())}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--directory',type=pathlib.Path,required=True);p.add_argument('--command',type=pathlib.Path,required=True);p.add_argument('--manifest',type=pathlib.Path,required=True);p.add_argument('--lib',type=pathlib.Path,default=H/'liblivs_route_r20.so');p.add_argument('--out',type=pathlib.Path,required=True);x=p.parse_args();r=audit(x.directory,x.command,x.manifest,x.lib);jwrite(x.out,r);print(r);raise SystemExit(bool(r['failures']))
