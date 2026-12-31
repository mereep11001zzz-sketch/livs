from pathlib import Path
from fractions import Fraction as F
import csv,json,hashlib
P=Path(__file__).parent
def read(name):
 return list(csv.DictReader((P/name).open(),delimiter='\t'))
def write(name,rows):
 with (P/name).open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
def time(s):
 h,m=map(int,s.split(':'));return 60*h+m
def fmt(n):
 hour,minute=divmod(round(float(n)),60)
 return f'{hour%24:02d}:{minute:02d}'+(f'+{hour//24}日' if hour>=24 else '')
rates=[F(43200,365),120,150,165,180,185,195,210,216,222,240,270]
rows=read('daily-scenarios.tsv')
out=[]
for x in rows:
 start=time(x['anchor_w']);begin=time(x['appointment_start_w']);end=time(x['appointment_end_w']);finish=start+1440
 assert start<begin<end<=finish
 pre=F(x['before_elapsed_real_min']);post=F(x['after_elapsed_real_min']);inside=F(x['inside_attention_real_min']);slot=F(x['inside_slot_world_min']);rest=F(x['optional_rest_world_h'])*60
 assert 0<=F(x['before_attention_real_min'])<=pre and 0<=F(x['after_attention_real_min'])<=post and slot<=end-begin and slot>0
 for factor in [F(4,5),F(1),F(6,5)]:
  for D in rates:
   prew=pre*factor*1440/D;postw=post*factor*1440/D;innerw=inside*factor*1440/D
   slackpre=F(begin-start)-prew;slackslot=slot-innerw;slackpost=F(finish-end)-postw
   slackreal=slackpost*D/1440;restfree=(slackpost-rest)*D/1440
   # Post routine can be at any time after the appointment; 30-minute free slot conservatively counted after that routine.
   want=F(x['desired_free_after_real_min'])
   mins=max(pre*factor*1440/(begin-start),inside*factor*1440/slot,(post*factor+want)*1440/(finish-end))
   fits=slackpre>=0 and slackslot>=0 and slackreal>=want
   regfit=slackpre>=0 and slackslot>=0 and restfree>=0
   regfreefit=regfit and restfree>=want
   out.append(dict(id=x['id'],name=x['name'],factor=float(factor),day_real_min=round(float(D),6),required_day_real_min=round(float(mins),6),morning_arrival=fmt(start+prew),appointment_start=fmt(begin),appointment_end=fmt(end),after_tasks_complete=fmt(end+postw),morning_slack_world_min=round(float(slackpre),6),inside_slot_slack_world_min=round(float(slackslot),6),free_after_tasks_real_min=round(float(slackreal),6),free_after_optional_regular_rest_real_min=round(float(restfree),6),day_with_playable_recovery_and_free30_fits=fits,optional_regular_rest_itself_fits=regfit,optional_regular_rest_plus_free30_fits=regfreefit,scope='synthetic_player_agenda_not_health_or_implementation_claim'))
write('day-comparisons.tsv',out)
scores=[]
for D in rates:
 for k in [.8,1.,1.2]:
  q=[r for r in out if r['factor']==k and abs(r['day_real_min']-float(D))<1e-5]
  base=[r for r in q if r['id'] not in ['L06','L08']] # L06 stress/ L08 duplicate physical scenario
  scores.append(dict(day_real_min=round(float(D),6),factor=k,year_real_days=round(float(F(D)*365/1440),6),base_templates=len(base),base_fit=sum(r['day_with_playable_recovery_and_free30_fits'] for r in base),all_templates=len(q),all_fit=sum(r['day_with_playable_recovery_and_free30_fits'] for r in q),regular_rest_plus_free30_fit=sum(r['optional_regular_rest_plus_free30_fits'] for r in q),optional_regular_rest_only_fit=sum(r['optional_regular_rest_itself_fits'] for r in q),scope='synthetic_schedule'))
write('rate-summary.tsv',scores)
# Ensure manual/auto commute elapsed is identical; attention only differs.
for D in rates:
 for k in [.8,1.,1.2]:
  q=[r for r in out if r['factor']==k and abs(r['day_real_min']-float(D))<1e-5]
  m=next(r for r in q if r['id']=='L05');a=next(r for r in q if r['id']=='L08')
  for key in ('morning_arrival','after_tasks_complete','day_with_playable_recovery_and_free30_fits','free_after_tasks_real_min'):
   assert m[key]==a[key]
# count life calendar and player attendance, which are not the same
ms=[]
for D in rates:
 for r in read('life-milestones.tsv'):
  a=int(r['age_from']);b=int(r['age_to'])
  total=(b-a)*365*F(D)
  ms.append(dict(stage=r['stage'],age_from=a,age_to=b,day_real_min=round(float(D),6),duration_continuous_real_days=round(float(total/1440),6),age_to_continuous_real_days=round(float(b*365*F(D)/1440),6),direct_hours_if_every_real_day_play2h_world_runs_continuously=round(float(total/1440*2),6),elapsed_real_days_if_only2h_daily_world_running=round(float(total/120),6),experience=r['experience'],status=r['decision_status']))
write('age-stage-comparison.tsv',ms)
unit=[]
for D in rates:
 for r in read('unit-timing.tsv'):
  unit.append(dict(id=r['id'],name=r['name'],day_real_min=round(float(D),6),real_min_min=r['real_min_min'],real_min_typ=r['real_min_typ'],real_min_max=r['real_min_max'],typ_world_min_if_continuous=round(float(F(r['real_min_typ'])*1440/D),6),time_kind=r['time_kind'],status='provisional_not_fixed'))
write('unit-conversion.tsv',unit)
# week repeated blocks only, no assumption all countries follow these weeks.
weekly=[]
for D in rates:
 for name,world_h,days in [('児童モデル学校',6,5),('青少年モデル学校',7,5),('成人モデル勤務',8,5),('大学モデル授業',4,4),('自由業モデル工房',6,4),('週末自由日',0,2)]:
  weekly.append(dict(name=name,day_real_min=round(float(D),6),sample_days_per_week=days,world_hours_per_scheduled_day=world_h,real_minutes_per_week_for_scheduled_time=round(float(F(D)*days*world_h/24),6),not_mandatory_player_minutes=True))
write('weekly-time.tsv',weekly)
# daily fixed start night cross-date check, near and far route at 185
q=[r for r in out if r['factor']==1 and r['day_real_min']==185.0]
def by(id):return next(r for r in q if r['id']==id)
assert by('L05')['day_with_playable_recovery_and_free30_fits']
assert not by('L06')['day_with_playable_recovery_and_free30_fits']
assert by('L07')['day_with_playable_recovery_and_free30_fits']
assert by('L14')['appointment_end']=='06:00+1日'
# user wants exact duration count not actual physiology; 365d fixed, 1 month12, 7-day weekdays
assert len(rows)==15 and len(out)==15*12*3
audit={'scenario_rows':len(rows),'rates':len(rates),'duration_sensitivity':[0.8,1.0,1.2],'calendar_schedule_comparisons':len(out),'same_commute_elapsed_manual_vs_auto':len(rates)*3,'age_stage_rows':len(ms),'action_conversion_rows':len(unit),'weekly_rows':len(weekly),'regular_rest_duration_is_test_assumption':True,'source_sha256':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((P/'source').iterdir())},'product_tests':0,'production_authorization':False,'clock_rate_adopted':False}
(P/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n')
print(audit)
