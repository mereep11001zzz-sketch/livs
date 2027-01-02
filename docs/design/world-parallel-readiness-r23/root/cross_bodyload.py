"""Independent command-only replay of native approach / hand / force / clock evidence."""
from pathlib import Path
import ctypes as C,json,csv,hashlib,math,struct
from fractions import Fraction
P=Path(__file__).resolve().parent;R=P.parent
l=C.CDLL(str(R/'cpu-physics/build/liblivs_bodyload.so'))
l.livs_r23_create.argtypes=[C.POINTER(C.c_double)]*3+[C.c_size_t];l.livs_r23_create.restype=C.c_void_p
l.livs_r23_step.argtypes=[C.c_void_p,C.POINTER(C.c_double)];l.livs_r23_state.argtypes=[C.c_void_p,C.POINTER(C.c_double)];l.livs_r23_destroy.argtypes=[C.c_void_p]
l.livs_r23_save.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t];l.livs_r23_save.restype=C.c_size_t;l.livs_r23_load.argtypes=[C.c_void_p,C.c_size_t];l.livs_r23_load.restype=C.c_void_p
checks=[]
def ck(n,b,d=None):checks.append(dict(name=n,passed=bool(b),detail=d))
def st(h):
 a=(C.c_double*64)();assert l.livs_r23_state(h,a);return tuple(a)
def save(h):
 n=l.livs_r23_save(h,None,0);b=C.create_string_buffer(n);assert l.livs_r23_save(h,b,n)==n;return b.raw
def ld(b):return l.livs_r23_load(C.create_string_buffer(b),len(b))
def adv(h,c):assert l.livs_r23_step(h,(C.c_double*12)(*c));return st(h)
def pack(a):return struct.pack('<64d',*a)
def fixture(d):
 lines=[x.split() for x in (d/'fixture.txt').read_text().splitlines()]
 vals=list(map(float,next(x[1:]for x in lines if x[0]=='F')))
 cfg=[v/1000 if i<8 else v for i,v in enumerate(vals[:10])]
 starts=[v/1000 for v in vals[10:14]]
 rects=[[float(v)/1000 for v in x[1:]] for x in lines if x[0]=='R']
 arr=(C.c_double*(4*len(rects)))(*(v for r in rects for v in r))
 return cfg,rects,l.livs_r23_create((C.c_double*10)(*cfg),(C.c_double*4)(*starts),arr if rects else None,len(rects))
def ready(a,cfg):
 return all(a[j]>-.06 and abs(a[j+1])<.001 and a[j+2]>0 and a[j+3]<.01 and abs(a[j+2]-cfg[4+i]*9.81-a[j+4])<.1 and abs(a[j+5])<.12 and abs(a[j+6])<.005 and abs(a[j+7]+a[j+8])<.1 for i,j in enumerate((43,53)))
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
names=['calibration23','general-open23','general-blocked23','grazing-hidden23','weak-body23','wide-reach23','no-consent23','insufficient-cap23','withdraw23','new-session23','wrong-authority23']
metrics={};traces={};total=restores=restored=0
for n in names:
 d=R/'contract/evidence'/n;F,rects,h=fixture(d);assert h;tr=[json.loads(s)for s in (d/'trace.jsonl').read_text().splitlines()];traces[n]=tr
 ledger=list(csv.DictReader((d/'render-ledger.tsv').open(),delimiter='\t'));prev=st(h);states={0:prev};cmds={};cuts={};tick=0;first=[None,None];first_cap=[None,None];first_lift=None;max_run=run=0;good=0
 for i,r in enumerate(tr):
  t=r['tick'];ck(f'{n}/clock/{i}',r['clock']==[1,t,5832819600+24*t,5832819600] and r['actual_state'][0]==t)
  if r['advanced']:
   tick+=1;c=r['cmd'];cmds[t]=c;a=adv(h,c);states[t]=a
   ck(f'{n}/pose/{t}',pack(a)==pack(r['actual_state']))
   ck(f'{n}/momentum/{t}',abs((a[3]-prev[3])*F[3]/9.81*60-(sum(a[5:9])-F[3]))<1e-8)
   ck(f'{n}/cap/{t}',0<=a[5]<=c[5]+1e-8 and 0<=a[6]<=c[11]+1e-8 and min(a[7:9])>=0)
   ck(f'{n}/body_ready/{t}',bool(a[63])==ready(a,F))
   for j,b in enumerate((16,25)):
    k=(43,53)[j];M=F[4+j];mg=M*9.81
    ck(f'{n}/action_reaction/{t}/{j}',a[k+4]==a[5+j])
    ck(f'{n}/body_impulse/{t}/{j}',abs(M*(a[k+1]-prev[k+1])*60-(a[k+2]+a[k+3]-mg-a[k+4]))<1e-8)
    ck(f'{n}/body_pitch_impulse/{t}/{j}',abs(M*.2*(a[k+6]-prev[k+6])*60-(a[k+7]+a[k+8]))<1e-8)
    ck(f'{n}/ground_cap/{t}/{j}',0<=a[k+2]<=mg+F[6+j]+1e-8 and a[k+3]>=0)
    ck(f'{n}/travel/{t}/{j}',math.hypot(a[b]-prev[b],a[b+1]-prev[b+1])<=1/60+1e-9 and a[b+8]<=.60+1e-8)
    ck(f'{n}/sweep/{t}/{j}',all(not intersects((prev[b],prev[b+1]),(a[b],a[b+1]),rr,.15-1e-9) and not intersects((prev[b+2],prev[b+4]),(a[b+2],a[b+4]),rr,.035-1e-9) for rr in rects))
    if a[38+j] and first[j] is None:first[j]=t
    if c[6*j+5]>0:
     if first_cap[j] is None:first_cap[j]=t
     ck(f'{n}/actual_pre_contact_authority/{t}/{j}',r['pre_contact'][j]==1 and prev[38+j]==1 and r['grasp_rc'][j]==r['sync_rc'][j]==0 and r['contact_receipt'][j]>0)
   if a[1]>.90 and a[7]+a[8]==0 and first_lift is None:first_lift=t
   phys=(a[1]>.90 and abs(a[2])<.02 and abs(a[3])<.001 and abs(a[4])<.005 and min(a[5:7])>0 and all(a[z]==0 for z in (7,8,11,12)) and abs(a[5]+a[6]-F[3])<.1 and abs(math.cos(a[2])*((c[2]-a[34])*a[5]+(c[8]-a[34])*a[6]))<.1 and a[13]==a[14]==a[38]==a[39]==a[63]==1)
   run=run+1 if phys else 0;max_run=max(max_run,run);good+=phys
   if r['result']=='stable_actual_grounded_support':ck(f'{n}/credited/{t}',phys)
   if t in (1,90,180,359,360,361,480,600,1020,1021,1150):cuts[t]=save(h)
   prev=a
  else:ck(f'{n}/nonadvance/{i}',pack(r['actual_state'])==pack(prev) and t==tick)
 ck(n+'/save_native',(d/'physical.bin').read_bytes()==save(h));l.livs_r23_destroy(h)
 for t,b in cuts.items():
  q=ld(b);assert q;diff=0
  for k in range(t+1,tick+1):diff+=pack(adv(q,cmds[k]))!=pack(states[k]);restored+=1
  ck(n+'/suffix/'+str(t),diff==0,tick-t);l.livs_r23_destroy(q);restores+=1
 ck(n+'/ledger_size',len(ledger)==tick+1)
 ck(n+'/ledger_full_exact',all(int(r['world_q'])==5832819600+24*int(r['tick']) and pack([float(r['state'+str(k)])for k in range(64)])==pack(states[int(r['tick'])]) for r in ledger),len(ledger))
 ck(n+'/tick_sequence',list(states)==list(range(tick+1)))
 final=tr[-1]['sessions'];o=[x['group'][7]for x in final]
 if any(o):ck(n+'/no_receipt_without_support',max_run>=30 and first_lift is not None)
 metrics[n]={'ticks':tick,'first_contact_tick':first,'first_authorized_cap_tick':first_cap,'first_lift_tick':first_lift,'max_consecutive_physical':max_run,'qualified_physical_ticks':good,'final':list(prev),'outcomes':o}
 total+=tick
def plan(n):return json.loads((R/'contract/evidence'/n/'plan-23001.json').read_text())
a,b,c=map(plan,['general-open23','general-blocked23','grazing-hidden23'])
ck('open/block exact same support choice and oracle',a['choice']==b['choice']==[0,1] and a['reaction_mN']==b['reaction_mN']==[49000,91000])
ck('actual alternate route not same path',a['paths'][0]!=b['paths'][0] and a['paths'][0][-1]==b['paths'][0][-1])
goal=tuple(x/1000 for x in b['paths'][0][-1])
ck('direct route geometrically blocked but endpoints clear',intersects((-.5,-.8),goal,(-.28,-.78,-.1,-.71),.15) and not intersects((-.5,-.8),(-.5,-.8),(-.28,-.78,-.1,-.71),.15) and not intersects(goal,goal,(-.28,-.78,-.1,-.71),.15))
ck('hidden no known route honest defer',c['rc']!=0 and c['paths']==[[],[]] and not any(metrics['grazing-hidden23']['outcomes']))
for n in ['weak-body23','wide-reach23','no-consent23','insufficient-cap23','withdraw23','wrong-authority23']:ck(n+'/no_invalid_outcome',not any(metrics[n]['outcomes']))
for n in ['calibration23','general-open23','general-blocked23']:ck(n+'/actual_outcome',metrics[n]['outcomes']==[230050])
good=metrics['general-open23']['final'];weak=metrics['weak-body23']['final'];wide=metrics['wide-reach23']['final']
ck('weak same hand load and no qualified body',max(abs(good[i]-weak[i])for i in (5,6))<1e-8 and good[63]==1 and weak[63]==0 and weak[46]>28.9 and weak[43]<-.10)
ck('wide actual no hand contact despite ready body',wide[5]==wide[6]==0 and wide[63]==1 and wide[7]+wide[8]>139.9)
ck('new session distinct outcome',metrics['new-session23']['outcomes']==[230050,230060])
d=traces['new-session23'];b=next(x for x in d if len(x['sessions'])==2 and x['sessions'][1]['baseline_set']);prev=next(x for x in d if x['advanced'] and x['tick']==1020)
ck('new session actual existing pose',b['sessions'][1]['baseline_y']==prev['actual_state'][1] and b['sessions'][1]['baseline_theta']==prev['actual_state'][2])
ck('root/native support archive exact',hashlib.sha256((R/'cpu-physics/build/liblivs_bodyload.a').read_bytes()).hexdigest()==hashlib.sha256((R/'contract/third-party/r23-support/liblivs_support_r23.a').read_bytes()).hexdigest())
ck('clock ratio exact',Fraction(24*60,185)==Fraction(86400,185*60))
# Exact independently implemented orientation / closed-segment intersection (not native rational slab).
def orient(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def on(a,b,c):return orient(a,b,c)==0 and all(min(u,v)<=w<=max(u,v)for u,v,w in zip(a,b,c))
def edge(a,b,c,d):
 x,y,z,w=orient(a,b,c),orient(a,b,d),orient(c,d,a),orient(c,d,b)
 return (x*y<0 and z*w<0) or any((on(a,b,c),on(a,b,d),on(c,d,a),on(c,d,b)))
def exact_ray(v):
 a,b=tuple(v[:2]),tuple(v[2:4]);xl,zl,xh,zh=v[4:]
 corners=[(xl,zl),(xh,zl),(xh,zh),(xl,zh)]
 return any(xl<=x<=xh and zl<=z<=zh for x,z in (a,b)) or any(edge(a,b,c,d)for c,d in zip(corners,corners[1:]+corners[:1]))
los=next((R/'contract/evidence'/name for name in ('closed-los.jsonl','r23-closed-los.jsonl','closed-los-r23.jsonl') if (R/'contract/evidence'/name).is_file()),None)
if los is None:los=R/'contract/evidence/initial-closed-los.jsonl'
rr=[json.loads(s)for s in los.read_text().splitlines()]
for i,r in enumerate(rr):ck('closed_ray/'+str(i),exact_ray(r['input'])==r['hit'])
ck('old R22 exact grazing corner',exact_ray([-500,-800,550,-450,-300,-650,-50,-550]))
out=dict(scope='actual native command-only physical replay; reduced variable body/hand/beam and force transmission, exact closed ray; not anatomy',cases=len(metrics),closed_ray_cases=len(rr),ticks=total,restores=restores,restored_ticks=restored,passed=sum(x['passed']for x in checks),failed=sum(not x['passed']for x in checks),checks=checks,metrics=metrics,production=False,formal_gap_closure=0)
(P/'CROSS-BODYLOAD.json').write_text(json.dumps(out,indent=2)+'\n');print({k:out[k]for k in ('cases','ticks','restores','restored_ticks','passed','failed')})
for x in checks:
 if not x['passed']:print(x)
assert not out['failed']
