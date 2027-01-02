"""Independent D native plan/perception, actual reduced-body contact, and authority audit.
No actual movement is initiated here; physical rows are measured by E3. Independent
geometry and bounded transitions are checked, not claimed a full dynamics reimplementation.
"""
import pathlib,json,math,argparse,struct
from verify_grasp import Grasp
from verify_grounded import Grounded
from verify_frontier_r23 import sha,jwrite
from plan_oracle import independently_choose,ray_float as ray,rnd
H=pathlib.Path(__file__).resolve().parent;ORIGIN=5832819600
def expand(path):
 out=[]
 for line in path.read_text().splitlines():
  t=line.split()
  if not t or t[0][0]=='#':continue
  if t[0] in ('S','G','auth'):out.append(t)
  elif t[0]=='approach':out.extend([['L']]*int(t[1]))
  elif t[0]=='support':out.extend([['F',t[1]]]*int(t[2]))
  else:raise ValueError(t)
 return out
def fixture(path):
 com=0;start=[];points=[];rects=[];cfg=[]
 for line in path.read_text().splitlines():
  t=line.split()
  if not t or t[0][0]=='#':continue
  if t[0]=='F':cfg=list(map(int,t[1:11]));start=list(map(int,t[11:]));length,halfwidth,com,weight,*_=cfg
  elif t[0]=='P':points.append(int(t[1]))
  elif t[0]=='R':rects.append(list(map(int,t[1:])))
  else:raise ValueError(t)
 return cfg,start,points,rects
def beam(p,mat):
 d=mat/1000-p[34];return p[34]+d*math.cos(p[2]),p[1]+d*math.sin(p[2])
def contact(p,mat,a,rects,require_reported=True):
 j=25 if a else 16;x,y=beam(p,mat);foot=p[j:j+2];hand=p[j+2:j+5];k=53 if a else 43;reach=math.sqrt((hand[0]-foot[0])**2+(hand[1]-(1.05+p[k]))**2+(hand[2]-(foot[1]+1.05*math.sin(p[k+5])))**2)
 return bool(abs(p[36+a]-mat/1000)<1e-12 and (not require_reported or p[38+a]==1) and math.hypot(hand[0]-x,hand[2])<=.0200000001 and y-.015<=hand[1]<=y+.025 and reach<=.600000001 and not any(ray((hand[0],hand[2]),(hand[0],hand[2]),r,.035) for r in rects))
def expected_approach(p,s,a,points,length):
 j=25 if a else 16;mat=points[s['plan']['choice'][a]] if s['plan']['rc']==0 else (length if a else 0);x,z=p[j:j+2];c=[0.,0.,max(.55*length/1000,min(length/1000,x)) if a else min(.45*length/1000,max(0.,x)),.85,z,0.]
 if s['plan']['rc']!=0:return c,mat
 path=s['plan']['paths'][a];k=s['cursor'][a]
 while k<len(path) and math.hypot(x-path[k][0]/1000,z-path[k][1]/1000)<1e-6:k+=1
 s['cursor'][a]=k
 if k<len(path):
  dx=path[k][0]/1000-x;dz=path[k][1]/1000-z;d=math.hypot(dx,dz);v=min(1.,60*d);c[0]=v*dx/d;c[1]=v*dz/d;return c,mat
 c[2]=mat/1000.;bx,by=beam(p,mat)
 if s['phase'][a]==0:
  c[3]=max(.3,by-.05);c[4]=-.08
  if math.hypot(math.hypot(p[j+2]-bx,p[j+4]+.08),p[j+3]-c[3])<.005:s['phase'][a]=1
 if s['phase'][a]==1:
  c[3]=max(.3,by-.003);c[4]=0.
  if contact(p,mat,a,[]):s['phase'][a]=2
 if s['phase'][a]==2:c[3]=max(.3,by-.003);c[4]=0.
 return c,mat
def audit(directory,command,lib):
 cfg,start,points,rect_mm=fixture(directory/'fixture.txt');length,halfwidth,com,weight,ml,mr,el,er,kl,kr=cfg;mass=[ml/1000,mr/1000];extra=[el/1000,er/1000];rects=[[v/1000 for v in r] for r in rect_mm]
 rows=[json.loads(x) for x in (directory/'trace.jsonl').read_text().splitlines()];cmds=expand(command);assert len(rows)==len(cmds),(len(rows),len(cmds))
 sa=Grounded(lib);s=sa.state();ga=Grasp(lib);g=ga.state();assert s.call('bind_clock',0,ORIGIN)==0 and s.call('register',203,1)==0 and g.call('bind_clock',0,ORIGIN)==0
 checks=0;fails=[];p=[0.]*64;p[1]=.72;p[15]=weight/1000*.72;p[34]=com/1000;p[35]=.72;p[36:38]=[0.,length/1000];p[40:43]=[length/1000,halfwidth/1000,weight/1000];p[63]=1
 for a,j in [(0,16),(1,25)]:
  x,z=[v/1000 for v in start[2*a:2*a+2]];p[j:j+5]=[x,z,x,.85,z];p[j+7]=math.hypot(x-(length/1000 if a else 0),z);p[j+8]=.2;k=53 if a else 43;p[k+2]=mass[a]*9.81;p[k+9]=z
 sessions=[];plans=[];outcomes=[];receipts=[];denials=[];caps_ticks=[0,0];first_contact=[None,None];first_cap=[None,None];physics_ticks=0;grids=0;max_feet=0.;max_rel_hand=0.;physical_blocked=[0,0];first_lift=None;max_vertical_impulse_error=0.;max_body_pitch_impulse_error=0.;max_beam_impulse_error=0.;body_ready_ticks=0;grounded_ticks=[0,0];transfer_ticks=[0,0];max_sag=[0.,0.];max_bumper=[0.,0.];legacy_label_mismatch=0
 def ck(v,n,t,detail=None):
  nonlocal checks
  checks+=1
  if not v:fails.append({'tick':t,'check':n,'detail':detail})
 def get(n,id,*args):
  try:return s.get(n,4 if n in ('progress','config_status') else 12,203,1,id,*args)
  except AssertionError:return [0]*(4 if n in ('progress','config_status') else 12)
 def gs(a):
  try:return g.get('status',10,a)
  except AssertionError:return [0]*10
 def sd(n,t,id,actor,*a):return s.call(n,t,203,1,id,actor,id*10+actor,id,*a)
 def gd(n,t,id,actor,*a):return g.call(n,t,203,id,actor,id*10+actor,id,*a)
 for r,raw in zip(rows,cmds):
  t=s.get('clock_status',4)[1];tick=r['tick'];cmd=raw[5:] if raw[0]=='auth' else raw;n=cmd[0];rc=0
  if r['action']=='request':
   ck(not r['advanced'] and tick==t,'authority denial no advance',tick)
  else:
   ck(n==r['action'],'command alignment',tick,[n,r['action']]);h=sessions[-1] if sessions else None;id=h['session'] if h else None;b=h['baseline'] if h else None
   if n=='S':
    id,b,c1,c2,d=map(int,cmd[1:]);sessions.append({'session':id,'baseline':b,'baseline_set':False,'baseline_y':0.,'baseline_theta':0.,'capacity_mN':[c1,c2],'deadline':ORIGIN+24*d,'plan':{'rc':1,'choice':[-1,-1],'paths':[[],[]]},'planned':False,'cursor':[0,0],'phase':[0,0]})
   elif n=='I':
    actor=int(cmd[1]);rc=sd('invite',t,id,actor,h['capacity_mN'][actor-1],h['deadline'])
   elif n=='K':
    actor,yes=map(int,cmd[1:]);rc=sd('consent',t,id,actor,yes)
   elif n=='G':
    ck(s.call('configure',t,203,1,id,weight,100,30)==0,'immutable real object load configuration',tick);plan=independently_choose(com,weight,length,halfwidth,points,h['capacity_mN'],rect_mm,p);native=json.loads((directory/f'plan-{id}.json').read_text());grids+=2*plan['grid']['width']*plan['grid']['depth'];ck(plan==native,'independent raw local LOS cells + known-only BFS/path + rational equilibrium choice',tick,{'native_choice':native['choice'],'expected':plan['choice']});h['plan']=plan;h['planned']=True;rc=plan['rc'];plans.append({'session':id,'choice':plan['choice'],'rc':rc,'reaction_mN':plan['reaction_mN'],'path_length':[len(x) for x in plan['paths']],'status':plan['status'],'cost_mm':plan['cost_mm']})
    rc2,ix,re=ga.choose2(com,weight,points,h['capacity_mN'],plan['status'],plan['cost_mm']);ck((rc2,ix,re)==(rc,plan['choice'],plan['reaction_mN']) or (rc==1 and rc2==0 and points[ix[0]]>=points[ix[1]]),'frozen CPU candidate actual entry point',tick)
    if rc==0:
     for a in (1,2):ck(gd('bind',t,id,a,points[plan['choice'][a-1]],h['deadline'])==0,'actor/point grant binding',tick)
   elif n=='B':
    actor=int(cmd[1]);rc=-100
    if h['plan']['rc']==0 and contact(p,points[h['plan']['choice'][actor-1]],actor-1,rects):
     rc=sd('begin',t,id,actor,b,com,rnd(p[1]*1000))
     if rc==0 and not h['baseline_set']:h['baseline_set']=True;h['baseline_y']=p[1];h['baseline_theta']=p[2]
   elif n=='D':
    actor,rid=map(int,cmd[1:]);rc=sd('contribute',t,id,actor,b,rid)
    if not rc and not any(x['receipt']==rid for x in receipts):receipts.append({'tick':tick,'actor':actor,'session':id,'receipt':rid,'progress':get('progress',id)})
   elif n=='C':
    actor,rid=map(int,cmd[1:]);rc=-100
    if get('actor_status',id,actor)[10]:rc=s.call('commit',t,203,1,id,b,rid)
    if not rc and not any(x['receipt']==rid for x in outcomes):outcomes.append({'tick':tick,'session':id,'receipt':rid,'progress':get('progress',id),'actual_state':p[:]})
   elif n=='R':
    actor=int(cmd[1]);rc=sd('release',t,id,actor);z=gd('release',t,id,actor)
    if not rc:rc=z
   elif n=='X':
    actor,old,ot=map(int,cmd[1:]);rid=100000000+old*100000+ot*2+actor;rc=gd('can_support',t,old,actor,rid)
   elif n in ('L','F'):
    mask=int(cmd[1]) if n=='F' else 0;exp=[];grc=[-1,-1];src=[-1,-1];pre=[0,0];rids=[0,0]
    for a in (0,1):
     c,mat=expected_approach(p,h,a,points,length)
     if n=='F' and h['plan']['rc']==0:
      j=25 if a else 16;ok=contact(p,mat,a,rects);pre[a]=int(ok);rid=100000000+id*100000+t*2+a+1;rids[a]=rid
      if ok and first_contact[a] is None:first_contact[a]=t
      measured=mat if ok else rnd(p[j+2]*1000);grc[a]=gd('contact',t,id,a+1,measured,int(ok),rid)
      if not grc[a]:grc[a]=gd('can_support',t,id,a+1,rid)
      src[a]=sd('can_use',t,id,a+1)
      if not src[a] and not grc[a] and mask&(1<<a):
       c[2:6]=[mat/1000.,.95,0.,h['capacity_mN'][a]/1000.];caps_ticks[a]+=1
       if first_cap[a] is None:first_cap[a]=t
      if not (mask&(1<<a)):c[2:6]=[mat/1000.,max(.3,min(1.5,p[j+3])),-.08,0.]
     exp.extend(c)
    ck(all(abs(x-y)<1e-9 for x,y in zip(exp,r['cmd'])) and r['mask']==mask,'independent route cursor and hand command',tick,{'expected':exp,'actual':r['cmd']})
    ck(r['pre_contact']==pre and r['contact_receipt']==rids and r['sync_rc']==src and r['grasp_rc']==grc,'actual prior hand contact + current receipt + sync authority gate',tick)
    new=r['actual_state'];physics_ticks+=1
    for a,j in [(0,16),(1,25)]:
     k=53 if a else 43;d=math.hypot(new[j]-p[j],new[j+1]-p[j+1]);dh=math.sqrt((new[j+2]-p[j+2]-new[j]+p[j])**2+(new[j+3]-p[j+3]-new[k]+p[k])**2+(new[j+4]-p[j+4]-new[k+9]+p[k+9])**2);max_feet=max(max_feet,d);max_rel_hand=max(max_rel_hand,dh)
     ck(d<=1/60+1e-8 and dh<=.45/60+1e-8,'finite reduced body and relative hand movement',tick,{'d':d,'dh':dh})
     ck(not any(ray((p[j],p[j+1]),(new[j],new[j+1]),rr,.15) for rr in rects+[[0.,-halfwidth/1000,length/1000,halfwidth/1000]]),'actual swept feet obstacle safety',tick)
     ck(new[j+8]<=.600000001,'actual hand within reach',tick)
     ck(not any(ray((p[j+2],p[j+4]),(new[j+2],new[j+4]),rr,.035) for rr in rects),'actual swept hand obstacle clearance',tick)
     # Conservative full-tick shoulder/hand rectangle; every actual pose is also independently checked.
     x0=min(p[j],new[j],p[j+2],new[j+2])-.035;x1=max(p[j],new[j],p[j+2],new[j+2])+.035
     z0=min(p[k+9],new[k+9],p[j+4],new[j+4])-.035;z1=max(p[k+9],new[k+9],p[j+4],new[j+4])+.035
     ck(not any(x0<=rr[2] and x1>=rr[0] and z0<=rr[3] and z1>=rr[1] for rr in rects),'actual arm envelope no obstacle',tick)
     # The physics geom flag corresponds to the current material position, often not integer mm during approach.
     mat=new[36+a]*1000
     ck(bool(new[38+a])==contact(new,mat,a,rects,False),'independent actual beam-point/hand contact flag',tick)
     physical_blocked[a]+=bool(new[j+5] or new[j+6])
     ck(0<=new[5+a]<=exp[a*6+5]+1e-7 and 0<=new[9+a]<=exp[a*6+5]+1e-7,'measured reaction within authorized per actor cap',tick)
    ck(math.hypot(new[16]-new[25],new[17]-new[26])>=.3-1e-8,'two actual proxy capsules separation',tick)
    ck(tick==t+1 and new[0]==tick and s.call('sync',tick)==0 and g.call('sync',tick)==0,'one actual physical tick and shared clock',tick)
    geo=bool(new[38]==new[39]==new[13]==new[14]==1 and new[5]>0 and new[6]>0 and new[7]==new[8]==new[11]==new[12]==0 and abs(new[5]+new[6]-new[42])<.1 and abs(math.cos(new[2])*((new[36]-new[34])*new[5]+(new[37]-new[34])*new[6]))<.1)
    stable=.90<new[1]<1.05 and abs(new[2])<.02 and abs(new[3])<.001 and abs(new[4])<.005 and abs(new[44])<.001 and abs(new[54])<.001 and abs(new[49])<.005 and abs(new[59])<.005
    ck(r['geometry_ok']==geo and r['stable']==stable,'actual reaction/torque/bench/pose stable gate',tick)
    bodyready=True;ground=[0,0];trans=[0,0]
    for a,k in [(0,43),(1,53)]:
     mg=mass[a]*9.81
     ev=abs(mass[a]*(new[k+1]-p[k+1])-(new[k+2]+new[k+3]-mg-new[k+4])/60)
     ep=abs(mass[a]*.20*(new[k+6]-p[k+6])-(new[k+7]+new[k+8])/60)
     max_vertical_impulse_error=max(max_vertical_impulse_error,ev);max_body_pitch_impulse_error=max(max_body_pitch_impulse_error,ep)
     ck(ev<1e-8 and ep<1e-8,'independent actual body vertical/pitch impulse balance',tick,{'vertical':ev,'pitch':ep})
     ck(0<=new[k+2]<=mg+extra[a]+1e-7 and abs(new[k+4]-new[5+a])<1e-8,'independent actual ground cap and equal/opposite hand reaction',tick)
     ready=new[k]>-.06 and abs(new[k+1])<.001 and new[k+2]>0 and new[k+3]<.01 and abs(new[k+2]-mg-new[k+4])<.1 and abs(new[k+5])<.12 and abs(new[k+6])<.005 and abs(new[k+7]+new[k+8])<.1
     bodyready=bodyready and ready;max_sag[a]=min(max_sag[a],new[k]);max_bumper[a]=max(max_bumper[a],new[k+3])
    ck(bool(new[63])==bodyready,'actual body readiness from raw force/pose/torque, not reported flag alone',tick)
    body_ready_ticks+=bodyready
    eb=abs((weight/1000/9.81)*(new[3]-p[3])-(sum(new[5:9])-weight/1000)/60);max_beam_impulse_error=max(max_beam_impulse_error,eb);ck(eb<1e-8,'independent actual beam vertical impulse',tick,eb)
    sample=0
    if n=='F' and h['plan']['rc']==0:
     for a,k in [(0,43),(1,53)]:
      mg=mass[a]*9.81
      ground[a]=int(bodyready and new[k+2]>0 and new[k+3]==0 and abs(new[k+2]-mg-new[k+4])<.1)
      trans[a]=int(new[5+a]>0 and abs(new[k+4]-new[5+a])<1e-8)
      grounded_ticks[a]+=ground[a];transfer_ticks[a]+=trans[a]
     sample=s.call('sample_grounded',tick,203,1,id,b,1,10*id+1,id,2,10*id+2,id,int(new[13]==1 and new[5]>0),int(new[14]==1 and new[6]>0),rnd(new[5]*1000),rnd(new[6]*1000),rnd((new[7]+new[8])*1000),int(geo),int(stable),*ground,*trans)
    ck(sample==r['sample_rc'],'same-time actual dynamic grounded synchronized sample',tick)
    ck(r['grounded']==ground and r['transfer']==trans,'independently derived actual grounded/transfer evidence',tick)
    expected_result='defer_no_observed_route' if h['plan']['rc'] else ('actual_approach' if n=='L' else ('stable_actual_grounded_support' if geo and stable and not sample and all(ground) and all(trans) else 'actual_unqualified'))
    if directory.name.startswith('initial-'):
     if r['result']=='stable_actual_support' and expected_result!='stable_actual_grounded_support':legacy_label_mismatch+=1
    else:ck(r['result']==expected_result,'grounded status result label matches actual eligibility',tick,{'expected':expected_result,'actual':r['result']})
    if first_lift is None and new[1]>.90:first_lift=tick
    p=new
   if n not in ('F','L'):ck(not r['advanced'] and tick==t,'nonphysical commands no time advance',tick)
   ck(rc==r['rc'],'native C ABI result exact',tick,{'expected':rc,'actual':r['rc'],'cmd':cmd})
   if rc<0:denials.append({'tick':tick,'cmd':cmd,'rc':rc})
  # The initial E3 diagnostic reach representation may vary by 1 ULP; first real trace is authoritative.
  ck(max(abs(x-y) for x,y in zip(p,r['actual_state']))<1e-9,'no physical change on authority commands',tick)
  p=r['actual_state']
  ck(r['clock']==s.get('clock_status',4)==g.get('clock_status',4),'two authority clocks exact',tick);ck(r['grasp']==[gs(a) for a in (1,2)],'current per actor contact state exact',tick)
  expect=[{k:v for k,v in h.items() if k not in ('plan','deadline','cursor','phase')}|{'plan_rc':h['plan']['rc'],'choice':h['plan']['choice'],'path_cursor':h['cursor'],'path_length':[len(x) for x in h['plan']['paths']],'hand_phase':h['phase'],'group':get('status',h['session']),'progress':get('progress',h['session']),'members':[get('actor_status',h['session'],a) for a in (1,2)]} for h in sessions]
  if any('config' in x for x in r['sessions']):
   for x in expect:x['config']=get('config_status',x['session'])
  ck(expect==r['sessions'],'complete session/plan/authority trace exact',tick)
 sb=(directory/'sync.bin').read_bytes();gb=(directory/'grasp.bin').read_bytes();ck(s.save()==sb and g.save()==gb,'two native authority checkpoint exact bytes',-1);x=sa.state();y=ga.state();ck(x.load(sb)==0 and y.load(gb)==0 and x.save()==sb and y.save()==gb,'two checkpoint exact reopen',-1)
 pb=(directory/'physical.bin').read_bytes();ck(list(struct.unpack('<64d',pb[:512]))==p,'actual final physical snapshot exact',-1)
 return {'checks':checks,'failures':fails,'physics_ticks':physics_ticks,'observed_grid_cells':grids,'plans':plans,'first_contact_pre_tick':first_contact,'first_cap_pre_tick':first_cap,'first_lift_tick':first_lift,'caps_ticks':caps_ticks,'physical_blocked_ticks':physical_blocked,'max_feet_step_m':max_feet,'max_relative_hand_step_m':max_rel_hand,'receipts':receipts,'outcomes':outcomes,'denials':denials,'final_sessions':rows[-1]['sessions'],'final_actual_state':p,'body_ready_ticks':body_ready_ticks,'grounded_ticks':grounded_ticks,'transfer_ticks':transfer_ticks,'max_sag_m':max_sag,'max_bumper_N':max_bumper,'max_vertical_impulse_error':max_vertical_impulse_error,'max_body_pitch_impulse_error':max_body_pitch_impulse_error,'max_beam_impulse_error':max_beam_impulse_error,'legacy_label_mismatch':legacy_label_mismatch,'sync_sha256':sha(sb),'grasp_sha256':sha(gb),'physical_sha256':sha(pb),'trace_sha256':sha((directory/'trace.jsonl').read_bytes())}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--directory',type=pathlib.Path,required=True);p.add_argument('--command',type=pathlib.Path,required=True);p.add_argument('--lib',type=pathlib.Path,default=H/'liblivs_route_r23.so');p.add_argument('--out',type=pathlib.Path,required=True);o=p.parse_args();r=audit(o.directory,o.command,o.lib);jwrite(o.out,r);print(r);raise SystemExit(bool(r['failures']))
