from explore import *
import os,csv,json,struct
out=P.Path(os.getenv('R26_OUTPUT',str(p/'results')));out.mkdir(parents=True,exist_ok=True)
cases={
 'normal-x':(normal,(.2,1.2),(60,100),-.45,(.4,0),'normal'),
 'normal-z':(normal,(.2,1.2),(60,100),-.45,(0,.25),'normal'),
 'diagonal':(normal,(.2,1.2),(60,100),-.45,(.3,.15),'normal'),
 'weak-support':((*normal[:6],20,*normal[7:]),(.2,1.2),(60,100),-.45,(.4,0),'weak'),
 'no-brake-cap':(normal,(.2,1.2),(60,100),-.45,(.4,0),'no-brake'),
 'premature-lower':(normal,(.2,1.2),(60,100),-.45,(.4,0),'early'),
 'one-withdrawn':(normal,(.2,1.2),(60,100),-.45,(.4,0),'withdraw'),
 'short':((.85,.06,.42,90,55,70,80,120,12000,18000),(.10,.70),(60,90),-.40,(.22,.12),'normal'),
}
N=2100;checks=[];summary={}
def ck(name,ok,detail=None):checks.append(dict(check=name,passed=bool(ok),detail=detail))
def command(case,t,a):
 cfg,xs,caps,stance,goal,kind=case
 if t<1120:return cmd(t,a,goal,xs,caps,stance,width=cfg[1])
 if t<1250:
  c=protective(t,a,xs,caps,stance,mode=3 if kind=='early' else 2,enabled=kind!='no-brake')
 elif t<1600 or kind in ('no-brake','withdraw'):
  c=protective(t,a,xs,caps,stance,mode=3,enabled=kind!='no-brake')
 elif kind=='weak':
  c=cmd(t,a,goal,xs,caps,stance,width=cfg[1])
 else:
  # same physical object and new control from current state; direct E3 commands do not constitute D authorization.
  c=cmd(t,a,goal,xs,caps,stance,width=cfg[1])
 if kind=='withdraw':
  c[5]=0;c[14]=0;c[3]=.67;c[4]=a[65]-.08
 return c
for name,case in cases.items():
 cfg,xs,caps,stance,goal,kind=case;h=create(cfg);assert h;cmds=[]
 for t in range(N):
  c=command(case,t,st(h));cmds.append(c);adv(h,c)
 l.livs_r26_destroy(h);traces={}
 for n in (16,32,64,128):
  h=create(cfg);assert h;prev=ini=st(h);rows=[];cuts={};m=cfg[3]/9.81
  errors={k:0. for k in ('horizontal_x','horizontal_z','beam_vertical','body_vertical','body_pitch','ground_x','ground_z','action_reaction','work','ke_delta')}
  bad={k:0 for k in ('force_caps','mode','protect_work','no_propulsion','predict','lower_before_stop','reach')}
  def err(k,v):errors[k]=max(errors[k],abs(v))
  for t,c in enumerate(cmds):
   a=adv(h,c,n);rows.append(a)
   err('horizontal_x',m*(a[66]-prev[66])*60-a[68]-a[70]-a[76]);err('horizontal_z',m*(a[67]-prev[67])*60-a[69]-a[71]-a[77]);err('beam_vertical',m*(a[3]-prev[3])*60-sum(a[5:9])+cfg[3])
   err('work',a[99]-a[96]-a[97]-a[98]);err('ke_delta',.5*m*(a[66]**2+a[67]**2-prev[66]**2-prev[67]**2)-a[99])
   bad['mode']+=a[92]!=c[16] or not(0<=a[93]<=1 and 0<=a[100]<=1 and 0<=a[104]<=1)
   predR=cfg[3]*(cfg[2]-c[2])/(c[8]-c[2]);bad['predict']+=abs(a[94]-(cfg[3]-predR))>1e-8 or abs(a[95]-predR)>1e-8
   if c[16] in (2,3):bad['protect_work']+=max(a[96],a[97],a[98],a[99])>1e-8;bad['no_propulsion']+=a[93]!=0
   if c[16]==0:bad['no_propulsion']+=max(abs(a[68]),abs(a[69]),abs(a[70]),abs(a[71]),a[93])>1e-8
   if c[16]==1 and (a[94]>cfg[6] or a[95]>cfg[7]):bad['no_propulsion']+=max(abs(a[68]),abs(a[69]),abs(a[70]),abs(a[71]),a[93])>1e-8
   # For early lower while moving, no commanded descent; use near-steady normal case with both contacts to test observed vertical descent not starting before horizontal brake.
   if kind in ('early','no-brake') and c[16]==3 and math.hypot(a[66],a[67])>.0025 and a[100]>.99:bad['lower_before_stop']+=a[1]<prev[1]-.0001
   for i,j in enumerate((43,53)):
    M=cfg[4+i];mg=M*9.81
    err('body_vertical',M*(a[j+1]-prev[j+1])*60-a[j+2]-a[j+3]+mg+a[j+4]);err('body_pitch',M*.2*(a[j+6]-prev[j+6])*60-a[j+7]-a[j+8]);err('ground_x',M*(a[78+2*i]-prev[78+2*i])*60+a[68+2*i]-a[72+2*i]);err('ground_z',M*(a[79+2*i]-prev[79+2*i])*60+a[69+2*i]-a[73+2*i]);err('action_reaction',a[j+4]-a[5+i])
    bad['force_caps']+=not(0<=a[5+i]<=c[5+i*6]+1e-8 and math.hypot(*a[68+2*i:70+2*i])<=min(.6*a[5+i],c[14+i])+1e-7)
    bad['reach']+=a[(16,25)[i]+8]>.60+1e-8
   if t+1 in (600,1020,1120,1125,1250,1399,1600,2099):cuts[t+1]=save(h)
   prev=a
  if n==32:
   for k,b in cuts.items():
    q=ld(b);assert q;ck(f'{name}/save/{k}',save(q)==b,k);diff=0
    for t in range(k,N):diff+=struct.pack('136d',*adv(q,cmds[t],n))!=struct.pack('136d',*rows[t])
    ck(f'{name}/restore/{k}',diff==0,diff);l.livs_r26_destroy(q);(out/f'{name}-cut{k}.bin').write_bytes(b)
   with (out/f'{name}.csv').open('w') as f:
    w=csv.writer(f,lineterminator='\n');w.writerow([f'cmd{i}' for i in range(17)]+[f'a{i}' for i in range(136)]);w.writerow([*cmds[0],*ini]);w.writerows([*c,*a] for c,a in zip(cmds,rows))
  l.livs_r26_destroy(h);traces[n]=rows
  for k,v in errors.items():ck(f'{name}/{n}/{k}',v<1e-7,v)
  for k,v in bad.items():ck(f'{name}/{n}/{k}',v==0,v)
  start=rows[1119];stop=rows[1249];low=rows[1599];fin=rows[-1]
  stopdist=math.hypot(stop[64]-start[64],stop[65]-start[65]);maxvy=max(a[102] for a in rows[1120:1600] if a[92]==3);maxbench=max(a[7]+a[8] for a in rows[1120:1600]);protectwork=sum(a[96]+a[97] for a in rows[1120:1600]);active=sum(a[93] for a in rows);befspeed=math.hypot(start[66],start[67]);stopspeed=math.hypot(stop[66],stop[67]);settled=bool(low[101]);arrived=math.dist(fin[64:66],goal)<.005 and math.hypot(fin[66],fin[67])<.001 and bool(fin[91])
  if kind=='normal' or kind=='early':
   ck(f'{name}/{n}/actual-brake',befspeed>.02 and stopspeed<.001 and stopdist<.04 and protectwork<0,[befspeed,stopspeed,stopdist,protectwork])
   ck(f'{name}/{n}/controlled-lower',settled and maxvy<.15 and maxbench<cfg[3]+120,[settled,maxvy,maxbench])
   ck(f'{name}/{n}/renewed-physical-arrival',arrived,[fin[64:68],goal])
  elif kind=='weak':ck(f'{name}/{n}/pre-support-gate',active==0 and max(a[90] for a in rows)<1e-8,[active,fin[90]])
  elif kind=='no-brake':ck(f'{name}/{n}/cannot-claim-brake-or-lower',not settled and stopspeed>.02 and stopdist>.1 and protectwork==0,[settled,stopspeed,stopdist,protectwork])
  elif kind=='withdraw':
   ck(f'{name}/{n}/no-withdrawn-effort',all(a[5]==0 and a[68]==0 and a[69]==0 for a in rows[1120:]) and not arrived,[arrived,fin[90]])
   ck(f'{name}/{n}/unsafe-withdrawal-impact-detected',maxbench>cfg[3]+120,[maxbench,settled])
  summary.setdefault(name,{})[str(n)]=dict(final=list(fin),brake_start=list(start),brake_end=list(stop),lower_end=list(low),start_speed=befspeed,stop_speed=stopspeed,stop_distance=stopdist,max_lower_speed=maxvy,max_bench=maxbench,protective_hand_work=protectwork,active_substep_equiv=active,settled=settled,arrived=arrived,errors=errors,negative=kind)
 for n in (16,32,64):
  a,b=traces[n],traces[128];d=max(math.dist(x[64:66],y[64:66])for x,y in zip(a,b));summary[name].setdefault('vs128',{})[str(n)]=d
  if n==32:ck(f'{name}/32_vs128',d<.025,d)
 print(name,'done',summary[name]['32']['stop_distance'],summary[name]['32']['settled'],summary[name]['32']['arrived'],flush=True)
res=dict(scope='finite actual contact protective brake and controlled lower on horizontal support plane, predictive support capacity limited to reduced body and static force; no full human',profiles=summary,cases=len(cases)*4,ticks=len(cases)*4*N,passed=sum(x['passed'] for x in checks),failed=sum(not x['passed']for x in checks),checks=checks,save_cuts=len(cases)*8)
(out/'SAFETY-RESULT.json').write_text(json.dumps(res,indent=2,allow_nan=False)+'\n');print(res['passed'],res['failed']);print([x for x in checks if not x['passed']])
