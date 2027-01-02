"""Independent replay of physical command trace, 92 state fields with impulse and authority checks; no full-body claim."""
from pathlib import Path
from collections import Counter
import ctypes as C,json,csv,hashlib,math,struct,sys
P=Path(__file__).resolve().parent;R=P.parent
l=C.CDLL(str(R/'cpu-physics/build/liblivs_carry.so'))
l.livs_r24_create.argtypes=[C.POINTER(C.c_double)]*3+[C.c_size_t];l.livs_r24_create.restype=C.c_void_p
l.livs_r24_step.argtypes=[C.c_void_p,C.POINTER(C.c_double)];l.livs_r24_state.argtypes=[C.c_void_p,C.POINTER(C.c_double)];l.livs_r24_destroy.argtypes=[C.c_void_p]
l.livs_r24_save.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t];l.livs_r24_save.restype=C.c_size_t;l.livs_r24_load.argtypes=[C.c_void_p,C.c_size_t];l.livs_r24_load.restype=C.c_void_p
counts=Counter();failed=[];residual={};metrics={}
def ck(n,k,b,t,detail=None):
 counts[k]+=1
 if not b:failed.append(dict(case=n,check=k,tick=t,detail=detail))
def err(n,k,v,t):
 residual[k]=max(residual.get(k,0),abs(v));ck(n,k,abs(v)<1e-7,t,v)
def st(h):
 a=(C.c_double*92)();assert l.livs_r24_state(h,a);return tuple(a)
def pack(a):return struct.pack('<92d',*a)
def adv(h,c):assert l.livs_r24_step(h,(C.c_double*16)(*c));return st(h)
def save(h):
 n=l.livs_r24_save(h,None,0);b=C.create_string_buffer(n);assert l.livs_r24_save(h,b,n)==n;return b.raw
def ld(b):return l.livs_r24_load(C.create_string_buffer(b),len(b))
def fixture(d):
 lines=[x.split() for x in (d/'fixture.txt').read_text().splitlines()]
 vals=list(map(float,next(x[1:]for x in lines if x[0]=='F')))
 cfg=[v/1000 if i<8 else v for i,v in enumerate(vals[:10])];starts=[v/1000 for v in vals[10:14]]
 rects=[[float(v)/1000 for v in x[1:]] for x in lines if x[0]=='R'];arr=(C.c_double*(4*len(rects)))(*(v for r in rects for v in r))
 return cfg,rects,l.livs_r24_create((C.c_double*10)(*cfg),(C.c_double*4)(*starts),arr if rects else None,len(rects))
def ready(a,F):
 return all(a[j]>-.06 and abs(a[j+1])<.001 and a[j+2]>0 and a[j+3]<.01 and abs(a[j+2]-F[4+i]*9.81-a[j+4])<.1 and abs(a[j+5])<.12 and abs(a[j+6])<.005 and abs(a[j+7]+a[j+8])<.1 for i,j in enumerate((43,53)))
names=sys.argv[1:] or [p.name for p in sorted((R/'contract/evidence').glob('*24')) if p.is_dir() and not p.name.startswith(('initial','r24-')) and (p/'trace.jsonl').is_file() and (p/'fixture.txt').is_file()]
total=restores=restored=0
for n in names:
 d=R/'contract/evidence'/n;F,rects,h=fixture(d);assert h;mass=F[3]/9.81;prev=st(h);states={0:prev};cmds={};cuts={};tick=qual=move=blocked=0
 lines=(d/'trace.jsonl').read_text().splitlines();last=None
 for i,s in enumerate(lines):
  r=json.loads(s);last=r;t=r['tick'];ck(n,'clock',r['clock']==[1,t,5832819600+24*t,5832819600] and r['actual_state'][0]==t,i)
  if r['advanced']:
   tick+=1;c=r['cmd'];cmds[t]=c;a=adv(h,c);states[t]=a;ck(n,'state92-byte-exact',pack(a)==pack(r['actual_state']),t)
   err(n,'beam-horizontal-x',mass*(a[66]-prev[66])*60-(a[68]+a[70]+a[76]),t)
   err(n,'beam-horizontal-z',mass*(a[67]-prev[67])*60-(a[69]+a[71]+a[77]),t)
   err(n,'beam-vertical',mass*(a[3]-prev[3])*60-(sum(a[5:9])-F[3]),t)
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
    if c[14+j]>0:ck(n,'horizontal-authority',r['move_rc'][j]==0 and r['observed_route']==0,t)
   for rx0,rz0,rx1,rz1 in rects:
    ck(n,'no-committed-beam-overlap',not(a[64]<rx1 and a[64]+a[40]>rx0 and a[65]-a[41]<rz1 and a[65]+a[41]>rz0),t)
   qual+=bool(a[91]);move+=bool(a[91]) and math.hypot(a[66],a[67])>.001;blocked+=a[86]>0
   if t in (1,180,360,600,1020,1100,1120,1300,1600,1799,2000,2399):cuts[t]=save(h)
   prev=a
  else:ck(n,'nonadvance-state',pack(r['actual_state'])==pack(prev) and t==tick,i)
 ck(n,'native-save',(d/'physical.bin').read_bytes()==save(h),tick);l.livs_r24_destroy(h)
 for t,b in cuts.items():
  q=ld(b);assert q;diff=0
  for k in range(t+1,tick+1):diff+=pack(adv(q,cmds[k]))!=pack(states[k]);restored+=1
  ck(n,'suffix-replay',diff==0,t,diff);l.livs_r24_destroy(q);restores+=1
 ledger=list(csv.DictReader((d/'render-ledger.tsv').open(),delimiter='\t'));ck(n,'render-ledger-exact',len(ledger)==tick+1 and all(int(r['world_q'])==5832819600+24*int(r['tick']) and pack([float(r['state'+str(k)])for k in range(92)])==pack(states[int(r['tick'])]) for r in ledger),tick)
 metrics[n]=dict(ticks=tick,qualified=qual,moving=move,blocked=blocked,final=list(prev),outcomes=[x['group'][6]for x in last['sessions']],routes=[x['route']for x in last['sessions']],groups=[x['group']for x in last['sessions']]);total+=tick
 print(n,'done',tick,metrics[n]['outcomes'],flush=True)
if not sys.argv[1:]:
 def tr(n):return [json.loads(x)for x in (R/'contract/evidence'/n/'trace.jsonl').read_text().splitlines()]
 for n in ['blocked24','hold-only24','no-consent24','weak24','withdraw24']:ck(n,'no-invalid-outcome',not any(metrics[n]['outcomes']),0)
 for n in ['main24','diagonal24','interrupt24','wrong-authority24']:ck(n,'actual-outcome',metrics[n]['outcomes']==[240050],0)
 ck('new-session24','fresh-outcomes',metrics['new-session24']['outcomes']==[240050,240060] and abs(metrics['new-session24']['final'][64]-.8)<.005,0)
 ck('new-session24','old-contact-denied',any(x['action']=='X' and x['rc']<0 for x in tr('new-session24')),1800)
 z=tr('interrupt24');p=[x for x in z if x['action']=='P']
 ck('interrupt24','actual-revision-sequence',[x['result'] for x in p]==['observed_clear','observed_unknown','observed_clear'],0)
 ck('interrupt24','no-active-motion-authority-during-unknown',all(x['cmd'][14:16]==[0,0] for x in z if x['advanced'] and 1120<x['tick']<=1300),0)
 ck('interrupt24','passive-drift-then-stop',p[2]['actual_state'][64]>p[1]['actual_state'][64] and abs(p[2]['actual_state'][66])<1e-6,1300,[p[1]['actual_state'][64],p[2]['actual_state'][64]])
 ck('weak24','same-actual-displacement-no-valid-support',abs(metrics['main24']['final'][64]-metrics['weak24']['final'][64])<1e-7 and metrics['weak24']['moving']==0,1800)
 ck('blocked24','no-moving-force',metrics['blocked24']['moving']==0 and metrics['blocked24']['final'][90]==0,0)
res=dict(scope='independent native command replay; physically limited 92 state proxy, no anatomy',cases=len(names),ticks=total,restores=restores,restored_ticks=restored,checks=dict(counts),passed=sum(counts.values())-len(failed),failed=len(failed),failures=failed,residual=residual,metrics=metrics)
output=P/('CROSS-CARRY-INITIAL.json' if sys.argv[1:] else 'CROSS-CARRY.json');output.write_text(json.dumps(res,ensure_ascii=False,indent=2)+'\n');print(res['passed'],res['failed'],residual,flush=True)
