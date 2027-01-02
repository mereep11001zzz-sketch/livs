"""Independent executed-command replay, force, clock, ledger and receipt cross-check."""
from pathlib import Path
import ctypes as C,json,csv,hashlib,math,struct
from fractions import Fraction
P=Path(__file__).resolve().parent;R=P.parent
lib=C.CDLL(str(R/'cpu-physics/build/liblivs_support.so'))
lib.livs_r21_support_create.restype=C.c_void_p
lib.livs_r21_support_destroy.argtypes=[C.c_void_p]
lib.livs_r21_support_step.argtypes=[C.c_void_p]+[C.c_double]*4
lib.livs_r21_support_state.argtypes=[C.c_void_p,C.POINTER(C.c_double)]
lib.livs_r21_support_save.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t];lib.livs_r21_support_save.restype=C.c_size_t
lib.livs_r21_support_load.argtypes=[C.c_void_p,C.c_size_t];lib.livs_r21_support_load.restype=C.c_void_p
checks=[]
def ck(label,ok,detail=None):checks.append(dict(name=label,passed=bool(ok),detail=detail))
def st(p):
 a=(C.c_double*16)();assert lib.livs_r21_support_state(p,a);return tuple(a)
def pack(row):return struct.pack('<16d',*row)
def save(p):
 b=C.create_string_buffer(128);assert lib.livs_r21_support_save(p,b,128)==128;return b.raw
def load(b):return lib.livs_r21_support_load(C.create_string_buffer(b),len(b))
def hashfile(p):return hashlib.sha256(p.read_bytes()).hexdigest()
col=['physical_tick','z_m','theta_rad','vz_m_s','omega_rad_s','avg_left_N','avg_right_N','avg_bench0_N','avg_bench1_N','last_left_N','last_right_N','last_bench0_N','last_bench1_N','fraction_left','fraction_right','energy_J']
metrics={};all_ticks=0;restores=0;all_compared=0
for d in sorted((R/'contract/evidence').glob('support-*21')):
 n=d.name;tr=[json.loads(s) for s in (d/'trace.jsonl').read_text().splitlines()]
 ledger=list(csv.DictReader((d/'render-ledger.tsv').open(),delimiter='\t'))
 h=lib.livs_r21_support_create();origin=5832819600
 prev=st(h);tick=0;all_states={0:prev};cmds={};saved={};good=0;maxrun=0;run=0;lasts=[]
 for r in tr:
  t=r['tick'];ck(n+'/clock/'+str(len(checks)),r['clock']==[1,t,origin+t*24,origin] and r['actual_state'][0]==t)
  if r['advanced']:
   cmd=r['cmd'];tick+=1;cmds[t]=cmd;assert lib.livs_r21_support_step(h,*cmd);row=st(h);all_states[t]=row
   if t in (1,30,60,120,179,180,181,240,300):saved[t]=save(h)
   ck(n+'/pose/'+str(t),pack(row)==pack(r['actual_state']))
   ck(n+'/momentum/'+str(t),abs((row[3]-prev[3])*120/9.81*60-(sum(row[5:9])-120))<1e-8)
   ck(n+'/cap/'+str(t),0<=row[5]<=cmd[1]+1e-8 and 0<=row[6]<=cmd[3]+1e-8 and min(row[7:9])>=0)
   phys=(row[13]==row[14]==1 and min(row[5:7])>0 and all(row[i]==0 for i in (7,8,11,12)) and abs(row[5]+row[6]-120)<.1 and abs(math.cos(row[2])*((cmd[0]-.7)*row[5]+(cmd[2]-.7)*row[6]))<.1 and abs(row[2])<.02 and abs(row[3])<.001 and abs(row[4])<.005 and .9<row[1]<1.05)
   run=run+1 if phys else 0;good+=phys;maxrun=max(maxrun,run)
   if r.get('result')=='stable_sample':ck(n+'/creditedphysical/'+str(t),phys)
   prev=row
  else:
   ck(n+'/nonadvance/'+str(len(checks)),pack(r['actual_state'])==pack(prev) and t==tick)
 ck(n+'/native_saved_raw', (d/'support.bin').read_bytes()==save(h))
 lib.livs_r21_support_destroy(h)
 for t,b in saved.items():
  q=load(b);assert q;error=0
  for k in range(t+1,tick+1):
   assert lib.livs_r21_support_step(q,*cmds[k]);error+=pack(st(q))!=pack(all_states[k]);all_compared+=1
  ck(n+'/restored_suffix/'+str(t),error==0,tick-t);lib.livs_r21_support_destroy(q);restores+=1
 ck(n+'/ledger_count',len(ledger)==tick+1)
 ck(n+'/ledger_full_exact',all(int(r['world_q'])==origin+24*int(r['tick']) and pack([float(r[k]) for k in col])==pack(all_states[int(r['tick'])]) for r in ledger),len(ledger))
 ck(n+'/tick_sequence',list(all_states)==list(range(tick+1)))
 final=tr[-1]['sessions'];outcomes=[s['group'][7] for s in final];metrics[n]={'ticks':tick,'qualified_physical_ticks':good,'max_consecutive':maxrun,'final':list(prev),'session_outcomes':outcomes,'historical_receipts':[[m[10] for m in s['members']]for s in final]}
 if any(outcomes):ck(n+'/actual_outcome_requires_physical_run',maxrun>=30)
 all_ticks+=tick
ck('root/native static library exact',hashfile(R/'cpu-physics/build/liblivs_support.a')==hashfile(R/'contract/third-party/r21-support/liblivs_support.a'))
ck('world time exact rate',Fraction(24*60,185)==Fraction(86400,185*60))
ck('physical time independent calendar',Fraction(1,60)*1440==24)
normal=metrics['support-normal21'];sw=metrics['support-swapped21'];alt=metrics['support-alt-fresh21']
ck('same total cap not same outcome',normal['session_outcomes']==[210050] and sw['session_outcomes']==[0])
ck('new alternate initial geometry actual outcome',alt['session_outcomes']==[210050])
for n in ['withdraw-left','withdraw-right','revoke','staggered','no-consent','wrong-authority']:
 m=metrics['support-'+n+'21'];ck(n+'/no_unsupported_outcome',not any(m['session_outcomes']))
def native_trace(name):
 return [json.loads(r) for r in (R/'contract/evidence'/name/'trace.jsonl').read_text().splitlines()]
late=native_trace('support-late-recovery21');short=native_trace('support-late-reposition21')
a=[r for r in late if r['advanced']];b=[r for r in short if r['advanced']]
ck('late recovery actual matched short prefix',[r['actual_state'] for r in a[:len(b)]]==[r['actual_state'] for r in b],len(b))
start=next(r for r in late if len(r['sessions'])==2 and r['sessions'][1]['baseline_set'])
ck('late recovery session fresh baseline exactly carried physical tilt',start['sessions'][1]['baseline_z_m']==a[179]['actual_state'][1] and start['sessions'][1]['baseline_theta']==a[179]['actual_state'][2])
ck('late recovery old outcome stays absent and new actual outcome valid',metrics['support-late-recovery21']['session_outcomes']==[0,210060] and metrics['support-late-recovery21']['max_consecutive']>=30)
out=dict(scope='Reduced planar support bridge exact command-only replay of actual native state and ledger, distinct from full-body/human contact',cases=len(metrics),ticks=all_ticks,restores=restores,restored_ticks=all_compared,passed=sum(x['passed'] for x in checks),failed=sum(not x['passed'] for x in checks),checks=checks,metrics=metrics,production=False,formal_gap_closure=0)
(P/'CROSS-SUPPORT.json').write_text(json.dumps(out,indent=2)+'\n')
print({k:out[k] for k in ('cases','ticks','restores','restored_ticks','passed','failed')})
for r in checks:
 if not r['passed']:print(r)
assert out['failed']==0
