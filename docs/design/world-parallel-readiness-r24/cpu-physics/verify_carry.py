from explore import *
import csv,json,struct,hashlib,os
out=P.Path(os.getenv('R24_OUTPUT',str(p/'results')));out.mkdir(parents=True,exist_ok=True)
cases={
 'x':(normal,(.2,1.2),(60,100),-.45,(),(.4,0),'normal'),
 'z':(normal,(.2,1.2),(60,100),-.45,(),(0,.25),'normal'),
 'diagonal':(normal,(.2,1.2),(60,100),-.45,(),(.3,.15),'normal'),
 'blocked':(normal,(.2,1.2),(60,100),-.45,((1.60,-.08,1.70,.08),),(.4,0),'blocked'),
 'weak':((*normal[:6],20,*normal[7:]),(.2,1.2),(60,100),-.45,(),(.4,0),'weak'),
 'no-horizontal-cap':(normal,(.2,1.2),(60,100),-.45,(),(.4,0),'zero'),
 'withdraw':(normal,(.2,1.2),(60,100),-.45,(),(.4,0),'withdraw'),
 'replan':(normal,(.2,1.2),(60,100),-.45,(),(.4,0),'replan'),
 'short':((.85,.06,.42,90,55,70,80,120,12000,18000),(.10,.70),(60,90),-.40,(),(.22,.12),'normal'),
}
N=1800
checks=[];summ={}
def ck(name,ok,d):checks.append(dict(check=name,passed=bool(ok),detail=d))
def command(case,t,a):
 cfg,xs,caps,stance,rects,goal,kind=case
 # Request pauses at an explicit observation boundary and then redirects.
 if kind=='replan' and t>=1100:goal=(.16,0) if t<1320 else (.16,.20)
 c=cmd(t,a,goal,xs,caps,stance,width=cfg[1])
 if kind=='zero':c[14:16]=[0,0]
 if kind=='withdraw' and t>=1100:
  c[0:2]=[0,0];c[6:8]=[0,0];c[5]=0;c[14]=0;c[15]=0;c[12:14]=[0,0];c[3]=.67;c[9]=.67;c[4]=c[10]=a[65]-.08
 return c
def maxabs(vals):return max(map(abs,vals),default=0.)
for name,case in cases.items():
 cfg,xs,caps,stance,rects,goal,kind=case
 h=create(cfg,rects);assert h;commands=[]
 for t in range(N):
  c=command(case,t,st(h));commands.append(c);adv(h,c,32)
 l.livs_r24_destroy(h);traces={}
 for n in (16,32,64,128):
  h=create(cfg,rects);assert h;prev=initial=st(h);rows=[];cuts={};m=cfg[3]/9.81
  errors={x:0. for x in ('beam_x','beam_z','beam_y','body_v','body_pitch','ground_x','ground_z','energy_h','vertical_action_reaction')};capfail=reachfail=collisionfail=readinessfail=0
  max_ground=0;max_f=0;max_speed=0
  for t,c in enumerate(commands):
   a=adv(h,c,n);rows.append(a)
   err=lambda k,v:errors.__setitem__(k,max(errors[k],abs(v)))
   err('beam_x',m*(a[66]-prev[66])*60-(a[68]+a[70]+a[76]))
   err('beam_z',m*(a[67]-prev[67])*60-(a[69]+a[71]+a[77]))
   err('beam_y',m*(a[3]-prev[3])*60-(sum(a[5:9])-cfg[3]))
   err('energy_h',a[87]-.5*m*(a[66]**2+a[67]**2))
   for i,j in enumerate((43,53)):
    M=cfg[4+i];mg=M*9.81;leg,bumper,hand=a[j+2:j+5];tau,hm=a[j+7:j+9]
    err('body_v',M*(a[j+1]-prev[j+1])*60-(leg+bumper-mg-hand))
    err('body_pitch',M*.2*(a[j+6]-prev[j+6])*60-(tau+hm))
    err('vertical_action_reaction',hand-a[5+i])
    err('ground_x',M*(a[78+2*i]-prev[78+2*i])*60+a[68+2*i]-a[72+2*i])
    err('ground_z',M*(a[79+2*i]-prev[79+2*i])*60+a[69+2*i]-a[73+2*i])
    f=math.hypot(*a[68+2*i:70+2*i]);gr=math.hypot(*a[72+2*i:74+2*i]);max_ground=max(max_ground,gr);max_f=max(max_f,f)
    capfail+=f>min(.6*a[5+i],c[14+i])+1e-7 or hand<0 or hand>c[i*6+5]+1e-8
    k=(16,25)[i];reachfail+=a[k+8]>.60+1e-8
   for rx0,rz0,rx1,rz1 in rects:
    collisionfail+=a[64]<rx1 and a[64]+a[40]>rx0 and a[65]-a[41]<rz1 and a[65]+a[41]>rz0
   rd=a[63] and a[38] and a[39] and a[5]>0 and a[6]>0 and a[7]+a[8]<.01 and a[86]==0 and a[21]==0 and a[30]==0 and math.hypot(*a[72:74])<=.6*a[45] and math.hypot(*a[74:76])<=.6*a[55]
   readinessfail+=bool(rd)!=bool(a[91]);max_speed=max(max_speed,math.hypot(a[66],a[67]))
   if t+1 in (360,1020,1080,1100,1200,1320,1799):cuts[t+1]=save(h)
   prev=a
  if n==32:
   for k,b in cuts.items():
    q=ld(b);assert q;ck(f'{name}/save/{k}',save(q)==b,k);diff=0
    for t in range(k,N):diff+=struct.pack('92d',*adv(q,commands[t],n))!=struct.pack('92d',*rows[t])
    ck(f'{name}/restore/{k}',diff==0,diff);l.livs_r24_destroy(q);(out/f'{name}-cut{k}.bin').write_bytes(b)
   with (out/f'{name}.csv').open('w') as f:
    w=csv.writer(f,lineterminator='\n');w.writerow([f'cmd{i}' for i in range(16)]+[f'a{i}' for i in range(92)]);w.writerow([*commands[0],*initial]);w.writerows([*c,*a]for c,a in zip(commands,rows))
  l.livs_r24_destroy(h);traces[n]=rows
  for k,v in errors.items():ck(f'{name}/{n}/{k}',v<1e-7,v)
  for k,v in [('force_cap',capfail),('reach',reachfail),('obstacle_overlap',collisionfail),('ready_rule',readinessfail)]:ck(f'{name}/{n}/{k}',v==0,v)
  fin=rows[-1];dest=(.16,.20) if kind=='replan' else goal;err=math.hypot(fin[64]-dest[0],fin[65]-dest[1]);settled=all(math.hypot(a[66],a[67])<.001 and a[91] and math.hypot(a[64]-dest[0],a[65]-dest[1])<.005 for a in rows[-30:]);qual=sum(bool(a[91]) and math.hypot(a[66],a[67])>.001 for a in rows);blocked=sum(a[86]>0 for a in rows)
  if kind=='normal' or kind=='replan':ck(f'{name}/{n}/arrival',settled,[err,qual]);ck(f'{name}/{n}/actual_effort',max_f>1 and qual>0,[max_f,qual])
  elif kind=='blocked':ck(f'{name}/{n}/blocked',not settled and blocked>0 and fin[64]<.20,[fin[64],blocked])
  elif kind=='zero':ck(f'{name}/{n}/no_force_no_motion',max(a[90] for a in rows)<1e-9 and max_f==0,[fin[90],max_f])
  elif kind=='weak':ck(f'{name}/{n}/weak_no_qualification',qual==0,[qual,fin[46],fin[90]])
  elif kind=='withdraw':ck(f'{name}/{n}/withdraw_no_settled',not settled and all(a[5]==0 and a[68]==0 and a[69]==0 for a in rows[1100:]),[err,qual,fin[90]])
  summ.setdefault(name,{})[str(n)]=dict(final=list(fin),error_m=err,settled=settled,qualified_moving_ticks=qual,blocked_ticks=blocked,max_force_N=max_f,max_ground_N=max_ground,max_speed_m_s=max_speed,errors=errors)
 for n in (16,32,64):
  a,b=traces[n],traces[128];d=max(math.hypot(x[64]-y[64],x[65]-y[65])for x,y in zip(a,b))
  summ[name].setdefault('vs128',{})[str(n)]=d
  if n==32:ck(f'{name}/32_vs128_displacement',d<.025,d)
 print(name,'done',summ[name]['32']['error_m'],summ[name]['32']['settled'],summ[name]['32']['qualified_moving_ticks'],flush=True)
res=dict(scope='two-body translated rectangular beam, vertical and pitch bodies, acceleration-limited prescribed foot translation while lifted, finite horizontal hand traction and external contact impulse; no dynamic foot gait/yaw/anatomy',profiles=summ,cases=len(cases)*4,ticks=len(cases)*4*N,checks=checks,passed=sum(x['passed']for x in checks),failed=sum(not x['passed'] for x in checks),save_cuts=len(cases)*7)
(out/'CARRY-RESULT.json').write_text(json.dumps(res,indent=2,allow_nan=False)+'\n');print(res['passed'],res['failed']);print([x for x in checks if not x['passed']])
