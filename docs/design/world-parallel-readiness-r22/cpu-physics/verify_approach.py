import ctypes as C, pathlib as P, csv,json,math,struct
p=P.Path(__file__).resolve().parent;l=C.CDLL(str(p/'build/liblivs_approach.so'))
l.livs_r22_create.argtypes=[C.c_double]*5+[C.POINTER(C.c_double),C.c_size_t];l.livs_r22_create.restype=C.c_void_p
l.livs_r22_step_n.argtypes=[C.c_void_p,C.POINTER(C.c_double),C.c_int];l.livs_r22_state.argtypes=[C.c_void_p,C.POINTER(C.c_double)];l.livs_r22_destroy.argtypes=[C.c_void_p]
l.livs_r22_save.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t];l.livs_r22_save.restype=C.c_size_t;l.livs_r22_load.argtypes=[C.c_void_p,C.c_size_t];l.livs_r22_load.restype=C.c_void_p
state_fields=['tick','com_y','theta','vy','omega','avg_L','avg_R','avg_bench0','avg_bench1','last_L','last_R','last_bench0','last_bench1','frac_L','frac_R','energy']+[f'{a}_{k}' for a in ('L','R') for k in ('feet_x','feet_z','hand_x','hand_y','hand_z','body_block','hand_block','hdist','reach')]+['com_x','bench_y','mat_L','mat_R','contact_L','contact_R']
cmd_fields=[f'{a}_{k}' for a in ('L','R') for k in ('vx','vz','material_x','target_y','target_z','cap')]
rdir=p/'results';rdir.mkdir(exist_ok=True)
def st(h):a=(C.c_double*40)();assert l.livs_r22_state(h,a);return tuple(a)
def save(h):
 n=l.livs_r22_save(h,None,0);b=C.create_string_buffer(n);assert l.livs_r22_save(h,b,n)==n;return b.raw
def ld(b):return l.livs_r22_load(C.create_string_buffer(b),len(b))
def adv(h,c,n):
 assert l.livs_r22_step_n(h,(C.c_double*12)(*c),n)
 return st(h)
rect=(-.28,-.78,-.10,-.71)
profiles={
 'known_open':(.7,(0.,1.),(50,90),(),False,None),
 'heldout_open':(.65,(.15,.95),(50,90),(),False,None),
 'heldout_blocked_direct':(.65,(.15,.95),(50,90),(rect,),False,None),
 'heldout_detour_commanded':(.65,(.15,.95),(50,90),(rect,),True,None),
 'heldout_wrong_caps':(.65,(.15,.95),(90,50),(),False,None),
 'heldout_withdraw_left':(.65,(.15,.95),(50,90),(),False,620),
 'heldout_no_authority':(.65,(.15,.95),(0,0),(),False,None),
}
def create(case):
 cx,x,caps,rects,detour,withdraw=case
 arr=(C.c_double*(4*len(rects)))(*(v for r in rects for v in r))
 return l.livs_r22_create(cx,-.5,-.8,1.5,-.8,arr if rects else None,len(rects))
def command(case,t,a):
 cx,xs,caps,rects,detour,withdraw=case;c=[]
 for i,j in enumerate((16,25)):
  x=xs[i]
  # Explicit control path; not an autonomous planner. Simple feedback rate limits.
  if t<240:
   gx,gz=(x,-.35)
   if detour and i==0 and t<85:gx,gz=(-.5,-.35)
   dx,dz=(gx-a[j],gz-a[j+1]);v=(5*dx,5*dz);ty=.67;tz=-.08;cap=0
  elif t<300:v=(0,0);ty=.67;tz=-.08;cap=0
  elif t<360:v=(0,0);ty=.715;tz=0;cap=0
  else:
   v=(0,0);ty=.95;tz=0;cap=caps[i]
   # matched fail: no force when actor isn't reachable; authorization alone cannot create contact.
   if withdraw and t>=withdraw and i==0:cap=0
  c.extend([*v,x,ty,tz,cap])
 return c
tests=[];summary={};raw={}
def test(n,b,d=None):tests.append(dict(check=n,passed=bool(b),detail=d))
def distance_to_rect(x,z,r):
 return math.hypot(max(r[0]-x,0,x-r[2]),max(r[1]-z,0,z-r[3]))
def intersects(a,b,r,rad):
 # independent line segment/expanded rectangle: endpoints and intersection of each edge.
 xl,zl,xh,zh=r[0]-rad,r[1]-rad,r[2]+rad,r[3]+rad
 def inside(x,z):return xl<=x<=xh and zl<=z<=zh
 if inside(*a) or inside(*b):return True
 dx,dz=b[0]-a[0],b[1]-a[1]
 if dx:
  for x in (xl,xh):
   t=(x-a[0])/dx
   if 0<=t<=1 and zl<=a[1]+t*dz<=zh:return True
 if dz:
  for z in (zl,zh):
   t=(z-a[1])/dz
   if 0<=t<=1 and xl<=a[0]+t*dx<=xh:return True
 return False
def stable(a,c):
 cx=a[34];return a[1]>.90 and abs(a[2])<.02 and abs(a[3])<.001 and abs(a[4])<.005 and min(a[5:7])>0 and a[7]==a[8]==a[11]==a[12]==0 and abs(sum(a[5:7])-120)<.1 and abs(math.cos(a[2])*((c[2]-cx)*a[5]+(c[8]-cx)*a[6]))<.1 and a[13]==a[14]==a[38]==a[39]==1
for name,case in profiles.items():
 # Generate one immutable 32-step feedback-command record. Other integrations consume exact same commands.
 h=create(case);assert h;commands=[]
 for t in range(840):c=command(case,t,st(h));commands.append(c);adv(h,c,32)
 l.livs_r22_destroy(h)
 for n in (16,32,64,128):
  h=create(case);a0=st(h);prev=a0;rows=[];cuts={};bad=0;clear_bad=0;impulse=0;speed_bad=0;reach_bad=0;force_bad=0;maxblock=[0]*4;min_rect=100
  for t,c in enumerate(commands):
   a=adv(h,c,n);rows.append(a);impulse=max(impulse,abs((a[3]-prev[3])*120/9.81*60-(sum(a[5:9])-120)))
   for i,j in enumerate((16,25)):
    foot=(a[j],a[j+1]);oldfoot=(prev[j],prev[j+1])
    hand=(a[j+2],a[j+4]);oldhand=(prev[j+2],prev[j+4])
    speed_bad+=math.hypot(foot[0]-oldfoot[0],foot[1]-oldfoot[1])>1/60+1e-9
    relative=[(a[j+2]-a[j])-(prev[j+2]-prev[j]),a[j+3]-prev[j+3],(a[j+4]-a[j+1])-(prev[j+4]-prev[j+1])]
    speed_bad+=math.sqrt(sum(x*x for x in relative))>.45/60+1e-9
    reach_bad+=a[j+8]>.60+1e-8
    for rr in case[3]:
     min_rect=min(min_rect,distance_to_rect(*foot,rr))
     # Endpoint checks are actual; subtick swept collision is enforced in C++; whole-tick chord is conservative compare.
     clear_bad+=intersects(oldfoot,foot,rr,.15-1e-9) or intersects(oldhand,hand,rr,.035-1e-9)
    force_bad+=a[5+i]<0 or a[5+i]>c[6*i+5]+1e-8 or (a[13+i]>0 and a[5+i]<=0)
    maxblock[2*i]+=a[j+5]>0;maxblock[2*i+1]+=a[j+6]>0
   if t+1 in (1,120,240,359,360,480,620,839):cuts[t+1]=save(h)
   prev=a
  if n==32:
   for cut,b in cuts.items():
    q=ld(b);assert q;test(f'{name}/restore/{cut}/bytes',save(q)==b);diff=0
    for t in range(cut,len(commands)):diff+=struct.pack('40d',*adv(q,commands[t],n))!=struct.pack('40d',*rows[t])
    test(f'{name}/restore/{cut}/suffix',diff==0,len(commands)-cut);l.livs_r22_destroy(q);(rdir/f'{name}-cut{cut}.bin').write_bytes(b)
   with (rdir/f'{name}.csv').open('w') as f:
    w=csv.writer(f,lineterminator='\n');w.writerow(cmd_fields+state_fields);w.writerow([*commands[0],*a0])
    for c,a in zip(commands,rows):w.writerow([*c,*a])
  l.livs_r22_destroy(h);raw[name,n]=rows
  test(f'{name}/{n}/linear_impulse',impulse<1e-8,impulse)
  test(f'{name}/{n}/swept_chord_clear',clear_bad==0,clear_bad)
  test(f'{name}/{n}/speed',speed_bad==0,speed_bad)
  test(f'{name}/{n}/reach',reach_bad==0,reach_bad)
  test(f'{name}/{n}/caps',force_bad==0,force_bad)
  fin=rows[-1];ok=all(stable(a,c) for a,c in zip(rows[-30:],commands[-30:]))
  expectation=name in ('known_open','heldout_open','heldout_detour_commanded')
  test(f'{name}/{n}/expected_hold',ok==expectation,{'stable':ok,'expected':expectation})
  if ok:
   cx,xs=case[:2];R=120*(cx-xs[0])/(xs[1]-xs[0]);test(f'{name}/{n}/analytic',abs(fin[5]-(120-R))<.02 and abs(fin[6]-R)<.02,[fin[5],fin[6],120-R,R])
  if name=='heldout_blocked_direct':test(f'{name}/{n}/obstacle_evidence',maxblock[0]>0 and fin[16]<.10,maxblock)
  if name=='heldout_withdraw_left':test(f'{name}/{n}/withdraw_no_force',all(a[5]==0 for a in rows[620:]) and fin[7]+fin[8]>0,[fin[5:9]])
  summary.setdefault(name,{})[str(n)]=dict(final=list(fin),stable=ok,stable_ticks=sum(stable(a,c)for a,c in zip(rows,commands)),max_residual_N=impulse,clear_bad=clear_bad,blocked_ticks=maxblock,min_body_rect_distance=min_rect)
 d={}
 for n in (16,32,64):
  ra,rb=raw[name,n],raw[name,128]
  d[str(n)]=dict(max_y_m=max(abs(a[1]-b[1]) for a,b in zip(ra,rb)),max_theta_rad=max(abs(a[2]-b[2]) for a,b in zip(ra,rb)),max_hand_m=max(math.dist(a[j+2:j+5],b[j+2:j+5])for a,b in zip(ra,rb)for j in (16,25)))
 summary[name]['vs128']=d
 test(f'{name}/32_vs128',d['32']['max_y_m']<.01 and d['32']['max_theta_rad']<.03 and d['32']['max_hand_m']<.01,d['32'])
out=dict(scope='Kinematic body and hand proxy plus same actual planar rigid beam, commanded controls only, not anatomical grasp or autonomous route',cases=len(profiles)*4,ticks=len(profiles)*4*840,pass_=sum(x['passed']for x in tests),fail=sum(not x['passed']for x in tests),tests=tests,profiles=summary,formal_gap_closure=0,production=False)
(rdir/'APPROACH-RESULT.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n');print(out['pass_'],out['fail'])
for x in tests:
 if not x['passed']:print(x)
