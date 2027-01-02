"""Independent replay of physical command trace, 136 state fields with impulse and authority checks; no full-body claim."""
from pathlib import Path
from collections import Counter
import ctypes as C,json,csv,hashlib,math,struct,sys
P=Path(__file__).resolve().parent;R=P.parent
l=C.CDLL(str(R/'cpu-physics/build/liblivs_safety.so'))
l.livs_r26_create.argtypes=[C.POINTER(C.c_double)]*3+[C.c_size_t];l.livs_r26_create.restype=C.c_void_p
l.livs_r26_step.argtypes=[C.c_void_p,C.POINTER(C.c_double)];l.livs_r26_state.argtypes=[C.c_void_p,C.POINTER(C.c_double)];l.livs_r26_destroy.argtypes=[C.c_void_p]
l.livs_r26_save.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t];l.livs_r26_save.restype=C.c_size_t;l.livs_r26_load.argtypes=[C.c_void_p,C.c_size_t];l.livs_r26_load.restype=C.c_void_p
counts=Counter();failed=[];residual={};metrics={}
def ck(n,k,b,t,detail=None):
 counts[k]+=1
 if not b:failed.append(dict(case=n,check=k,tick=t,detail=detail))
def err(n,k,v,t):
 residual[k]=max(residual.get(k,0),abs(v));ck(n,k,abs(v)<1e-7,t,v)
def st(h):
 a=(C.c_double*136)();assert l.livs_r26_state(h,a);return tuple(a)
def pack(a):return struct.pack('<136d',*a)
def adv(h,c):assert l.livs_r26_step(h,(C.c_double*17)(*c));return st(h)
def save(h):
 n=l.livs_r26_save(h,None,0);b=C.create_string_buffer(n);assert l.livs_r26_save(h,b,n)==n;return b.raw
def ld(b):return l.livs_r26_load(C.create_string_buffer(b),len(b))
def fixture(d):
 lines=[x.split() for x in (d/'fixture.txt').read_text().splitlines()]
 vals=list(map(float,next(x[1:]for x in lines if x[0]=='F')))
 cfg=[v/1000 if i<8 else v for i,v in enumerate(vals[:10])];starts=[v/1000 for v in vals[10:14]]
 rects=[[float(v)/1000 for v in x[1:]] for x in lines if x[0]=='R'];arr=(C.c_double*(4*len(rects)))(*(v for r in rects for v in r))
 return cfg,rects,l.livs_r26_create((C.c_double*10)(*cfg),(C.c_double*4)(*starts),arr if rects else None,len(rects))
def ready(a,F):
 return all(a[j]>-.06 and abs(a[j+1])<.001 and a[j+2]>0 and a[j+3]<.01 and abs(a[j+2]-F[4+i]*9.81-a[j+4])<.1 and abs(a[j+5])<.12 and abs(a[j+6])<.005 and abs(a[j+7]+a[j+8])<.1 for i,j in enumerate((43,53)))
names=sys.argv[1:] or [p.name for p in sorted((R/'engine/evidence').glob('*26')) if p.is_dir() and not p.name.startswith(('initial','second','third','fourth','r26-')) and (p/'trace.jsonl').is_file() and (p/'fixture.txt').is_file()]
total=restores=restored=0
for n in names:
 d=R/'engine/evidence'/n;F,rects,h=fixture(d);assert h;mass=F[3]/9.81;prev=st(h);states={0:prev};cmds={};cuts={};tick=qual=move=blocked=0
 lines=(d/'trace.jsonl').read_text().splitlines();last=None
 for i,s in enumerate(lines):
  r=json.loads(s);last=r;t=r['tick'];ck(n,'clock',r['clock']==[1,t,5832819600+24*t,5832819600] and r['actual_state'][0]==t,i)
  if r['advanced']:
   tick+=1;c=r['cmd'];cmds[t]=c;a=adv(h,c);states[t]=a;ck(n,'state136-byte-exact',pack(a)==pack(r['actual_state']),t)
   err(n,'beam-horizontal-x',mass*(a[66]-prev[66])*60-(a[68]+a[70]+a[76]),t)
   err(n,'beam-horizontal-z',mass*(a[67]-prev[67])*60-(a[69]+a[71]+a[77]),t)
   err(n,'beam-vertical',mass*(a[3]-prev[3])*60-(sum(a[5:9])-F[3]),t)
   for j in range(2):
    err(n,'hand-impulse',a[112+j]-a[5+j]/60,t)
    err(n,'bench-impulse',a[122+j]-a[7+j]/60,t)
    ck(n,'hand-peak-and-limit',a[120+j]>=a[5+j]-1e-8 and a[120+j]<=c[5+6*j]+1e-8,t)
    ck(n,'hand-onset',a[110+j]>=0 and a[110+j]==int(a[110+j]) and a[108+j]>=0 and (a[110+j]>0 or a[108+j]==0) and (a[124+j]<=prev[124+j] or a[110+j]>0),t)
    ck(n,'bench-onset',a[131+j]>=0 and a[131+j]==int(a[131+j]) and a[129+j]>=0 and (a[131+j]>0 or a[129+j]==0) and (a[133+j]<=prev[133+j] or a[131+j]>0),t)
    ck(n,'damping-nonnegative',a[116+j]>=0,t)
   ck(n,'bench-peak',a[128]>=a[7]+a[8]-1e-8,t)
   err(n,'bench-end',a[135]-a[11]-a[12],t)
   err(n,'horizontal-KE',a[87]-.5*mass*(a[66]**2+a[67]**2),t)
   ck(n,'body-vertical-readiness',bool(a[63])==ready(a,F),t)
   rd=a[63] and a[38] and a[39] and a[5]>0 and a[6]>0 and a[7]+a[8]<.01 and a[86]==0 and a[21]==a[30]==0 and math.hypot(*a[72:74])<=.6*a[45] and math.hypot(*a[74:76])<=.6*a[55]
   ck(n,'carry-readiness',bool(a[91])==bool(rd),t)
   for j,b in enumerate((16,25)):
    k=(43,53)[j];M=F[4+j];mg=M*9.81
    err(n,'body-vertical',M*(a[k+1]-prev[k+1])*60-(a[k+2]+a[k+3]-mg-a[k+4]),t)
    err(n,'body-pitch',M*.2*(a[k+6]-prev[k+6])*60-(a[k+7]+a[k+8]),t)
    err(n,'body-ground-x',M*(a[78+2*j]-prev[78+2*j])*60+a[68+2*j]-a[72+2*j],t)
    err(n,'body-ground-z',M*(a[79+2*j]-prev[79+2*j])*60+a[69+2*j]-a[73+2*j],t)
    err(n,'action-reaction',a[k+4]-a[5+j],t)
    ck(n,'vertical-cap',0<=a[5+j]<=c[6*j+5]+1e-8 and 0<=a[k+2]<=mg+F[6+j]+1e-8,t)
    ck(n,'horizontal-cap',math.hypot(*a[68+2*j:70+2*j])<=min(.6*a[5+j],c[14+j])+1e-7,t)
    ck(n,'actual-travel-reach',math.hypot(a[b]-prev[b],a[b+1]-prev[b+1])<=1/60+1e-9 and a[b+8]<=.60+1e-8,t)
    if c[6*j+5]>0:ck(n,'prior-current-contact-authority',r['pre_contact'][j]==1 and prev[38+j]==1 and r['grasp_rc'][j]==r['sync_rc'][j]==0 and r['contact_receipt'][j]>0,t)
    if c[14+j]>0:
     if c[16]==1:ck(n,'horizontal-authority',r['move_rc'][j]==0 and r['observed_route']==0,t)
     elif c[16] in (2,3):ck(n,'protect-authority',r['protect_rc'][j]==0,t)
     else:ck(n,'no-mode0-horizontal-authority',False,t)
   for rx0,rz0,rx1,rz1 in rects:
    ck(n,'no-committed-beam-overlap',not(a[64]<rx1 and a[64]+a[40]>rx0 and a[65]-a[41]<rz1 and a[65]+a[41]>rz0),t)
   err(n,'horizontal-energy-work',a[99]-a[96]-a[97]-a[98],t)
   err(n,'horizontal-energy-delta',.5*mass*(a[66]**2+a[67]**2-prev[66]**2-prev[67]**2)-a[99],t)
   pred=F[3]*(a[34]-c[2])/(c[8]-c[2])
   ck(n,'predicted-static-force',abs(a[95]-pred)<1e-8 and abs(a[94]-(F[3]-pred))<1e-8,t)
   ck(n,'mode-trace',a[92]==c[16]==r['mode'],t)
   if c[16] in (2,3):
    ck(n,'protect-no-positive-work',max(a[96],a[97],a[98],a[99])<1e-8 and a[93]==0,t)
   if c[16]==0:ck(n,'idle-no-horizontal-force',a[93]==0 and max(abs(x)for x in a[68:72])<1e-9,t)
   if c[16]==1 and (a[94]>F[6] or a[95]>F[7]):ck(n,'weak-predictive-no-propulsion',a[93]==0 and max(abs(x)for x in a[68:72])<1e-9,t)
   def rnd(x):return math.floor(x+.5) if x>=0 else math.ceil(x-.5)
   ck(n,'quantized-work',r['work_uJ']==rnd((a[96]+a[97])*1e6),t)
   ck(n,'quantized-brake',r['brake_mN']==rnd(max(math.hypot(*a[68:70]),math.hypot(*a[70:72]))*1000),t)
   ck(n,'quantized-vertical-speed',r['down_mm_s']==rnd(a[102]*1000),t)
   ck(n,'quantized-impact-proxy',r['impact_proxy_uJ']==(rnd(.5*mass*a[102]**2*1e6) if a[7]+a[8]>0 else 0),t)
   qual+=bool(a[91]);move+=bool(a[91]) and math.hypot(a[66],a[67])>.001;blocked+=a[86]>0
   if t in (1,180,360,600,1020,1100,1120,1300,1600,1799,2000,2399):cuts[t]=save(h)
   prev=a
  else:ck(n,'nonadvance-state',pack(r['actual_state'])==pack(prev) and t==tick,i)
 ck(n,'native-save',(d/'physical.bin').read_bytes()==save(h),tick);l.livs_r26_destroy(h)
 for t,b in cuts.items():
  q=ld(b);assert q;diff=0
  for k in range(t+1,tick+1):diff+=pack(adv(q,cmds[k]))!=pack(states[k]);restored+=1
  ck(n,'suffix-replay',diff==0,t,diff);l.livs_r26_destroy(q);restores+=1
 ledger=list(csv.DictReader((d/'render-ledger.tsv').open(),delimiter='\t'));ck(n,'render-ledger-exact',len(ledger)==tick+1 and all(int(r['world_q'])==5832819600+24*int(r['tick']) and pack([float(r['state'+str(k)])for k in range(136)])==pack(states[int(r['tick'])]) for r in ledger),tick)
 metrics[n]=dict(ticks=tick,qualified=qual,moving=move,blocked=blocked,final=list(prev),outcomes=[x['group'][6]for x in last['sessions']],routes=[x['route']for x in last['sessions']],groups=[x['group']for x in last['sessions']]);total+=tick
 print(n,'done',tick,metrics[n]['outcomes'],flush=True)
res=dict(scope='independent native command replay; physically limited 136 state proxy, no anatomy',cases=len(names),ticks=total,restores=restores,restored_ticks=restored,checks=dict(counts),passed=sum(counts.values())-len(failed),failed=len(failed),failures=failed,residual=residual,metrics=metrics)
output=P/('CROSS-CONTACT-SELECTED.json' if sys.argv[1:] else 'CROSS-CONTACT.json');output.write_text(json.dumps(res,ensure_ascii=False,indent=2)+'\n');print(res['passed'],res['failed'],residual,flush=True)
