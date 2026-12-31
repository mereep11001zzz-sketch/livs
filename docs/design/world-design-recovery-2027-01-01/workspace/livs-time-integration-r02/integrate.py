from pathlib import Path
from fractions import Fraction as F
from math import ceil
from collections import defaultdict
import csv,json,hashlib
P=Path(__file__).resolve().parent; ROOT=P.parent
def read(folder,name,sep='\t'):return list(csv.DictReader((ROOT/folder/name).open(encoding='utf-8'),delimiter=sep))
def put(name,rows):
 with (P/name).open('w',encoding='utf-8',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
def n(x):return round(float(x),6)
def tf(s):return s=='True'
def tm(s):h,m=map(int,s.split(':'));return 60*h+m
S=read('livs-all-time-r01','scenarios.tsv');L=read('livs-life-time-r01','daily-scenarios.tsv');E=read('livs-event-time-r01','event-days.tsv');formats={r['id']:r for r in read('livs-event-time-r01','formats.tsv')};T=read('livs-learning-time-r01','timing-inputs.tsv');A=read('livs-transport-time-r01','daily-access.tsv');modes={r['id']:r for r in read('livs-transport-time-r01','mode-inputs.tsv')}
assert len(S)==42 and len(L)==15 and len(E)==28 and len(formats)==36 and len(A)==12
# all rates on a 1-real-minute grid, plus exact 30-real-day year.
rates=[F(43200,365)]+[F(x) for x in range(120,271)]
factor=[F(4,5),F(1),F(6,5)]
Sbase=[r for r in S if r['id'].startswith('S')];Lbase=[r for r in L if r['id'] not in ['L06','L08']]
Ebase=[r for r in E if r['candidate_schedule']!='複数日']
def chapter(r,D,k):
 M=F(r['outside_elapsed_min'])*k;B=F(r['reserved_world_h']);R=F(r['free_real_min']);I=F(r['inside_attention_min'])*k;H=F(r['inside_slot_world_h'])
 return D*(1-B/24)-M>=R and (H==0 or D*H/24>=I)
def life(r,D,k):
 start,begin,end=map(tm,[r['anchor_w'],r['appointment_start_w'],r['appointment_end_w']]);finish=start+1440
 pre=F(r['before_elapsed_real_min'])*k;inside=F(r['inside_attention_real_min'])*k;post=F(r['after_elapsed_real_min'])*k
 a=F(begin-start)*D/1440-pre;b=F(r['inside_slot_world_min'])*D/1440-inside;c=F(finish-end)*D/1440-post
 rest=F(r['optional_rest_world_h'])*D/24;R=F(r['desired_free_after_real_min'])
 return (a>=0 and b>=0 and c>=R,a>=0 and b>=0 and c-rest>=R,a>=0 and b>=0 and c-rest>=0,a,b,c)
def ev(r,D,k):
 fmt=formats[r['format']];core=F(fmt['real_typ_min'])*k;other=F(r['other_world_h'])*60;free=F(r['free_real_min']);fixed=F(fmt['nominal_world_window_min']);actual=core*1440/D;flex=15*ceil(actual/15)
 pre=F(r['outside_pre_real_min'])*k;post=F(r['outside_post_real_min'])*k
 # Ebase only: long-distance multiday D14 excluded explicitly.
 assert r['id']!='D14'
 return (D-pre-post-F(flex+other)*D/1440>=free, actual<=fixed and D-pre-post-(fixed+other)*D/1440>=free,D-pre-post-core-other*D/1440>=free)
# corrected historical learning test: T02 had magically shortened 30-minute physical commute;
# exact same 78 real min + 8 world h elapsed as T01, only attention changes. Don't count duplicate.
Tbase=[r for r in T if r['category'] in ['ordinary','extended'] and r['id']!='T02']
def teach(r,D,k):
 M=F(r['manual_minutes'])*k; B=F(r['scheduled_world_hours']); R=F(r['reserve_real_minutes'])
 return D*(1-B/24)-M>=R
def transport(r,D,k):
 speed=F(modes[r['mode']]['speed_kph']);travel=(F(r['distance_km'])*60/speed+F(r['physical_access_min'])+F(r['physical_other_min']))*k;wait=F(r['world_wait_min'])
 return (travel+10*k+wait*D/1440 <=150*D/1440,travel+wait*D/1440)
# phase period and overlap of fixed real 20:00 login, 2h session, starting world 20:00.
def login(D):
 j=F(1440,D); phase=j.denominator; dur=F(2880,D)
 hits=[0,0,0,0];windows=[(9,11),(14,16),(10,18),(21,23)]
 for i in range(30):
  start=(F(20)+i*j*24)%24;end=start+dur
  for idx,(lo,hi) in enumerate(windows):
   hits[idx]+=any(max(start,lo+24*w)<min(end,hi+24*w) for w in [-1,0,1,2])
 return phase,*hits
rows=[]
for D in rates:
 for k in factor:
  a=sum(chapter(r,D,k) for r in Sbase);b=sum(life(r,D,k)[0] for r in Lbase);c=sum(ev(r,D,k)[0] for r in Ebase);d=sum(ev(r,D,k)[1] for r in Ebase);t=sum(teach(r,D,k) for r in Tbase)
  e=sum(life(r,D,k)[1] for r in L);f=sum(life(r,D,k)[2] for r in L);tr=sum(transport(r,D,k)[0] for r in A)
  phase,am,pm,store,night=login(D)
  rows.append(dict(D=n(D),factor=n(k),year_real_days=n(D*365/1440),year_real_days_2h_running_only=n(D*365/120),age18_continuous_real_days=n(D*365*18/1440),age80_continuous_real_days=n(D*365*80/1440),real_min_world_hour=n(D/24),world_hours_in_2h=n(2880/D),chapter_fit=a,chapter_total=len(Sbase),life_fit=b,life_total=len(Lbase),event_flex_fit=c,event_fixed_fit=d,event_total=len(Ebase),learning_unique_fit=t,learning_unique_total=len(Tbase),regular_rest_free30_fit=e,regular_rest_only_fit=f,regular_rest_total=len(L),commute_fit=tr,commute_total=len(A),login_phase_count=phase,morning_mentor_overlap=am,afternoon_mentor_overlap=pm,shop_overlap=store,night_overlap=night,school_walk_km_with_10world_min_buffer=n(max(F(0),(80*D/1440-6*k))*F(9,120)),office_route_budget_real_min=n(150*D/1440-10*k),factory_2machines_8w_h_2min_upper_daily=n(D/3),scope='synthetic_design_comparison_no_product_pass'))
put('grid-score.tsv',rows)
index={(r['D'],r['factor']):r for r in rows};checks=0
for x in read('livs-all-time-r01','rate-score.tsv'):
 q=index[n(F(x['day_real_min'])),float(x['duration_factor'])];assert q['chapter_fit']==int(x['chapter_fit']),x;checks+=1
for x in read('livs-life-time-r01','rate-summary.tsv'):
 q=index[n(F(x['day_real_min'])),float(x['factor'])];assert q['life_fit']==int(x['base_fit']) and q['regular_rest_free30_fit']==int(x['regular_rest_plus_free30_fit']),x;checks+=1
for x in read('livs-event-time-r01','event-rate-score.tsv'):
 q=index[n(F(x['day_real_min'])),float(x['factor'])];assert q['event_flex_fit']==int(x['all_one_day_flex_fit']) and q['event_fixed_fit']==int(x['all_one_day_fixed_fit']),x;checks+=1
# precise breakpoints and highlighted integer candidates
gates=['chapter','life','event_flex','event_fixed','learning_unique']
threshold=[]
for k in factor:
 z=[r for r in rows if r['factor']==n(k)]
 for field,total in [('chapter_fit',32),('life_fit',13),('event_flex_fit',26),('event_fixed_fit',26),('learning_unique_fit',len(Tbase))]:
  valid=[r for r in z if r[field]==total];threshold.append(dict(factor=n(k),gate=field,first_grid_D=valid[0]['D'] if valid else None,total=total))
 v=[r for r in z if r['chapter_fit']==32 and r['life_fit']==13 and r['event_flex_fit']==26 and r['learning_unique_fit']==len(Tbase)]
 threshold.append(dict(factor=n(k),gate='joint',first_grid_D=v[0]['D'] if v else None,total='independent_gates_not_sum'))
put('thresholds.tsv',threshold)
# retain all original scenarios and explain failures, no average of overlapping tests.
selected=[n(F(43200,365)),120,150,165,180,182,183,184,185,195,210,216,217,218,219,220,221,222,240]
put('candidate-comparison.tsv',[q for q in rows if q['D'] in selected])
failure=[]
for D in [F(120),F(150),F(165),F(180),F(185),F(195),F(216),F(222)]:
 for k in [F(1),F(6,5)]:
  for r in Sbase:
   if not chapter(r,D,k):
    required=max((F(r['outside_elapsed_min'])*k+F(r['free_real_min']))/(1-F(r['reserved_world_h'])/24),24*F(r['inside_attention_min'])*k/F(r['inside_slot_world_h']) if F(r['inside_slot_world_h']) else F(0))
    failure.append(dict(D=n(D),factor=n(k),family='chapter',id=r['id'],name=r['name'],needed_day_real_min=n(required),before_slack_real_min='',inside_slack_real_min='',post_free_real_min='',reason='daily/inside slot time',status='candidate_not_measured'))
  for r in Lbase:
   ok,_,_,a,b,c=life(r,D,k)
   if not ok:failure.append(dict(D=n(D),factor=n(k),family='life',id=r['id'],name=r['name'],needed_day_real_min='',before_slack_real_min=n(a),inside_slack_real_min=n(b),post_free_real_min=n(c),reason=' / '.join(z for z,cond in [('arrival',a<0),('internal slot',b<0),('free 30',c<F(r['desired_free_after_real_min']))] if cond),status='candidate_not_measured'))
  for r in Ebase:
   if not ev(r,D,k)[0]:failure.append(dict(D=n(D),factor=n(k),family='event',id=r['id'],name=r['name'],needed_day_real_min='',before_slack_real_min='',inside_slack_real_min='',post_free_real_min='',reason='rounded booking leaves less than free30',status='candidate_not_measured'))
put('limiting-cases.tsv',failure)
# Separate 30-minute playable recovery comparison from optional regular-rest schedules,
# and derive changes for the +20% workload; these are explicit options, not automatic compression.
adapt=[]
for D in [F(165),F(180),F(185),F(195),F(216),F(222)]:
 for r in L:
  start,begin,end=map(tm,[r['anchor_w'],r['appointment_start_w'],r['appointment_end_w']])
  k=F(6,5);ok,_,_,a,b,c=life(r,D,k)
  # 15 world min arrival buffer. Earliest start before midnight not clipped, no claimed automatic fix.
  earlier=ceil(max(F(0),15-a*1440/D));inside=max(F(0),-b);free=max(F(0),F(r['desired_free_after_real_min'])-c)
  adapt.append(dict(D=n(D),id=r['id'],name=r['name'],high_load_fits=ok,earlier_departure_world_min_if_same_route_plus_buffer=earlier,reduce_or_defer_actual_work_real_min_if_same_slot=n(inside),or_extra_world_min_inside_slot=n(inside*1440/D),defer_after_routine_real_min_for_free30=n(free),status='alternatives_not_forced_or_automatic_pass'))
put('adaptation-cost.tsv',adapt)
# calendar, physical, and scheduled units per profile (no step-speed change)
profiles=read('livs-all-time-r01','profiles.tsv');units=[]
for r in profiles:
 for D in [F(120),F(150),F(165),F(185),F(216),F(222)]:
  units.append(dict(code=r['code'],unit=r['sample_unit'],D=n(D),real_low_min=r['active_low_min'],real_typ_min=r['active_typ_min'],real_high_min=r['active_high_min'],world_low_min=n(F(r['active_low_min'])*1440/D),world_typ_min=n(F(r['active_typ_min'])*1440/D),world_high_min=n(F(r['active_high_min'])*1440/D),elapsed_basis=r['elapsed_basis'],world_window=r['scheduled_world_window_candidate'],long_process=r['elapsed_long_process'],attention=r['attention_rule'],status='candidate'))
put('unit-conversion.tsv',units)
# P08 travel exact prior hypothetical physical duration and world wait recomputation
jr=read('livs-transport-time-r01','journey-time-comparison.tsv')
trips=[]
for r in [r for r in jr if r['pair']=='P08' and r['day_real_min']=='185' and r['physical_speed_factor']=='1.0' and r['total_real_min']]:
 for D in [F(120),F(150),F(165),F(185),F(216),F(222)]:
  physical=F(r['motion_real_min'])+F(r['terminal_and_access_real_min']); wait=F(r['waiting_world_min'])
  actual=physical+wait*D/1440
  trips.append(dict(D=n(D),pair=r['pair'],mode=r['mode'],route_km=r['route_km'],physical_real_min=n(physical),wait_world_min=n(wait),elapsed_real_min=n(actual),world_elapsed_h=n(actual*24/D),status='candidate_geometry_not_actual_service'))
put('trip-comparison.tsv',trips)
# Natural/industry/household: no dependence on render frame rate; same daily balance assumptions.
factory=read('livs-natural-industry-365-r01','finite-production.csv',',')
put('finite-production-compare.tsv',[x for x in factory if x['D'] in ['120','150','165','185','216','222'] and x['initial_stock']=='100' and x['year']=='3' and x['demand']=='50' and x['machines'] in ['2','3']])
# No automatic production endorsement. Prior sources and result hashes.
files=['livs-all-time-r01/'+f for f in ['scenarios.tsv','rate-score.tsv','profiles.tsv','detail-time-crosswalk.tsv','scope-time-crosswalk.tsv','audit.json']]+['livs-life-time-r01/'+f for f in ['daily-scenarios.tsv','rate-summary.tsv','life-milestones.tsv','audit.json']]+['livs-event-time-r01/'+f for f in ['event-days.tsv','formats.tsv','event-rate-score.tsv','detail-event-time-links.tsv','audit.json']]+['livs-learning-time-r01/'+f for f in ['timing-inputs.tsv','timing-score.tsv','audit.json']]+['livs-transport-time-r01/'+f for f in ['daily-access.tsv','mode-inputs.tsv','journey-time-comparison.tsv','audit.json']]+['livs-natural-industry-365-r01/'+f for f in ['global-demand.csv','finite-production.csv','checks.json','climate-3600.json','climate-1800.json','crop-diagnostic.csv','household-cash.csv','buffer-yearly.csv','receipt-control.csv']]+['livs-calendar-365-r01/'+f for f in ['calendar_spec.md','audit.json','months-2301.tsv']]
manifest={p:{'sha256':hashlib.sha256((ROOT/p).read_bytes()).hexdigest(),'bytes':(ROOT/p).stat().st_size} for p in files}
(P/'source-manifest.json').write_text(json.dumps(manifest,indent=2))
audit={'grid_candidates':len(rates),'factors':len(factor),'grid_rows':len(rows),'chapter_scenarios':len(Sbase),'life_base':len(Lbase),'event_single_day':len(Ebase),'learning_unique':len(Tbase),'local_commute_cases':len(A),'matched_prior_aggregate_rows':checks,'unit_profile_rows':len(units),'no_combined_percentage':True,'T02_corrected_duplicate_excluded':True,'product_test_count':0,'clock_adopted':False,'climate_acceptable':False,'production_authorization':False}
(P/'audit.json').write_text(json.dumps(audit,indent=2))
print(audit)
print(*threshold,sep='\n')
