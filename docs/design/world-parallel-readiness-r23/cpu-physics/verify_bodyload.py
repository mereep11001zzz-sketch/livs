import ctypes as C,pathlib as P,csv,json,math,struct
p=P.Path(__file__).resolve().parent;l=C.CDLL(str(p/'build/liblivs_bodyload.so'))
l.livs_r23_create.argtypes=[C.POINTER(C.c_double)]*3+[C.c_size_t];l.livs_r23_create.restype=C.c_void_p
l.livs_r23_step_n.argtypes=[C.c_void_p,C.POINTER(C.c_double),C.c_int];l.livs_r23_state.argtypes=[C.c_void_p,C.POINTER(C.c_double)];l.livs_r23_destroy.argtypes=[C.c_void_p]
l.livs_r23_save.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t];l.livs_r23_save.restype=C.c_size_t;l.livs_r23_load.argtypes=[C.c_void_p,C.c_size_t];l.livs_r23_load.restype=C.c_void_p
state_fields=['tick','com_y','theta','vy','omega','avg_L','avg_R','avg_bench0','avg_bench1','last_L','last_R','last_bench0','last_bench1','frac_L','frac_R','energy']+[f'{a}_{k}' for a in ('L','R') for k in ('feet_x','feet_z','hand_x','hand_y','hand_z','body_block','hand_block','hdist','reach')]+['com_x','bench_y','mat_L','mat_R','contact_L','contact_R','length','half_width','weight']+[f'{a}_{k}' for a in ('L','R')for k in ('body_q','body_v','leg_N','bumper_N','hand_down_N','pitch','pitchrate','ground_torque_Nm','hand_moment_Nm','shoulder_z')]+['body_ready']
cmd_fields=[f'{a}_{k}' for a in ('L','R')for k in ('vx','vz','material_x','target_y','target_z','cap')]
normal=(1.4,.10,.85,140,55,70,80,120,12000,18000);weak=(*normal[:6],20,*normal[7:]);wide=(1.4,.16,*normal[2:]);known=(1,.04,.7,120,55,70,80,120,12000,18000)
# short object changes dimensions and weight, and asymmetric COM/material points.
short=(.85,.06,.42,90,55,70,80,120,12000,18000)
rect=(-.28,-.78,-.10,-.71)
profiles={
 'known':(known,(0.,1.),(50,90),-.35,(),False,None),
 'long_wide':(normal,(.2,1.2),(60,100),-.45,(),False,None),
 'weak_ground':(weak,(.2,1.2),(60,100),-.45,(),False,None),
 'wider_unreachable':(wide,(.2,1.2),(60,100),-.50,(),False,None),
 'short_light':(short,(.10,.70),(60,100),-.40,(),False,None),
 'long_detour_commanded':(normal,(.2,1.2),(60,100),-.45,(rect,),True,None),
 'long_direct_blocked':(normal,(.2,1.2),(60,100),-.45,(rect,),False,None),
 'long_withdraw_left':(normal,(.2,1.2),(60,100),-.45,(),False,720),
 'long_wrong_hand_cap':(normal,(.2,1.2),(100,60),-.45,(),False,None),
 'long_no_authority':(normal,(.2,1.2),(0,0),-.45,(),False,None)
}
def st(h):
 a=(C.c_double*64)();assert l.livs_r23_state(h,a);return tuple(a)
def save(h):
 n=l.livs_r23_save(h,None,0);b=C.create_string_buffer(n);assert l.livs_r23_save(h,b,n)==n;return b.raw
def ld(b):return l.livs_r23_load(C.create_string_buffer(b),len(b))
def adv(h,c,n):assert l.livs_r23_step_n(h,(C.c_double*12)(*c),n);return st(h)
def create(case):
 cfg,xs,caps,stance,rects,detour,withdraw=case
 r=(C.c_double*(4*len(rects)))(*(v for rr in rects for v in rr));return l.livs_r23_create((C.c_double*10)(*cfg),(C.c_double*4)(-.5,-.8,cfg[0]+.5,-.8),r if rects else None,len(rects))
def command(case,t,a):
 cfg,xs,caps,stance,rects,detour,withdraw=case;c=[]
 for i,j in enumerate((16,25)):
  x=xs[i]
  if t<240:
   gx,gz=(x,stance)
   if detour and i==0 and t<85:gx,gz=(-.5,stance)
   v=(5*(gx-a[j]),5*(gz-a[j+1]));ty=.67;tz=-.08;cap=0
  elif t<300:v=(0,0);ty=.67;tz=-.08;cap=0
  elif t<360:v=(0,0);ty=.715;tz=0;cap=0
  else:
   v=(0,0);ty=.95;tz=0;cap=caps[i]
   if withdraw and t>=withdraw and i==0:cap=0
  c.extend([*v,x,ty,tz,cap])
 return c
def stable(a,c):
 cx,W=a[34],a[42];return a[1]>.90 and abs(a[2])<.02 and abs(a[3])<.001 and abs(a[4])<.005 and min(a[5:7])>0 and a[7]==a[8]==a[11]==a[12]==0 and abs(sum(a[5:7])-W)<.1 and abs(math.cos(a[2])*((c[2]-cx)*a[5]+(c[8]-cx)*a[6]))<.1 and a[13]==a[14]==a[38]==a[39]==a[63]==1
def ready(a,cfg):
 for i,j in enumerate((43,53)):
  q,v,leg,bumper,hand,phi,w,tau,hm,sz=a[j:j+10]
  if not(q>-.06 and abs(v)<.001 and leg>0 and bumper<.01 and abs(leg-cfg[4+i]*9.81-hand)<.1 and abs(phi)<.12 and abs(w)<.005 and abs(tau+hm)<.1):return False
 return True
def intersects(a,b,r,rad):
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
tests=[];summary={};raw={}
def test(n,b,d=None):tests.append(dict(check=n,passed=bool(b),detail=d))
rdir=p/'results';rdir.mkdir(exist_ok=True)
for name,case in profiles.items():
 cfg,xs,caps,stance,rects,detour,withdraw=case
 h=create(case);assert h;commands=[]
 for t in range(960):c=command(case,t,st(h));commands.append(c);adv(h,c,32)
 l.livs_r23_destroy(h)
 for n in (16,32,64,128):
  h=create(case);a0=st(h);prev=a0;rows=[];cuts={};object_imp=vertical=angular=transfer=0;capsbad=readybad=clearbad=reachbad=0
  for t,c in enumerate(commands):
   a=adv(h,c,n);rows.append(a)
   object_imp=max(object_imp,abs((a[3]-prev[3])*cfg[3]/9.81*60-(sum(a[5:9])-cfg[3])))
   for i,j in enumerate((43,53)):
    M=cfg[4+i];mg=M*9.81;leg,bumper,hand=a[j+2:j+5];tau,hm=a[j+7:j+9]
    vertical=max(vertical,abs(M*(a[j+1]-prev[j+1])*60-(leg+bumper-mg-hand)))
    angular=max(angular,abs(M*.2*(a[j+6]-prev[j+6])*60-(tau+hm)))
    transfer=max(transfer,abs(hand-a[5+i]))
    capsbad+=not(0<=leg<=mg+cfg[6+i]+1e-8 and bumper>=0 and 0<=hand<=c[i*6+5]+1e-8)
    k=(16,25)[i];reachbad+=a[k+8]>.60+1e-8
    for rr in rects:clearbad+=intersects((prev[k],prev[k+1]),(a[k],a[k+1]),rr,.15-1e-9) or intersects((prev[k+2],prev[k+4]),(a[k+2],a[k+4]),rr,.035-1e-9)
   readybad+=bool(a[63])!=ready(a,cfg)
   if t+1 in (1,120,240,359,360,480,720,959):cuts[t+1]=save(h)
   prev=a
  if n==32:
   for cut,b in cuts.items():
    q=ld(b);assert q;test(f'{name}/save/{cut}',save(q)==b);diff=0
    for t in range(cut,len(commands)):diff+=struct.pack('64d',*adv(q,commands[t],n))!=struct.pack('64d',*rows[t])
    test(f'{name}/suffix/{cut}',diff==0,len(commands)-cut);l.livs_r23_destroy(q);(rdir/f'{name}-cut{cut}.bin').write_bytes(b)
   with (rdir/f'{name}.csv').open('w') as f:
    w=csv.writer(f,lineterminator='\n');w.writerow(cmd_fields+state_fields);w.writerow([*commands[0],*a0])
    for c,a in zip(commands,rows):w.writerow([*c,*a])
  l.livs_r23_destroy(h);raw[name,n]=rows
  for label,v in [('object_momentum',object_imp),('body_momentum',vertical),('body_angular',angular),('action_reaction',transfer)]:test(f'{name}/{n}/{label}',v<1e-8,v)
  for label,v in [('caps',capsbad),('ready_rule',readybad),('swept_chord',clearbad),('reach',reachbad)]:test(f'{name}/{n}/{label}',v==0,v)
  fin=rows[-1];ok=all(stable(a,c) for a,c in zip(rows[-30:],commands[-30:]))
  expect=name in ('known','long_wide','short_light','long_detour_commanded');test(f'{name}/{n}/expected',ok==expect,[ok,expect])
  if expect:
   r=cfg[3]*(cfg[2]-xs[0])/(xs[1]-xs[0]);oracle=(cfg[3]-r,r)
   test(f'{name}/{n}/forces',all(abs(x-y)<.03 for x,y in zip(fin[5:7],oracle)),[fin[5:7],oracle])
   test(f'{name}/{n}/ground_oracle',all(abs(fin[j+2]-(cfg[4+i]*9.81+oracle[i]))<.03 and abs(fin[j]+oracle[i]/cfg[8+i])<1e-5 for i,j in enumerate((43,53))),[fin[43:48],fin[53:58]])
  if name=='weak_ground':test(f'{name}/{n}/same_object_lifts_but_body_not_ready',fin[1]>.90 and abs(fin[5]-49)<.1 and fin[46]>28.9 and fin[63]==0,[fin[1],fin[5],fin[43:48],fin[63]])
  if name=='wider_unreachable':test(f'{name}/{n}/reach_decline',fin[5]==fin[6]==0 and sum(fin[7:9])>139.9,fin[5:9])
  summary.setdefault(name,{})[str(n)]=dict(final=list(fin),stable=ok,stable_ticks=sum(stable(a,c)for a,c in zip(rows,commands)),max_object_impulse_residual_N=object_imp,max_body_impulse_residual_N=vertical,max_angular_residual_Nm=angular,max_transfer_residual_N=transfer,geometry_chord_fail=clearbad,ready_rule_fail=readybad)
 d={}
 for n in (16,32,64):
  ra,rb=raw[name,n],raw[name,128]
  d[str(n)]=dict(max_y_m=max(abs(a[1]-b[1])for a,b in zip(ra,rb)),max_theta_rad=max(abs(a[2]-b[2])for a,b in zip(ra,rb)),max_body_q_m=max(abs(a[j]-b[j])for a,b in zip(ra,rb)for j in (43,53)),max_body_pitch_rad=max(abs(a[j+5]-b[j+5])for a,b in zip(ra,rb)for j in (43,53)))
 summary[name]['vs128']=d
 test(f'{name}/32_vs128',d['32']['max_y_m']<.01 and d['32']['max_theta_rad']<.03 and d['32']['max_body_q_m']<.01 and d['32']['max_body_pitch_rad']<.03,d['32'])
out=dict(scope='variable rectangular footprint/planar beam plus actual equal opposite hand load to reduced body vertical/pitch dynamics and leg/bumper reaction, not anatomy or full 3D',cases=len(profiles)*4,ticks=len(profiles)*4*960,pass_=sum(x['passed']for x in tests),fail=sum(not x['passed']for x in tests),tests=tests,profiles=summary,formal_gap_closure=0,production=False)
(rdir/'BODYLOAD-RESULT.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n');print(out['pass_'],out['fail'])
for x in tests:
 if not x['passed']:print(x)
