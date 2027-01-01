"""LIVS candidate time bridge: exact adopted rate, 41 fixed representative
scheduling inputs, separate real action duration. Design oracle only."""
from pathlib import Path
import json,csv,hashlib,random
from fractions import Fraction
from collections import defaultdict,Counter
P=Path(__file__).parent
S=json.load(open(P/'time-standard.json'))
RATE=Fraction(S['clock_world_seconds_per_real_seconds']['numerator'],S['clock_world_seconds_per_real_seconds']['denominator'])
assert RATE==Fraction(288,37) and S['year_days']==365 and S['real_seconds_per_world_day']==11100
# Integer microsecond absolute values; per-branch remainder is part of snapshot.
class Clock:
 def __init__(self,world='world:fixture',branch='branch:fixture',us=0,remainder=0,revision=0):
  self.world=world;self.branch=branch;self.us=us;self.remainder=remainder;self.revision=revision
  assert isinstance(us,int) and us>=0 and 0<=remainder<RATE.denominator
 def advance(self,real_us,*,presence,all_offline_policy):
  assert isinstance(real_us,int) and not isinstance(real_us,bool) and real_us>=0
  assert isinstance(presence,int) and presence>=0 and all_offline_policy in {'stop','continue'}
  if presence==0 and all_offline_policy=='stop':return 0
  q,self.remainder=divmod(real_us*RATE.numerator+self.remainder,RATE.denominator)
  self.us+=q;self.revision+=1;return q
 def snapshot(self):return dict(world=self.world,branch=self.branch,us=self.us,remainder=self.remainder,revision=self.revision)
 def action_elapsed(self,real_us):return real_us # 1x; cannot advance global clock
 def jump_player(self,*args):return 'REFUSED_PERSONAL_TIME_JUMP'
def real_at(world_us): # smallest integer real_us with projected world_us >= target from zero
 return (world_us*RATE.denominator+RATE.numerator-1)//RATE.numerator
def fmt_frac(f):
 return {'numerator':f.numerator,'denominator':f.denominator,'decimal':float(f)}
def convert_min(m):return int(m)*60*10**6
def minute_to_real_budget(minutes):return Fraction(int(minutes)*60,1)/RATE
rows=list(csv.DictReader(open(P/'plan-input.tsv'),delimiter='\t'))
assert len(rows)==len({r['plan_row'] for r in rows})==41
by=defaultdict(list);out=[];checks=[]
def check(k,got,expected,kind='arithmetic'):
 checks.append({'name':k,'kind':kind,'expected':expected,'observed':got,'pass':got==expected})
for r in rows:
 st=int(r['requested_world_min']);dur=int(r['duration_min']);end=st+dur
 assert st>=0 and dur>0 and end<=1440
 s=convert_min(st);e=convert_min(end);rs=real_at(s);re=real_at(e)
 theoretical=minute_to_real_budget(dur);actual=(re-rs)/1e6
 z=dict(plan_id=r['plan_row'],actor=r['actor'],place=r['place'],action=r['action'],requested_world_min=st,planned_world_min=dur,scheduled_start_world_us=s,scheduled_end_world_us=e,relative_real_start_us=rs,relative_real_end_us=re,physical_time_budget_real_seconds=fmt_frac(theoretical),quantized_budget_us=re-rs,source_status=r['state'],actual_execution=False,actual_body_seconds=None,actual_consumption=None,remaining_input=r['missing'])
 out.append(z);by[r['actor']].append(z)
 check(r['plan_row']+'|start_ceil', (rs*RATE.numerator//RATE.denominator>=s and (rs==0 or (rs-1)*RATE.numerator//RATE.denominator<s)),True)
 check(r['plan_row']+'|end_ceil', (re*RATE.numerator//RATE.denominator>=e and (re==0 or (re-1)*RATE.numerator//RATE.denominator<e)),True)
 check(r['plan_row']+'|rounding_error_1us',abs(Fraction(re-rs,1_000_000)-theoretical)<Fraction(1,1_000_000),True)
overlap=[]
for actor,ps in sorted(by.items()):
 for i,x in enumerate(sorted(ps,key=lambda z:z['scheduled_start_world_us'])):
  for y in sorted(ps,key=lambda z:z['scheduled_start_world_us'])[i+1:]:
   if x['scheduled_start_world_us']<y['scheduled_end_world_us'] and y['scheduled_start_world_us']<x['scheduled_end_world_us']:overlap.append(dict(actor=actor,a=x['plan_id'],b=y['plan_id'],overlap_world_us=min(x['scheduled_end_world_us'],y['scheduled_end_world_us'])-max(x['scheduled_start_world_us'],y['scheduled_start_world_us'])))
# Partition invariance, real schedule availability, pause/continue, save/reopen,
# world identity separate. Does not prove OS timers, authoritative synchronization, or actual actions.
rng=random.Random(20270102)
for real in [0,1,36,37,38,1_000_000,11100*10**6,365*11100*10**6,11100*10**6+1234567]:
 single=Clock();single.advance(real,presence=1,all_offline_policy='stop')
 part=Clock()
 chunks=sorted({0,real,*[rng.randrange(real+1) for _ in range(50)]})
 for i,(a,b) in enumerate(zip(chunks,chunks[1:])):
  part.advance(b-a,presence=1,all_offline_policy='stop')
  if i%7==0:part=Clock(**part.snapshot())
 check('partition_'+str(real),[part.us,part.remainder],[single.us,single.remainder])
 check('exact_'+str(real),[single.us,single.remainder],list(divmod(real*RATE.numerator,RATE.denominator)))
a=Clock();a.advance(1,presence=1,all_offline_policy='stop');old=a.snapshot();a.advance(987654321,presence=0,all_offline_policy='stop');check('all_offline_stop_preserves_remainder',a.snapshot(),old)
a.advance(987654321,presence=0,all_offline_policy='continue');check('offline_continue', [a.us,a.remainder],list(divmod(987654322*RATE.numerator,RATE.denominator)))
b=Clock(**{**a.snapshot(),'branch':'branch:fork'});prior=a.snapshot();b.advance(11100*10**6,presence=1,all_offline_policy='stop');check('fork_unchanged_source',a.snapshot(),prior)
check('branch_distinct',b.branch!=a.branch,True)
check('personal_jump_reject',a.jump_player('sleep'), 'REFUSED_PERSONAL_TIME_JUMP')
prior=a.snapshot();check('action_1x',a.action_elapsed(1_000_000),1_000_000);check('action_function_not_global',a.snapshot(),prior)
# Half-open booking/actual completion boundary: acquisition prohibited at end;
# existing valid use may finish exactly at end if independently authorized.
def admit_acquire(t,s,e):return s<=t<e
def admit_complete(t,s,e,started,has_authorized_receipt):
 return has_authorized_receipt and started is not None and s<=started<e and started<=t<=e
for r in [q for q in out if q['plan_id'] in ['W131-PLAN-01','W131-PLAN-03','W131-PLAN-05']]:
 s,e=r['scheduled_start_world_us'],r['scheduled_end_world_us'];id=r['plan_id']
 for tag,t,exp in [('before',s-1,False),('start',s,True),('last',e-1,True),('end',e,False)]:
  check(id+' acquire '+tag,admit_acquire(t,s,e),exp,'boundary')
 for tag,when,started,receipt,exp in [('valid_end',e,s,True,True),('end_unstarted',e,None,True,False),('end_no_receipt',e,s,False,False),('late',e+1,s,True,False),('late_start',e,e,True,False)]:
  check(id+' complete '+tag,admit_complete(when,s,e,started,receipt),exp,'boundary')
 # Whole breakfast planned time budget equals 115.625 real seconds; actual duration unmeasured.
 check(id+' breakfast_budget',r['physical_time_budget_real_seconds']['decimal'],115.625)
summary={'scope':'design-only schedule and rational clock boundary; not a runtime/world authority','source_plans':len(out),'actors':len(by),'actions':len({r['action'] for r in out}),'world_rate':[RATE.numerator,RATE.denominator],'real_seconds_year':365*11100,'world_month_31_real_seconds':31*11100,'schedule_overlap_candidate_pairs':overlap,'breakfast_real_seconds':115.625,'wash_5worldmin_real_seconds':float(minute_to_real_budget(5)),'work_240worldmin_real_seconds':float(minute_to_real_budget(240)),'actual_executed_actions':0,'product_authorization':False,'checks':len(checks),'passed':sum(r['pass'] for r in checks),'failed':sum(not r['pass'] for r in checks)}
for n,v in [('TIME-PLAN-BUDGETS.json',out),('CLOCK-CHECKS.json',checks),('CLOCK-SUMMARY.json',summary)]: (P/n).write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n')
print(json.dumps(summary,ensure_ascii=False,indent=2)); assert all(c['pass'] for c in checks)
