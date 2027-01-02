"""Independent D native plan/perception, actual reduced-body contact, and authority audit.
No actual movement is initiated here; physical rows are measured by E3. Independent
geometry and bounded transitions are checked, not claimed a full dynamics reimplementation.
"""
import pathlib,json,math,argparse,struct
from verify_grasp import Grasp
from verify_carry import Carry,L
from verify_frontier_r24 import sha,jwrite
from plan_oracle import independently_choose,route_observed,ray_float as ray,rnd
H=pathlib.Path(__file__).resolve().parent;ORIGIN=5832819600
def expand(path):
 out=[]
 for line in path.read_text().splitlines():
  t=line.split()
  if not t or t[0][0]=='#':continue
  if t[0] in ('S','G','P','auth'):out.append(t)
  elif t[0]=='approach':out.extend([['L']]*int(t[1]))
  elif t[0] in ('support','carry'):out.extend([[('F' if t[0]=='support' else 'M'),t[1]]]*int(t[2]))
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
 d=mat/1000-p[34];return p[64]+p[34]+d*math.cos(p[2]),p[1]+d*math.sin(p[2])
def contact(p,mat,a,rects,require_reported=True):
 j=25 if a else 16;x,y=beam(p,mat);foot=p[j:j+2];hand=p[j+2:j+5];k=53 if a else 43;reach=math.sqrt((hand[0]-foot[0])**2+(hand[1]-(1.05+p[k]))**2+(hand[2]-(foot[1]+1.05*math.sin(p[k+5])))**2)
 return bool(abs(p[36+a]-mat/1000)<1e-12 and (not require_reported or p[38+a]==1) and math.hypot(hand[0]-x,hand[2]-p[65])<=.0200000001 and y-.015<=hand[1]<=y+.025 and reach<=.600000001 and not any(ray((hand[0],hand[2]),(hand[0],hand[2]),r,.035) for r in rects))
def expected_approach(p,s,a,points,length,legacy=False):
 j=25 if a else 16;mat=points[s['plan']['choice'][a]] if s['plan']['rc']==0 else (length if a else 0);x,z=p[j:j+2];c=[0.,0.,max(.55*length/1000,min(length/1000,x-p[64])) if a else min(.45*length/1000,max(0.,x-p[64])),.85,z,0.]
 if s['plan']['rc']!=0:return c,mat
 path=s['plan']['paths'][a];k=s['cursor'][a]
 while k<len(path) and math.hypot(x-path[k][0]/1000,z-path[k][1]/1000)<1e-6:k+=1
 s['cursor'][a]=k
 if k<len(path):
  dx=path[k][0]/1000-x;dz=path[k][1]/1000-z;d=math.hypot(dx,dz);v=min(1.,60*d);c[0]=v*dx/d;c[1]=v*dz/d;return c,mat
 c[2]=mat/1000.;bx,by=beam(p,mat)
 if not legacy:
  if s['phase'][a]==0 and p[j+3]>by-.03 and abs(p[j+4]-p[65])<p[41]+.036:s['phase'][a]=3
  if s['phase'][a]==3:
   c[3]=max(.3,min(1.5,p[j+3]));c[4]=p[65]-p[41]-.07
   if p[j+4]<p[65]-p[41]-.04:s['phase'][a]=4
   else:return c,mat
  if s['phase'][a]==4:
   c[3]=max(.3,by-.055);c[4]=p[65]-p[41]-.07
   if p[j+3]<by-.05:s['phase'][a]=0
   else:return c,mat
 if s['phase'][a]==0:
  c[3]=max(.3,by-.05);c[4]=p[65]-.08
  if math.hypot(math.hypot(p[j+2]-bx,p[j+4]-p[65]+.08),p[j+3]-c[3])<.005:s['phase'][a]=1
 if s['phase'][a]==1:
  c[3]=max(.3,by-.003);c[4]=p[65]
  if contact(p,mat,a,[]):s['phase'][a]=2
 if s['phase'][a]==2:c[3]=max(.3,by-.003);c[4]=p[65]
 return c,mat
def audit(directory,command,lib):
 cfg,start,points,rect_mm=fixture(directory/'fixture.txt');length,halfwidth,com,weight,ml,mr,el,er,kl,kr=cfg;mass=[ml/1000,mr/1000];extra=[el/1000,er/1000];rects=[[v/1000 for v in r] for r in rect_mm]
 rows=[json.loads(x) for x in (directory/'trace.jsonl').read_text().splitlines()];cmds=expand(command);assert len(rows)==len(cmds),(len(rows),len(cmds))
 sa=Carry(lib);s=sa.state();ga=Grasp(lib);g=ga.state();assert s.call('bind_clock',0,ORIGIN)==0  and g.call('bind_clock',0,ORIGIN)==0
 checks=0;fails=[];p=[0.]*92;p[1]=.72;p[15]=weight/1000*.72;p[34]=com/1000;p[35]=.72;p[36:38]=[0.,length/1000];p[40:43]=[length/1000,halfwidth/1000,weight/1000];p[63]=1
 for a,j in [(0,16),(1,25)]:
  x,z=[v/1000 for v in start[2*a:2*a+2]];p[j:j+5]=[x,z,x,.85,z];p[j+7]=math.hypot(x-(length/1000 if a else 0),z);p[j+8]=.2;k=53 if a else 43;p[k+2]=mass[a]*9.81;p[k+9]=z
 sessions=[];plans=[];outcomes=[];receipts=[];denials=[];caps_ticks=[0,0];first_contact=[None,None];first_cap=[None,None];physics_ticks=0;grids=0;max_feet=0.;max_rel_hand=0.;physical_blocked=[0,0];first_lift=None;max_vertical_impulse_error=0.;max_body_pitch_impulse_error=0.;max_beam_impulse_error=0.;body_ready_ticks=0;grounded_ticks=[0,0];transfer_ticks=[0,0];max_sag=[0.,0.];max_bumper=[0.,0.];legacy_label_mismatch=0;max_beam_horizontal_impulse_error=0.;max_ground_horizontal_impulse_error=0.;max_horizontal_force=[0.,0.];max_ground_horizontal=[0.,0.];route_checks=0;move_granted_ticks=0;current_route_checks=0
 def ck(v,n,t,detail=None):
  nonlocal checks
  checks+=1
  if not v:fails.append({'tick':t,'check':n,'detail':detail})
 def get(n,id,*args):
  try:return s.get(n,4 if n=='config_status' else 16 if n=='status' else 5 if n=='plan_status' else 12,203,id,*args)
  except AssertionError:return [0]*(4 if n=='config_status' else 16 if n=='status' else 5 if n=='plan_status' else 12)
 def pose_status(id):
  v=(L*6)();assert s.call('pose_status',203,id,v)==0;return list(v)
 def gs(a):
  try:return g.get('status',10,a)
  except AssertionError:return [0]*10
 def sd(n,t,id,actor,*a):return s.call(n,t,203,id,actor,id*10+actor,id,*a)
 def gd(n,t,id,actor,*a):return g.call(n,t,203,id,actor,id*10+actor,id,*a)
 for r,raw in zip(rows,cmds):
  t=s.get('clock_status',4)[1];tick=r['tick'];cmd=raw[5:] if raw[0]=='auth' else raw;n=cmd[0];rc=0
  if r['action']=='request':
   ck(not r['advanced'] and tick==t,'authority denial no advance',tick)
  else:
   ck(n==r['action'],'command alignment',tick,[n,r['action']]);h=sessions[-1] if sessions else None;id=h['session'] if h else None;b=h['baseline'] if h else None
   if n=='S':
    id,b,c1,c2,d,gx,gz=map(int,cmd[1:]);ck(s.call('configure',t,203,id,weight,100,30,rnd(p[64]*1000),rnd(p[65]*1000),gx,gz,20)==0,'immutable actual current-object start/goal config',tick);sessions.append({'session':id,'baseline':b,'baseline_set':False,'baseline_y':0.,'baseline_theta':0.,'capacity_mN':[c1,c2],'deadline':ORIGIN+24*d,'plan':{'rc':1,'choice':[-1,-1],'paths':[[],[]]},'planned':False,'cursor':[0,0],'phase':[0,0],'goal':[gx,gz],'rev':0,'route_obs':2,'target':[0,0],'ledger':{'total':0,'moving':0,'fresh':0,'streak':0,'max':0,'x':rnd(p[64]*1000),'z':rnd(p[65]*1000),'last':0}})
   elif n=='I':
    actor=int(cmd[1]);rc=sd('invite',t,id,actor,h['capacity_mN'][actor-1],h['deadline'])
   elif n=='K':
    actor,yes=map(int,cmd[1:]);rc=sd('consent',t,id,actor,yes)
    if rc==0 and not yes:h['ledger']['streak']=0
   elif n=='G':
    plan=independently_choose(com,weight,length,halfwidth,points,h['capacity_mN'],rect_mm,p);native=json.loads((directory/f'plan-{id}.json').read_text());grids+=2*plan['grid']['width']*plan['grid']['depth'];ck(plan==native,'independent raw local LOS cells + known-only BFS/path + rational equilibrium choice',tick,{'native_choice':native['choice'],'expected':plan['choice']});h['plan']=plan;h['planned']=True;rc=plan['rc'];plans.append({'session':id,'choice':plan['choice'],'rc':rc,'reaction_mN':plan['reaction_mN'],'path_length':[len(x) for x in plan['paths']],'status':plan['status'],'cost_mm':plan['cost_mm']})
    rc2,ix,re=ga.choose2(com,weight,points,h['capacity_mN'],plan['status'],plan['cost_mm']);ck((rc2,ix,re)==(rc,plan['choice'],plan['reaction_mN']) or (rc==1 and rc2==0 and points[ix[0]]>=points[ix[1]]),'frozen CPU candidate actual entry point',tick)
    if rc==0:
     for a in (1,2):ck(gd('bind',t,id,a,points[plan['choice'][a-1]],h['deadline'])==0,'actor/point grant binding',tick)
   elif n=='B':
    actor=int(cmd[1]);rc=-100
    if h['plan']['rc']==0 and contact(p,points[h['plan']['choice'][actor-1]],actor-1,rects):
     rc=sd('begin',t,id,actor,b,rnd(p[64]*1000),rnd(p[65]*1000))
     if rc==0 and not h['baseline_set']:h['baseline_set']=True;h['baseline_y']=p[1];h['baseline_theta']=p[2]
   elif n=='D':
    actor,rid=map(int,cmd[1:]);rc=sd('contribute',t,id,actor,b,rid)
    if not rc and not any(x['receipt']==rid for x in receipts):receipts.append({'tick':tick,'actor':actor,'session':id,'receipt':rid,'progress':get('status',id)[10:14]})
   elif n=='C':
    actor,rid=map(int,cmd[1:]);rc=-100
    if get('actor_status',id,actor)[10]:rc=s.call('commit',t,203,id,b,rid)
    if not rc and not any(x['receipt']==rid for x in outcomes):outcomes.append({'tick':tick,'session':id,'receipt':rid,'progress':get('status',id)[10:14],'actual_state':p[:]})
   elif n=='R':
    actor=int(cmd[1]);rc=sd('release',t,id,actor);z=gd('release',t,id,actor)
    if not rc:rc=z
    if not rc and not get('status',id)[6]:h['ledger']['streak']=0
   elif n=='X':
    actor,old,ot=map(int,cmd[1:]);rid=100000000+old*100000+ot*2+actor;rc=gd('can_support',t,old,actor,rid)
   elif n=='P':
    rev,tx,tz=map(int,cmd[1:]);obs=route_observed(length,halfwidth,rect_mm,p,tx,tz);route_checks+=1;ck(obs==r['observed_route'] and ('requested_target' not in r or (r['requested_target']==[tx,tz] and r['requested_revision']==rev)),'independent actual local swept footprint observation',tick);rc=s.call('plan',t,203,id,b,rev,obs,tx,tz)
    if not rc:
     if rev!=h['rev']:h['ledger']['fresh']=0;h['ledger']['streak']=0
     h['rev']=rev;h['route_obs']=obs;h['target']=[tx,tz]
   elif n in ('L','F','M'):
    mask=int(cmd[1]) if n in ('F','M') else 0;exp=[];grc=[-1,-1];src=[-1,-1];move=[-1,-1];pre=[0,0];rids=[0,0]
    for a in (0,1):
     c,mat=expected_approach(p,h,a,points,length,directory.name.startswith('initial-'))
     if n in ('F','M') and h['plan']['rc']==0:
      j=25 if a else 16;ok=contact(p,mat,a,rects);pre[a]=int(ok);rid=100000000+id*100000+t*2+a+1;rids[a]=rid
      if ok and first_contact[a] is None:first_contact[a]=t
      measured=mat if ok else rnd((p[j+2]-p[64])*1000);grc[a]=gd('contact',t,id,a+1,measured,int(ok),rid)
      if not grc[a]:grc[a]=gd('can_support',t,id,a+1,rid)
      src[a]=sd('can_support',t,id,a+1);move[a]=sd('can_use',t,id,a+1,h['rev'])
      if not src[a] and not grc[a] and mask&(1<<a):
       c[2:6]=[mat/1000.,.95,p[65],h['capacity_mN'][a]/1000.];caps_ticks[a]+=1
       if first_cap[a] is None:first_cap[a]=t
      if not (mask&(1<<a)):c[2:6]=[mat/1000.,max(.3,min(1.5,p[j+3])),p[65]-.08,0.]
     exp.extend(c)
    exp.extend([0.,0.,0.,0.])
    if n=='M' and mask==3 and move==[0,0] and exp[5]>0 and exp[11]>0:
     obs=route_observed(length,halfwidth,rect_mm,p,*h['target']);current_route_checks+=1
     if obs==0:
      move_granted_ticks+=1;dx=h['target'][0]/1000-p[64];dz=h['target'][1]/1000-p[65];vx=max(-.15,min(.15,1.8*dx));vz=max(-.15,min(.15,1.8*dz));lx=max(-.015,min(.015,.04*(vx-p[66])));lz=max(-.015,min(.015,.04*(vz-p[67])))
      for a,j in [(0,16),(1,25)]:
       k=6*a;m=points[h['plan']['choice'][a]];exp[12+a]=lx;exp[14+a]=40. if a else 20.;exp[k+4]=p[65]+lz;gx=p[64]+m/1000.;gz=p[65]-((halfwidth+310+49)//50)*.05;exp[k]=max(-.30,min(.30,vx+5*(gx-p[j])));exp[k+1]=max(-.30,min(.30,vz+5*(gz-p[j+1])))
    ck(all(abs(x-y)<1e-9 for x,y in zip(exp,r['cmd'])) and len(exp)==len(r['cmd']) and r['mask']==mask,'independent route cursor and actual velocity feedback hand/body command',tick,{'expected':exp,'actual':r['cmd']})
    ck(r['pre_contact']==pre and r['contact_receipt']==rids and r['sync_rc']==src and r['grasp_rc']==grc and r['move_rc']==move and r['observed_route']==h['route_obs'],'actual prior hand contact + current receipt + sync authority gate',tick)
    new=r['actual_state'];physics_ticks+=1
    for a,j in [(0,16),(1,25)]:
     k=53 if a else 43;d=math.hypot(new[j]-p[j],new[j+1]-p[j+1]);dh=math.sqrt((new[j+2]-p[j+2]-new[j]+p[j])**2+(new[j+3]-p[j+3]-new[k]+p[k])**2+(new[j+4]-p[j+4]-new[k+9]+p[k+9])**2);max_feet=max(max_feet,d);max_rel_hand=max(max_rel_hand,dh)
     ck(d<=1/60+1e-8 and dh<=.45/60+1e-8,'finite reduced body and relative hand movement',tick,{'d':d,'dh':dh})
     ck(not any(ray((p[j],p[j+1]),(new[j],new[j+1]),rr,.15) for rr in rects),'actual swept feet obstacle safety',tick)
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
    left=min(p[64],new[64]);right=max(p[64],new[64])+length/1000;low=min(p[65],new[65])-halfwidth/1000;high=max(p[65],new[65])+halfwidth/1000
    ck(not any(left<=rr[2] and right>=rr[0] and low<=rr[3] and high>=rr[1] for rr in rects),'actual measured swept translated beam footprint obstacle clearance',tick)
    for j in (16,25):ck(not ray((p[j]-p[64],p[j+1]-p[65]),(new[j]-new[64],new[j+1]-new[65]),[0.,-halfwidth/1000,length/1000,halfwidth/1000],.15),'actual relative swept feet/beam clearance',tick)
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
    traction=True
    for a,k in [(0,43),(1,53)]:
     hf=math.hypot(new[68+2*a],new[69+2*a]);gf=math.hypot(new[72+2*a],new[73+2*a]);max_horizontal_force[a]=max(max_horizontal_force[a],hf);max_ground_horizontal[a]=max(max_ground_horizontal[a],gf)
     ck(hf<=min(exp[14+a],.6*new[5+a])+1e-7,'actual horizontal hand force bounded by cap and actual vertical load',tick)
     gh=[abs(mass[a]*(new[78+2*a+j]-p[78+2*a+j])-(new[72+2*a+j]-new[68+2*a+j])/60) for j in (0,1)];max_ground_horizontal_impulse_error=max(max_ground_horizontal_impulse_error,*gh);ck(max(gh)<1e-8,'actual kinematic-ground horizontal impulse ledger',tick,gh)
     traction=traction and gf<=.6*new[k+2]
    bh=[abs((weight/1000/9.81)*(new[66+j]-p[66+j])-(new[68+j]+new[70+j]+new[76+j])/60) for j in (0,1)];max_beam_horizontal_impulse_error=max(max_beam_horizontal_impulse_error,*bh);ck(max(bh)<1e-8,'actual beam horizontal impulse incl obstacle/bench drag',tick,bh)
    movingready=bodyready and traction and not new[21] and not new[30] and new[38] and new[39] and new[5]>0 and new[6]>0 and new[7]+new[8]<.01 and new[86]==0
    ck(bool(new[91])==bool(movingready),'actual moving body readiness incl ground traction/contact/foot and beam block',tick)
    ck(abs(new[90]-math.hypot(new[64],new[65]))<1e-9 and abs(new[87]-.5*(weight/1000/9.81)*(new[66]**2+new[67]**2))<1e-9,'actual displacement and horizontal KE independently checked',tick)
    body_ready_ticks+=bodyready
    eb=abs((weight/1000/9.81)*(new[3]-p[3])-(sum(new[5:9])-weight/1000)/60);max_beam_impulse_error=max(max_beam_impulse_error,eb);ck(eb<1e-8,'independent actual beam vertical impulse',tick,eb)
    swept=new[86]==0 and new[21]==0 and new[30]==0;settled=stable and math.hypot(new[66],new[67])<.002
    ck(r['swept_clear']==swept and r['settled']==settled,'actual sweep and measured destination settle gate',tick)
    sample=0
    if n in ('F','M') and h['plan']['rc']==0:
     for a,k in [(0,43),(1,53)]:
      mg=mass[a]*9.81
      ground[a]=int((bodyready if directory.name.startswith('initial-') else movingready) and new[k+2]>0 and new[k+3]==0 and abs(new[k+2]-mg-new[k+4])<.1)
      trans[a]=int(new[5+a]>0 and abs(new[k+4]-new[5+a])<1e-8)
      grounded_ticks[a]+=ground[a];transfer_ticks[a]+=trans[a]
     sample=s.call('sample',tick,203,id,b,h['rev'],1,10*id+1,id,2,10*id+2,id,int(new[13]==1 and new[5]>0),int(new[14]==1 and new[6]>0),rnd(new[5]*1000),rnd(new[6]*1000),rnd((new[7]+new[8])*1000),int(geo),int(stable),*ground,*trans,int(swept),int(settled),rnd(new[64]*1000),rnd(new[65]*1000))
    ck(sample==r['sample_rc'],'same-time actual dynamic grounded synchronized sample',tick)
    l=h['ledger']
    if n in ('F','M') and h['plan']['rc']==0 and sample==0:
     qx,qz=rnd(new[64]*1000),rnd(new[65]*1000);moved=(l['x'],l['z'])!=(qx,qz)
     force=[rnd(new[5]*1000),rnd(new[6]*1000)]
     qualifies=h['route_obs']==0 and new[13]==new[14]==1 and all(0<force[a]<=h['capacity_mN'][a] for a in (0,1)) and weight-100<=sum(force)<=weight+100 and rnd((new[7]+new[8])*1000)==0 and geo and stable and all(ground) and all(trans) and swept
     if qualifies:
      l['total']+=1;l['moving']+=moved;l['fresh']+=moved
      if moved:ck(n=='M' and exp[14]>0 and exp[15]>0 and move==[0,0],'moving credit only actual both current horizontal cap and route grant',tick)
     elif moved:l['fresh']=0
     if l['last'] and tick!=l['last']+1:l['streak']=0
     startx,startz,_,_,gx,gz=pose_status(id);at=(qx-gx)**2+(qz-gz)**2<=400 and (qx-startx)**2+(qz-startz)**2>400
     l['streak']=l['streak']+1 if qualifies and settled and at and l['fresh'] else 0;l['max']=max(l['max'],l['streak']);l['x']=qx;l['z']=qz;l['last']=tick
    elif tick>l['last']+1 and not get('status',id)[6]:l['streak']=0
    ck(get('status',id)[10:14]==[l['total'],l['moving'],l['streak'],l['max']],'independent exact integer move/settle ledger and fresh revision',tick)
    ck(pose_status(id)[2:4]==[l['x'],l['z']],'independently recorded actual carry position',tick)
    ck(r['grounded']==ground and r['transfer']==trans,'independently derived actual grounded/transfer evidence',tick)
    expected_result='defer_no_observed_route' if h['plan']['rc'] else ('actual_approach' if n=='L' else ('actual_grounded_support' if geo and stable and not sample and all(ground) and all(trans) else 'actual_unqualified'))
    if False:pass
    else:ck(r['result']==expected_result,'grounded status result label matches actual eligibility',tick,{'expected':expected_result,'actual':r['result']})
    if first_lift is None and new[1]>.90:first_lift=tick
    p=new
   if n not in ('F','L','M'):ck(not r['advanced'] and tick==t,'nonphysical commands no time advance',tick)
   ck(rc==r['rc'],'native C ABI result exact',tick,{'expected':rc,'actual':r['rc'],'cmd':cmd})
   if rc<0:denials.append({'tick':tick,'cmd':cmd,'rc':rc})
  # The initial E3 diagnostic reach representation may vary by 1 ULP; first real trace is authoritative.
  ck(max(abs(x-y) for x,y in zip(p,r['actual_state']))<1e-9,'no physical change on authority commands',tick)
  p=r['actual_state']
  ck(r['clock']==s.get('clock_status',4)==g.get('clock_status',4),'two authority clocks exact',tick);ck(r['grasp']==[gs(a) for a in (1,2)],'current per actor contact state exact',tick)
  expect=[{k:v for k,v in h.items() if k not in ('plan','deadline','cursor','phase','goal','rev','route_obs','target','ledger')}|{'plan_rc':h['plan']['rc'],'choice':h['plan']['choice'],'path_cursor':h['cursor'],'path_length':[len(x) for x in h['plan']['paths']],'hand_phase':h['phase'],'group':get('status',h['session']),'pose':pose_status(h['session']),'route':get('plan_status',h['session']),'members':[get('actor_status',h['session'],a) for a in (1,2)]} for h in sessions]
  if any('config' in x for x in r['sessions']):
   for x in expect:x['config']=get('config_status',x['session'])
  ck(expect==r['sessions'],'complete session/plan/authority trace exact',tick)
 sb=(directory/'sync.bin').read_bytes();gb=(directory/'grasp.bin').read_bytes();ck(s.save()==sb and g.save()==gb,'two native authority checkpoint exact bytes',-1);x=sa.state();y=ga.state();ck(x.load(sb)==0 and y.load(gb)==0 and x.save()==sb and y.save()==gb,'two checkpoint exact reopen',-1)
 pb=(directory/'physical.bin').read_bytes();ck(list(struct.unpack('<92d',pb[:736]))==p,'actual final physical snapshot exact',-1)
 return {'checks':checks,'failures':fails,'physics_ticks':physics_ticks,'observed_grid_cells':grids,'plans':plans,'first_contact_pre_tick':first_contact,'first_cap_pre_tick':first_cap,'first_lift_tick':first_lift,'caps_ticks':caps_ticks,'physical_blocked_ticks':physical_blocked,'max_feet_step_m':max_feet,'max_relative_hand_step_m':max_rel_hand,'receipts':receipts,'outcomes':outcomes,'denials':denials,'final_sessions':rows[-1]['sessions'],'final_actual_state':p,'body_ready_ticks':body_ready_ticks,'grounded_ticks':grounded_ticks,'transfer_ticks':transfer_ticks,'max_sag_m':max_sag,'max_bumper_N':max_bumper,'max_vertical_impulse_error':max_vertical_impulse_error,'max_body_pitch_impulse_error':max_body_pitch_impulse_error,'max_beam_impulse_error':max_beam_impulse_error,'legacy_label_mismatch':legacy_label_mismatch,'max_beam_horizontal_impulse_error':max_beam_horizontal_impulse_error,'max_ground_horizontal_impulse_error':max_ground_horizontal_impulse_error,'max_horizontal_force':max_horizontal_force,'max_ground_horizontal':max_ground_horizontal,'route_observation_checks':route_checks,'current_route_checks':current_route_checks,'motion_feedback_ticks':move_granted_ticks,'sync_sha256':sha(sb),'grasp_sha256':sha(gb),'physical_sha256':sha(pb),'trace_sha256':sha((directory/'trace.jsonl').read_bytes())}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--directory',type=pathlib.Path,required=True);p.add_argument('--command',type=pathlib.Path,required=True);p.add_argument('--lib',type=pathlib.Path,default=H/'liblivs_route_r24.so');p.add_argument('--out',type=pathlib.Path,required=True);o=p.parse_args();r=audit(o.directory,o.command,o.lib);jwrite(o.out,r);print(r);raise SystemExit(bool(r['failures']))
