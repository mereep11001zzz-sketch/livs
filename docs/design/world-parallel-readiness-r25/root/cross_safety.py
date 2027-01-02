"""Independent replay of physical command trace, 108 state fields with impulse and authority checks; no full-body claim."""
from pathlib import Path
from collections import Counter
import ctypes as C,json,csv,hashlib,math,struct,sys
P=Path(__file__).resolve().parent;R=P.parent
l=C.CDLL(str(R/'cpu-physics/build/liblivs_safety.so'))
l.livs_r25_create.argtypes=[C.POINTER(C.c_double)]*3+[C.c_size_t];l.livs_r25_create.restype=C.c_void_p
l.livs_r25_step.argtypes=[C.c_void_p,C.POINTER(C.c_double)];l.livs_r25_state.argtypes=[C.c_void_p,C.POINTER(C.c_double)];l.livs_r25_destroy.argtypes=[C.c_void_p]
l.livs_r25_save.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t];l.livs_r25_save.restype=C.c_size_t;l.livs_r25_load.argtypes=[C.c_void_p,C.c_size_t];l.livs_r25_load.restype=C.c_void_p
counts=Counter();failed=[];residual={};metrics={}
def ck(n,k,b,t,detail=None):
 counts[k]+=1
 if not b:failed.append(dict(case=n,check=k,tick=t,detail=detail))
def err(n,k,v,t):
 residual[k]=max(residual.get(k,0),abs(v));ck(n,k,abs(v)<1e-7,t,v)
def st(h):
 a=(C.c_double*108)();assert l.livs_r25_state(h,a);return tuple(a)
def pack(a):return struct.pack('<108d',*a)
def adv(h,c):assert l.livs_r25_step(h,(C.c_double*17)(*c));return st(h)
def save(h):
 n=l.livs_r25_save(h,None,0);b=C.create_string_buffer(n);assert l.livs_r25_save(h,b,n)==n;return b.raw
def ld(b):return l.livs_r25_load(C.create_string_buffer(b),len(b))
def fixture(d):
 lines=[x.split() for x in (d/'fixture.txt').read_text().splitlines()]
 vals=list(map(float,next(x[1:]for x in lines if x[0]=='F')))
 cfg=[v/1000 if i<8 else v for i,v in enumerate(vals[:10])];starts=[v/1000 for v in vals[10:14]]
 rects=[[float(v)/1000 for v in x[1:]] for x in lines if x[0]=='R'];arr=(C.c_double*(4*len(rects)))(*(v for r in rects for v in r))
 return cfg,rects,l.livs_r25_create((C.c_double*10)(*cfg),(C.c_double*4)(*starts),arr if rects else None,len(rects))
def ready(a,F):
 return all(a[j]>-.06 and abs(a[j+1])<.001 and a[j+2]>0 and a[j+3]<.01 and abs(a[j+2]-F[4+i]*9.81-a[j+4])<.1 and abs(a[j+5])<.12 and abs(a[j+6])<.005 and abs(a[j+7]+a[j+8])<.1 for i,j in enumerate((43,53)))
names=sys.argv[1:] or [p.name for p in sorted((R/'contract/evidence').glob('*25')) if p.is_dir() and not p.name.startswith(('initial','second','third','fourth','r25-')) and (p/'trace.jsonl').is_file() and (p/'fixture.txt').is_file()]
total=restores=restored=0
for n in names:
 d=R/'contract/evidence'/n;F,rects,h=fixture(d);assert h;mass=F[3]/9.81;prev=st(h);states={0:prev};cmds={};cuts={};tick=qual=move=blocked=0
 lines=(d/'trace.jsonl').read_text().splitlines();last=None
 for i,s in enumerate(lines):
  r=json.loads(s);last=r;t=r['tick'];ck(n,'clock',r['clock']==[1,t,5832819600+24*t,5832819600] and r['actual_state'][0]==t,i)
  if r['advanced']:
   tick+=1;c=r['cmd'];cmds[t]=c;a=adv(h,c);states[t]=a;ck(n,'state108-byte-exact',pack(a)==pack(r['actual_state']),t)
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
 ck(n,'native-save',(d/'physical.bin').read_bytes()==save(h),tick);l.livs_r25_destroy(h)
 for t,b in cuts.items():
  q=ld(b);assert q;diff=0
  for k in range(t+1,tick+1):diff+=pack(adv(q,cmds[k]))!=pack(states[k]);restored+=1
  ck(n,'suffix-replay',diff==0,t,diff);l.livs_r25_destroy(q);restores+=1
 ledger=list(csv.DictReader((d/'render-ledger.tsv').open(),delimiter='\t'));ck(n,'render-ledger-exact',len(ledger)==tick+1 and all(int(r['world_q'])==5832819600+24*int(r['tick']) and pack([float(r['state'+str(k)])for k in range(108)])==pack(states[int(r['tick'])]) for r in ledger),tick)
 metrics[n]=dict(ticks=tick,qualified=qual,moving=move,blocked=blocked,final=list(prev),outcomes=[x['group'][6]for x in last['sessions']],routes=[x['route']for x in last['sessions']],groups=[x['group']for x in last['sessions']]);total+=tick
 print(n,'done',tick,metrics[n]['outcomes'],flush=True)
if not sys.argv[1:]:
 def tr(n):return [json.loads(x) for x in (R/'contract/evidence'/n/'trace.jsonl').read_text().splitlines()]
 for n in ['main25','diagonal25','protect25']:ck(n,'actual-outcome',metrics[n]['outcomes']==[250050],0)
 for n in ['blocked25','weak25','no-consent25','hold-only25','withdraw25','protect-no-command25']:ck(n,'no-invalid-outcome',not any(metrics[n]['outcomes']),0)
 for n in ['weak25','blocked25','no-consent25']:
  rr=tr(n);ck(n,'no-unsupported-lift-or-drive',all(x['cmd'][5]==0 and x['cmd'][11]==0 and x['cmd'][14]==0 and x['cmd'][15]==0 for x in rr),0)
  ck(n,'actual-stays-on-bench',metrics[n]['final'][1]<.72 and metrics[n]['final'][90]==0,0)
 for n in ['withdraw25','protect-no-command25']:
  rr=tr(n);ck(n,'unsafe-latched',rr[-1]['sessions'][-1]['safety'][5]==5 and rr[-1]['sessions'][-1]['safety'][11]==1,0)
 z=tr('protect25');Pseq=[x for x in z if x['action']=='P']
 ck('protect25','real-route-revisions',[x['observed_route'] for x in Pseq]==[0,2,0],0)
 H=[x for x in z if x['advanced'] and 1120<x['tick']<=1600];settled=next(i for i,x in enumerate(H) if x['lowered']);pre=H[:settled+1]
 ck('protect25','continuous-brake-then-lower',sum(x['mode']==2 for x in pre)==8 and sum(x['mode']==3 for x in pre)==143 and all(x['mode'] in (2,3) and x['safety_sample']==0 for x in pre),0)
 ck('protect25','bounded-full-protective-episode',all(x['down_mm_s']<=120 and x['impact_proxy_uJ']<=150000 and x['work_uJ']<=0 and x['mode']!=1 for x in H),0)
 ck('protect25','fresh-resume-after-lower',z[-1]['sessions'][-1]['safety'][10]==1 and z[-1]['sessions'][-1]['safety'][11]==0 and z[-1]['sessions'][-1]['safety'][13]==1,0)
 old=tr('second-protect25');oldH=[x for x in old if x['advanced'] and 1120<x['tick']<=1600]
 ck('second-protect25','historical-unsafe-fall-retained',max(x['down_mm_s']for x in oldH)>2000 and max(x['impact_proxy_uJ']for x in oldH)>30000000 and old[-1]['sessions'][-1]['group'][6]==250050,0)
 metrics['protect25']['protective_episode']=dict(brake_ticks=sum(x['mode']==2 for x in pre),lower_ticks=sum(x['mode']==3 for x in pre),peak_down_mm_s=max(x['down_mm_s']for x in H),peak_impact_uJ=max(x['impact_proxy_uJ']for x in H),work_uJ=sum(x['work_uJ']for x in H),final_safety=z[-1]['sessions'][-1]['safety'])
res=dict(scope='independent native command replay; physically limited 108 state proxy, no anatomy',cases=len(names),ticks=total,restores=restores,restored_ticks=restored,checks=dict(counts),passed=sum(counts.values())-len(failed),failed=len(failed),failures=failed,residual=residual,metrics=metrics)
output=P/('CROSS-SAFETY-INITIAL.json' if sys.argv[1:] else 'CROSS-SAFETY.json');output.write_text(json.dumps(res,ensure_ascii=False,indent=2)+'\n');print(res['passed'],res['failed'],residual,flush=True)
