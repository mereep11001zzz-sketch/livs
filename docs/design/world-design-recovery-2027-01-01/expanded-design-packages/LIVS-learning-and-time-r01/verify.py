from fractions import Fraction as F
from pathlib import Path
from dataclasses import dataclass,field
import csv,json,hashlib,math
P=Path(__file__).parent
def read(name):return list(csv.DictReader((P/name).open(),delimiter='\t'))
def write(name,rs):
    with (P/name).open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rs[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rs)
rates=[F(720*60,365),120,150,165,180,185,195,240]
# A candidate comparison assumes all listed time in one world day, with no obligatory sleep wait.
timing=[];scores=[]
for x in read('timing-inputs.tsv'):
    t=int(x['manual_minutes']);a=F(x['scheduled_world_hours']);reserve=int(x['reserve_real_minutes'])
    limit=F(t+reserve)/(1-a/24)
    for rate in rates:
        free=F(rate)*(1-a/24)-t
        timing.append(dict(id=x['id'],scenario=x['name'],category=x['category'],real_minutes_per_world_day=round(float(rate),6),manual_real_minutes=t,scheduled_real_minutes=round(float(F(rate)*a/24),6),free_real_minutes=round(float(free),6),desired_free_real_minutes=reserve,min_real_minutes_per_world_day=round(float(limit),6),pass_budget=free>=reserve))
write('timing-results.tsv',timing)
for r in rates:
    z=[q for q in timing if abs(q['real_minutes_per_world_day']-float(r))<1e-5]
    o=[q for q in z if q['category']=='ordinary'];e=[q for q in z if q['category']=='extended']
    dur=F(r)*365/1440
    scores.append(dict(real_minutes_per_world_day=round(float(r),6),world_1_year_real_days=round(float(dur),6),age18_real_years=round(float(dur*18/365),6),world_hours_per_2h_session=round(float(F(120)*24/r),6),year_direct_hours_2h_per_real_day_continuous_world=round(float(dur*2),6),year_real_days_when_only_2h_per_real_day_running=round(float(F(r)*365/120),6),ordinary_pass=sum(q['pass_budget'] for q in o),ordinary_total=len(o),extended_pass=sum(q['pass_budget'] for q in e),extended_total=len(e),multiday_scope_not_required_for_single_day=True,scope='illustrative_assumptions_not_measured'))
write('timing-score.tsv',scores)
# Daily login fixed real time. Civil time overlap is not a claim that venue/staff exists.
windows={'morning_mentor':(9*60,11*60),'afternoon_mentor':(14*60,16*60),'shop':(10*60,18*60),'night_event':(21*60,23*60)}
phase=[]
for r in rates:
    jump=F(1440)*1440/r
    session=F(120)*1440/r
    start=F(20*60)
    origin_mod=jump%1440
    period=origin_mod.denominator*1440//math.gcd(origin_mod.numerator,origin_mod.denominator*1440) if origin_mod else 1
    assert (jump*period)%1440==0
    hits={k:0 for k in windows};full={k:0 for k in windows}
    for d in range(30):
        s=(start+d*jump)%1440;end=s+session
        for k,(lo,hi) in windows.items():
            spans=[(lo+i*1440,hi+i*1440) for i in (-1,0,1,2)]
            if any(max(s,l)<min(end,h) for l,h in spans):hits[k]+=1
            if any(s<=l and h<=end for l,h in spans):full[k]+=1
    phase.append({'day_real_minutes':round(float(r),6),'distinct_daily_start_phases':period,'daily_phase_delta_world_hours':round(float(origin_mod/60),6),'session_world_hours':round(float(session/60),6),**{k+'_any_overlap_days_30':hits[k] for k in windows},**{k+'_full_window_days_30':full[k] for k in windows},'assumed_initial_world_time':'20:00','scope':'continuous_world_fixed_daily_login_2h'})
write('login-window-sensitivity.tsv',phase)
# Narrow artificial semantic check: no real driving/stunt/other hazardous procedure.
# Unit is a candidate normalized evidence score, not validated skill formula.
@dataclass
class Individual:
    ident:str
    skill:dict=field(default_factory=dict)
    knowledge:set=field(default_factory=set)
    evidence:set=field(default_factory=set)
    passed:set=field(default_factory=set)
    confidence:dict=field(default_factory=dict)
def learn(l,e):
    # unique commit-level effect identity
    if e['id'] in l.evidence:return 'duplicate'
    if not e.get('committed') or not e.get('world_active',True) or e.get('actor')!=l.ident:return 'no_actor_result'
    if e['kind']=='observe':
        if not e.get('perceived'):return 'unseen'
        l.knowledge.add(e['topic']);l.evidence.add(e['id']);return 'knowledge'
    if e['kind']=='practice':
        if not e.get('attempt') or e.get('actual_physical_seconds',0)<=0 or not e.get('valid_context'):return 'no_practice'
        if e.get('role')!='performer':return 'not_performer'
        # assisted correct work differs from independent ability. Credit only channels evidenced.
        key=e['skill']+('/assisted' if e.get('aid') else '/independent')
        old=l.skill.get(key,F(0))
        quality=F(str(e['quality']))
        attempts=F(e['attempt'])
        # same real physical attempt and outcome => same gain at any approved calendar pace.
        gain=(1-old)*min(F(1,10),attempts*quality/100)
        l.skill[key]=old+gain
        if e.get('evaluated') and not e.get('aid') and quality>=F(9,10):l.passed.add(e['skill'])
        l.evidence.add(e['id']);return 'practice'
    return 'other'
def sample(id='e1',**kw):
    e=dict(id=id,committed=True,actor='a',kind='practice',role='performer',attempt=4,actual_physical_seconds=90,valid_context=True,skill='cloth-workshop',quality=F(3,4),aid=False,evaluated=False)
    e.update(kw);return e
checks=[]
def check(n,fn):
    assert fn(),n;checks.append(n)
a=Individual('a');base=sample()
check('booking_without_attendance',lambda:learn(a,sample('book',attempt=0))=='no_practice' and not a.skill)
check('candidate_not_committed',lambda:learn(a,sample('plan',committed=False))=='no_actor_result')
check('observed_topic_no_procedural_credit',lambda:learn(a,sample('observe',kind='observe',perceived=True,topic='cloth'))=='knowledge' and not a.skill)
check('ui_translation_not_liv_knowledge',lambda:learn(a,sample('translated',kind='observe',perceived=False,topic='foreign-language-ui'))=='unseen' and 'foreign-language-ui' not in a.knowledge)
check('world_paused_no_practice',lambda:learn(a,sample('paused',world_active=False))=='no_actor_result' and not a.skill)
check('unseen_cannot_learn',lambda:learn(a,sample('unseen',kind='observe',perceived=False,topic='other'))=='unseen' and 'other' not in a.knowledge)
check('passenger_not_driver',lambda:learn(a,sample('passenger',role='observer'))=='not_performer')
check('different_actor_no_credit',lambda:learn(a,sample('other',actor='b'))=='no_actor_result')
check('real_practice',lambda:learn(a,base)=='practice' and a.skill['cloth-workshop/independent']>0)
previous=dict(a.skill)
check('duplicate_and_lod_same_event',lambda:learn(a,{**base,'lod':'coarse'})=='duplicate' and a.skill==previous)
check('assisted_not_unaided_mastery',lambda:learn(a,sample('aided',aid=True,quality=F(1),evaluated=True))=='practice' and 'cloth-workshop' not in a.passed and a.skill['cloth-workshop/independent']==previous['cloth-workshop/independent'])
check('independent_evaluated_result',lambda:learn(a,sample('test',quality=F(1),evaluated=True))=='practice' and 'cloth-workshop' in a.passed)
check('no_transfer_without_context',lambda:learn(a,sample('unknown',skill='other',valid_context=False))=='no_practice' and 'other/independent' not in a.skill)
# Same implementation of update for candidates: calendar elapsed metadata cannot increase practice gain.
gains=[]
for r in rates:
    l=Individual('a');e=sample(world_elapsed_seconds=float(F(90)*1440/r))
    assert learn(l,e)=='practice';gains.append(l.skill['cloth-workshop/independent'])
check('90_real_seconds_same_evidence_all_rates',lambda:len(set(gains))==1)
# deterministic save/reopen synthetic
def state(l):
    return dict(id=l.ident,skill={k:str(v) for k,v in l.skill.items()},knowledge=sorted(l.knowledge),evidence=sorted(l.evidence),passed=sorted(l.passed))
s=json.loads(json.dumps(state(a)))
restored=Individual(s['id'],{k:F(v) for k,v in s['skill'].items()},set(s['knowledge']),set(s['evidence']),set(s['passed']))
check('save_reopen_no_repeat_credit',lambda:learn(restored,base)=='duplicate' and state(restored)==s)
# Candidate choice demonstrates changing input/candidate affordance, not production intelligence.
def choose(options,preference,body):
    valid=[x for x in options if x['available'] and x['required']<=body]
    if not valid:return 'defer'
    return max(valid,key=lambda x:(preference.get(x['label'],0)-x['cost'],x['label']))['label']
opts=[{'label':'paint','available':True,'required':1,'cost':1},{'label':'sew','available':True,'required':2,'cost':2}]
check('different_individual_preference',lambda:choose(opts,{'paint':5,'sew':1},3)=='paint' and choose(opts,{'paint':1,'sew':6},3)=='sew')
check('closed_workshop_alternative',lambda:choose([opts[0],{**opts[1],'available':False}],{'sew':9},3)=='paint')
check('no_affordance_defer',lambda:choose(opts,{'sew':9},0)=='defer')
# 20 repeated attempts with fixed evidence produce diminishing candidate gains
l=Individual('a');delta=[];before=F(0)
for i in range(20):
    assert learn(l,sample('practice'+str(i)))=='practice'
    after=l.skill['cloth-workshop/independent'];delta.append(after-before);before=after
check('diminishing_return',lambda:all(delta[i]>delta[i+1] for i in range(len(delta)-1)))
check('bounded_skill',lambda:0<before<1)
checks_time=[]
for r in rates:
    assert F(r)*365/1440*1440==F(r)*365
    checks_time.append('year_rate_'+str(r))
for q in timing:
    assert q['pass_budget']==(q['free_real_minutes']>=q['desired_free_real_minutes'])
assert next(q for q in phase if q['day_real_minutes']==120)['distinct_daily_start_phases']==1
assert next(q for q in phase if q['day_real_minutes']==150)['distinct_daily_start_phases']==5
assert next(q for q in phase if q['day_real_minutes']==180)['distinct_daily_start_phases']==1
assert next(q for q in phase if q['day_real_minutes']==185)['distinct_daily_start_phases']==37
assert next(q for q in phase if q['day_real_minutes']==195)['distinct_daily_start_phases']==13
hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((P/'source').iterdir())}
audit={'synthetic_learning_cases':len(checks),'learning_checks':checks,'rate_cases':len(rates),'time_budget_comparisons':len(timing),'daily_login_window_comparisons':len(phase)*30*len(windows),'rate_90sec_same_gain':str(gains[0]),'repeated_gain_first':float(delta[0]),'repeated_gain_last':float(delta[-1]),'source_sha256':hashes,'production_authorization':False,'actual_liv_ai_measured':False,'actual_traffic_measured':False,'calendar_speed_approved':False}
(P/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(audit,ensure_ascii=False,indent=2))
