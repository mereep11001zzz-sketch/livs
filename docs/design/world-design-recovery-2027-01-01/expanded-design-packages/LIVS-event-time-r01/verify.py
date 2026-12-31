import csv,json,hashlib,math
from pathlib import Path
from fractions import Fraction as F
P=Path(__file__).parent
def read(n):return list(csv.DictReader((P/n).open(),delimiter='\t'))
def write(n,rows):
 with (P/n).open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
def ceilm15(x):return 15*math.ceil(x/15)
fmt={r['id']:r for r in read('formats.tsv')}
days=read('event-days.tsv')
assert len(fmt)==36 and len(days)==28
rates=[F(43200,365),120,150,165,180,185,195,210,216,222,240,270]
# Format schedule world window necessity: no audio/sport/action speeding.
unit=[]
for x in fmt.values():
 w=F(x['nominal_world_window_min'])
 for variant,k in [('短','real_low_min'),('標準','real_typ_min'),('長','real_high_min')]:
  p=F(x[k])
  for D in rates:
   real_capacity=w*D/1440
   actual_world=p*1440/D
   unit.append(dict(id=x['id'],group=x['group'],name=x['name'],variant=variant,day_real_min=round(float(D),6),content_real_min=float(p),nominal_window_world_min=int(w),actual_elapsed_world_min=round(float(actual_world),6),rounded_up_world_reservation_min=ceilm15(actual_world),duration_min_day_for_nominal=round(float(p*1440/w),6),fits_nominal_window=actual_world<=w,unused_real_min_if_nominal=round(float(real_capacity-p),6),status='candidate_content_duration_not_measured'))
write('format-window-comparison.tsv',unit)
# Travel anchor from previous transport comparison exact Hstrict geometry candidate and assumed speed/terminal wait.
jr=next(r for r in read('source/journey-time-comparison.tsv') if r['pair']=='P08' and r['mode']=='highspeed_rail' and r['day_real_min']=='185' and r['physical_speed_factor']=='1.0')
trip_physical=F(jr['motion_real_min'])+F(jr['terminal_and_access_real_min'])
trip_w_wait=F(jr['waiting_world_min'])
assert abs(float(trip_physical+trip_w_wait*185/1440)-float(jr['total_real_min']))<.002
results=[]
for x in days:
 q=fmt[x['format']];other=F(x['other_world_h'])*60;free=F(x['free_real_min'])
 for factor in (F(4,5),F(1),F(6,5)):
  core=F(q['real_typ_min'])*factor
  for D in rates:
   if x['id']=='D14':
    pre=post=trip_physical*factor+trip_w_wait*D/1440
   else:
    pre=F(x['outside_pre_real_min'])*factor;post=F(x['outside_post_real_min'])*factor
   actualw=core*1440/D
   fixed=F(q['nominal_world_window_min'])
   flex=ceilm15(actualw)
   remaining=F(D)-pre-post-core-other*D/1440
   remaining_booked=F(D)-pre-post-flex*D/1440-other*D/1440
   actual_fit=remaining>=free
   booked_fit=remaining_booked>=free
   fixed_fit=actualw<=fixed and F(D)-pre-post-(fixed+other)*D/1440>=free
   results.append(dict(id=x['id'],group=x['group'],name=x['name'],format=x['format'],role=x['role'],schedule=x['candidate_schedule'],factor=float(factor),day_real_min=round(float(D),6),pre_real_min=round(float(pre),6),post_real_min=round(float(post),6),content_real_min=round(float(core),6),content_world_min=round(float(actualw),6),nominal_world_min=float(fixed),flex_world_reservation_min=flex,other_world_h=float(other/60),free_real_after_actual=round(float(remaining),6),free_real_after_flex_reserved=round(float(remaining_booked),6),desired_free_real_min=float(free),fits_with_actual_released_time=actual_fit,fits_with_rounded_booking=booked_fit,fits_with_original_nominal_slot=fixed_fit,status='synthetic_event_budget_no_operating_claim'))
write('event-day-comparison.tsv',results)
rate=[]
for D in rates:
 for f in (0.8,1.0,1.2):
  z=[r for r in results if r['factor']==f and abs(r['day_real_min']-float(D))<1e-5]
  ordinary=[r for r in z if r['schedule']=='日常'];long=[r for r in z if r['schedule']=='長い日'];multi=[r for r in z if r['schedule']=='複数日']
  fit=lambda g,k:sum(r[k] for r in g)
  rate.append(dict(day_real_min=round(float(D),6),factor=f,year_real_days=round(float(F(D)*365/1440),6),ordinary_total=len(ordinary),ordinary_flex_fit=fit(ordinary,'fits_with_rounded_booking'),ordinary_fixed_fit=fit(ordinary,'fits_with_original_nominal_slot'),long_total=len(long),long_flex_fit=fit(long,'fits_with_rounded_booking'),long_fixed_fit=fit(long,'fits_with_original_nominal_slot'),multiday_total=len(multi),multiday_actual_span_not_forced_into_day=True,all_one_day_total=len(ordinary)+len(long),all_one_day_flex_fit=fit(ordinary+long,'fits_with_rounded_booking'),all_one_day_fixed_fit=fit(ordinary+long,'fits_with_original_nominal_slot'),scope='synthetic_not_product_test'))
write('event-rate-score.tsv',rate)
# Chapter detail links (eight relevant groups: 18/19/20/21/26/27/28/32), preserve original primary mapping.
src=read('source/detail-time-crosswalk.tsv')
maps={l.split()[0]:l.split()[1:] for l in (P/'detail-map.txt').read_text().splitlines()}
links=[]
for ch,ids in maps.items():
 rs=[r for r in src if r['chapter']==ch]
 assert len(rs)==len(ids),(ch,len(rs),len(ids))
 for r,ref in zip(rs,ids):
  q=fmt[ref]
  links.append(dict(detail_id=r['detail_id'],chapter=ch,adopted_detail=r['adopted_detail'],representative_time_format=ref,representative_unit=q['name'],low_real_min=q['real_low_min'],typical_real_min=q['real_typ_min'],high_real_min=q['real_high_min'],status='supplemental_representative_slice_not_full_scope_or_adopted_duration'))
write('detail-event-time-links.tsv',links)
# Venue tests: strict 18:00-22:00 window, one stage; actual duration, turnaround and audience attendance are separate.
venue=[]
for D in rates:
 for case,segments in [
 ('一幕30分',[30]),('一幕60分',[60]),('二幕15分ずつ（転換3分）',[15,3,15]),
 ('90分作品（転換なし）',[90]),('競技15分＋準備5分＋次試合15分',[15,5,15]),
 ('二つの12分議題＋4分休憩',[12,4,12])]:
  minutes=sum(segments)
  required=F(minutes)*1440/D
  available=F(D)*240/1440
  venue.append(dict(case=case,day_real_min=round(float(D),6),fixed_window_18_22_world_min=240,actual_real_min=minutes,window_real_min=round(float(available),6),required_world_min=round(float(required),6),fits_one_stage=required<=240,extra_world_min=round(float(max(0,required-240)),6),status='synthetic_one_stage_exclusive_use'))
write('venue-window-test.tsv',venue)
# Atomic/role assertions for representative bookings: no collision or false attendance from reservation.
checks=[]
def check(name,condition):
 assert condition,name
 checks.append(name)
# One stage capacity and exact adjacent intervals, no double allocation. Partial attendance distinct.
def compatible(slots):
 s=sorted(slots)
 return all(s[i][1]<=s[i+1][0] for i in range(len(s)-1))
check('adjacent_stage_slots',compatible([(0,60),(60,120)]))
check('overlap_rejected',not compatible([(0,70),(60,120)]))
check('separate_stage_can_overlap',all(compatible(x) for x in [[(0,70)],[(60,120)]]))
def attendance(reserved,checked_in,duration,completed):
 return bool(reserved and checked_in and duration>0),bool(reserved and checked_in and duration>0 and completed)
check('booking_only_not_attendance',attendance(True,False,0,False)==(False,False))
check('early_exit_partial',attendance(True,True,5,False)==(True,False))
check('cancelled_no_performance',attendance(True,False,0,False)==(False,False))
check('performed_complete',attendance(True,True,30,True)==(True,True))
def at(r,case):return next(x for x in venue if x['day_real_min']==r and x['case']==case)
check('30mins_fit_3h05',at(185,'一幕30分')['fits_one_stage'])
check('60mins_not_fit_4worldh',not at(185,'一幕60分')['fits_one_stage'])
check('two_15min_turnaround_no_fit',not at(185,'二幕15分ずつ（転換3分）')['fits_one_stage'])
check('two_12min_with_break_fit',at(185,'二つの12分議題＋4分休憩')['fits_one_stage'])
check('fixed_90min_content_unchanged_across_rates',all(r['actual_real_min']==90 for r in venue if r['case']=='90分作品（転換なし）'))
# Independent world clock shift does not alter actual original content length or game rule timer.
check('travel_same_source_physical_wait_split',abs(float(trip_physical+trip_w_wait*185/1440)-float(jr['total_real_min']))<.002)
assert len(unit)==len(fmt)*len(rates)*3 and len(results)==28*12*3 and len(links)==72
audit={'formats':len(fmt),'groups':4,'format_window_cases':len(unit),'day_scenarios':len(days),'event_day_cases':len(results),'candidate_rates':len(rates),'detail_reference_rows':len(links),'exclusive_venue_cases':len(venue),'synthetic_invariants_passed':len(checks),'invariants':checks,'source_hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((P/'source').iterdir())},'actual_works_games_ai_product_tests':0,'production_authorization':False,'world_clock_adopted':False}
(P/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n')
print(audit)
