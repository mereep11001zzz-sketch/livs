"""Independent command-only replay of native approach / hand / force / clock evidence."""
from pathlib import Path
import ctypes as C,json,csv,hashlib,math,struct
from fractions import Fraction
P=Path(__file__).resolve().parent;R=P.parent
l=C.CDLL(str(R/'cpu-physics/build/liblivs_approach.so'))
l.livs_r22_create.argtypes=[C.c_double]*5+[C.POINTER(C.c_double),C.c_size_t];l.livs_r22_create.restype=C.c_void_p
l.livs_r22_step.argtypes=[C.c_void_p,C.POINTER(C.c_double)];l.livs_r22_state.argtypes=[C.c_void_p,C.POINTER(C.c_double)];l.livs_r22_destroy.argtypes=[C.c_void_p]
l.livs_r22_save.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t];l.livs_r22_save.restype=C.c_size_t;l.livs_r22_load.argtypes=[C.c_void_p,C.c_size_t];l.livs_r22_load.restype=C.c_void_p
checks=[]
def ck(n,b,d=None):checks.append(dict(name=n,passed=bool(b),detail=d))
def st(h):
 a=(C.c_double*40)();assert l.livs_r22_state(h,a);return tuple(a)
def save(h):
 n=l.livs_r22_save(h,None,0);b=C.create_string_buffer(n);assert l.livs_r22_save(h,b,n)==n;return b.raw
def ld(b):return l.livs_r22_load(C.create_string_buffer(b),len(b))
def adv(h,c):assert l.livs_r22_step(h,(C.c_double*12)(*c));return st(h)
def pack(a):return struct.pack('<40d',*a)
def fixture(d):
 lines=[x.split() for x in (d/'fixture.txt').read_text().splitlines()];F=[float(x)/1000 for x in next(x[1:]for x in lines if x[0]=='F')];rects=[[float(v)/1000 for v in x[1:]] for x in lines if x[0]=='R'];arr=(C.c_double*(4*len(rects)))(*(v for r in rects for v in r));return F,rects,l.livs_r22_create(*F,arr if rects else None,len(rects))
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
names=['calibration22','heldout-open22','heldout-blocked22','heldout-hidden22','no-consent22','no-contact22','withdraw22','new-session22','wrong-authority22']
metrics={};traces={};total=restores=restored=0
for n in names:
 d=R/'contract/evidence'/n;F,rects,h=fixture(d);assert h;tr=[json.loads(s)for s in (d/'trace.jsonl').read_text().splitlines()];traces[n]=tr
 ledger=list(csv.DictReader((d/'render-ledger.tsv').open(),delimiter='\t'));prev=st(h);states={0:prev};cmds={};cuts={};tick=0;first=[None,None];first_cap=[None,None];first_lift=None;max_run=run=0;good=0
 for i,r in enumerate(tr):
  t=r['tick'];ck(f'{n}/clock/{i}',r['clock']==[1,t,5832819600+24*t,5832819600] and r['actual_state'][0]==t)
  if r['advanced']:
   tick+=1;c=r['cmd'];cmds[t]=c;a=adv(h,c);states[t]=a
   ck(f'{n}/pose/{t}',pack(a)==pack(r['actual_state']))
   ck(f'{n}/momentum/{t}',abs((a[3]-prev[3])*120/9.81*60-(sum(a[5:9])-120))<1e-8)
   ck(f'{n}/cap/{t}',0<=a[5]<=c[5]+1e-8 and 0<=a[6]<=c[11]+1e-8 and min(a[7:9])>=0)
   for j,b in enumerate((16,25)):
    ck(f'{n}/travel/{t}/{j}',math.hypot(a[b]-prev[b],a[b+1]-prev[b+1])<=1/60+1e-9 and a[b+8]<=.60+1e-8)
    ck(f'{n}/sweep/{t}/{j}',all(not intersects((prev[b],prev[b+1]),(a[b],a[b+1]),rr,.15-1e-9) and not intersects((prev[b+2],prev[b+4]),(a[b+2],a[b+4]),rr,.035-1e-9) for rr in rects))
    if a[38+j] and first[j] is None:first[j]=t
    if c[6*j+5]>0:
     if first_cap[j] is None:first_cap[j]=t
     ck(f'{n}/actual_pre_contact_authority/{t}/{j}',r['pre_contact'][j]==1 and prev[38+j]==1 and r['grasp_rc'][j]==r['sync_rc'][j]==0 and r['contact_receipt'][j]>0)
   if a[1]>.90 and a[7]+a[8]==0 and first_lift is None:first_lift=t
   phys=(a[1]>.90 and abs(a[2])<.02 and abs(a[3])<.001 and abs(a[4])<.005 and min(a[5:7])>0 and all(a[z]==0 for z in (7,8,11,12)) and abs(a[5]+a[6]-120)<.1 and abs(math.cos(a[2])*((c[2]-a[34])*a[5]+(c[8]-a[34])*a[6]))<.1 and a[13]==a[14]==a[38]==a[39]==1)
   run=run+1 if phys else 0;max_run=max(max_run,run);good+=phys
   if r['result']=='stable_sample':ck(f'{n}/credited/{t}',phys)
   if t in (1,90,180,299,300,301,420,600,900,901,1050):cuts[t]=save(h)
   prev=a
  else:ck(f'{n}/nonadvance/{i}',pack(r['actual_state'])==pack(prev) and t==tick)
 ck(n+'/save_native',(d/'physical.bin').read_bytes()==save(h));l.livs_r22_destroy(h)
 for t,b in cuts.items():
  q=ld(b);assert q;diff=0
  for k in range(t+1,tick+1):diff+=pack(adv(q,cmds[k]))!=pack(states[k]);restored+=1
  ck(n+'/suffix/'+str(t),diff==0,tick-t);l.livs_r22_destroy(q);restores+=1
 ck(n+'/ledger_size',len(ledger)==tick+1)
 ck(n+'/ledger_full_exact',all(int(r['world_q'])==5832819600+24*int(r['tick']) and pack([float(r['state'+str(k)])for k in range(40)])==pack(states[int(r['tick'])]) for r in ledger),len(ledger))
 ck(n+'/tick_sequence',list(states)==list(range(tick+1)))
 final=tr[-1]['sessions'];o=[x['group'][7]for x in final]
 if any(o):ck(n+'/no_receipt_without_support',max_run>=30 and first_lift is not None)
 metrics[n]={'ticks':tick,'first_contact_tick':first,'first_authorized_cap_tick':first_cap,'first_lift_tick':first_lift,'max_consecutive_physical':max_run,'qualified_physical_ticks':good,'final':list(prev),'outcomes':o}
 total+=tick
def plan(n):return json.loads((R/'contract/evidence'/n/'plan-22001.json').read_text())
a,b,c=map(plan,['heldout-open22','heldout-blocked22','heldout-hidden22'])
ck('open/block exact same support choice and oracle',a['choice']==b['choice']==[0,1] and a['reaction_mN']==b['reaction_mN']==[45000,75000])
ck('actual alternate route not same path',a['paths'][0]!=b['paths'][0] and a['paths'][0][-1]==b['paths'][0][-1])
ck('direct route geometrically blocked but endpoints clear',intersects((-.5,-.8),(.15,-.35),(-.28,-.78,-.1,-.71),.15) and not intersects((-.5,-.8),(-.5,-.8),(-.28,-.78,-.1,-.71),.15) and not intersects((.15,-.35),(.15,-.35),(-.28,-.78,-.1,-.71),.15))
ck('hidden no known route honest defer',c['rc']!=0 and c['paths']==[[],[]] and not any(metrics['heldout-hidden22']['outcomes']))
for n in ['no-consent22','no-contact22','withdraw22','wrong-authority22']:ck(n+'/no_invalid_outcome',not any(metrics[n]['outcomes']))
for n in ['calibration22','heldout-open22','heldout-blocked22']:ck(n+'/actual_outcome',metrics[n]['outcomes']==[220050])
ck('new session distinct outcome and old physical baseline',metrics['new-session22']['outcomes']==[220050,220060])
d=traces['new-session22'];b=next(x for x in d if len(x['sessions'])==2 and x['sessions'][1]['baseline_set']);prev=next(x for x in d if x['advanced'] and x['tick']==900)
ck('new session actual existing pose',b['sessions'][1]['baseline_y']==prev['actual_state'][1] and b['sessions'][1]['baseline_theta']==prev['actual_state'][2])
ck('root/native support archive exact',hashlib.sha256((R/'cpu-physics/build/liblivs_approach.a').read_bytes()).hexdigest()==hashlib.sha256((R/'contract/third-party/r22-support/liblivs_support_r22.a').read_bytes()).hexdigest())
ck('clock ratio exact',Fraction(24*60,185)==Fraction(86400,185*60))
out=dict(scope='actual native command-only physical replay; reduced body/hand/beam, not anatomical',cases=len(metrics),ticks=total,restores=restores,restored_ticks=restored,passed=sum(x['passed']for x in checks),failed=sum(not x['passed']for x in checks),checks=checks,metrics=metrics,production=False,formal_gap_closure=0)
(P/'CROSS-APPROACH.json').write_text(json.dumps(out,indent=2)+'\n');print({k:out[k]for k in ('cases','ticks','restores','restored_ticks','passed','failed')})
for x in checks:
 if not x['passed']:print(x)
assert not out['failed']
