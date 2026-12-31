import csv,json,hashlib,math
from fractions import Fraction as F
from pathlib import Path
P=Path(__file__).parent
def read(path):return [r for r in csv.DictReader((P/path).open(encoding='utf-8'),delimiter='\t') if any(v for v in r.values())]
def write(path,rows):
 with (P/path).open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
profiles={r['code']:r for r in read('profiles.tsv')}
maps={l.split()[0]:l.split()[1:] for l in (P/'mapping.txt').read_text().splitlines()}
depth=[r for r in read('source/depth-index.tsv') if r.get('詳細度ID','').startswith('DEP')]
scope=read('source/experience-groups.tsv')
cross=read('source/scope-crosswalk.tsv')
print('scope keys',list(scope[0]),'cross keys',list(cross[0]))
assert len(depth)==280 and len(set(r['詳細度ID'] for r in depth))==280
assert set(maps)=={f'{i:02d}' for i in range(1,33)}
out=[]
for ch,mp in maps.items():
 rs=[r for r in depth if r['章']==ch];assert len(rs)==len(mp)
 for r,pr in zip(rs,mp):
  out.append({'detail_id':r['詳細度ID'],'chapter':ch,'adopted_detail':r['採用対象'],**profiles[pr],'status':'design_candidate_typical_slice_not_total_or_fixed_duration'})
assert len(out)==280
write('detail-time-crosswalk.tsv',out)
# scope crosswalk: preserves old actual links without inventing cross-chapter changes
assert len(scope)==311
idkey=next(k for k in cross[0] if '範囲' in k or k.startswith('EXP'))
detailkey=next(k for k in cross[0] if '対応詳細度ブロック' in k)
index={r['detail_id']:r for r in out}
link=[]
for r in cross:
 id=r[idkey]; ds=r[detailkey].split(',')
 ds=[d.strip() for d in ds if d.strip()]
 assert all(d in index for d in ds),(id,ds)
 link.append(dict(scope_id=id,detail_ids=','.join(ds),profiles=','.join(sorted({index[d]['code'] for d in ds})),status='reference_coverage_not_measured_acceptance'))
assert len(link)==311 and len({r['scope_id'] for r in link})==311
assert {r['scope_id'] for r in link}=={r['小項目ID'] for r in scope}
write('scope-time-crosswalk.tsv',link)
# scenario math: minutes, with scheduled interval occupancy, then attention inside interval checked not double-counted.
scens=read('scenarios.tsv')
rates=[F(43200,365),120,150,165,180,185,195,210,216,220,240,270]
scenarios=[]
for s in scens:
 M=F(s['outside_elapsed_min']);A=F(s['reserved_world_h']);R=F(s['free_real_min']);I=F(s['inside_attention_min']);slot=F(s['inside_slot_world_h']);att=F(s['outside_attention_min'])
 assert 0<=att<=M and 0<=slot<=A<24 and (I==0 or slot>0)
 for factor in [F(4,5),F(1),F(6,5)]:
  m=M*factor;i=I*factor
  needday=(m+R)/(1-A/24)
  needslot=24*i/slot if slot else F(0)
  for D in rates:
   rem=F(D)*(1-A/24)-m
   slot_left=F(D)*slot/24-i if slot else F(0)
   feasible_day=rem>=R and slot_left>=0
   scenarios.append({'id':s['id'],'ch':s['chapter'],'name':s['name'],'mode':s['mode'],'factor':float(factor),'day_real_min':round(float(D),6),'required_day_min':round(float(max(needday,needslot)),6),'elapsed_outside_real_min':round(float(m),6),'direct_attention_outside_real_min':round(float(att*factor),6),'direct_attention_inside_real_min':round(float(i),6),'reserved_real_min':round(float(F(D)*A/24),6),'free_after_reserved_and_elapsed_min':round(float(rem),6),'inside_slot_remaining_min':round(float(slot_left),6),'fits_single_world_day':feasible_day,'classification':'design_candidate_not_measured'})
write('scenario-comparison.tsv',scenarios)
summary=[]
for factor in [0.8,1.0,1.2]:
 for D in rates:
  d=float(D)
  q=[r for r in scenarios if r['factor']==factor and abs(r['day_real_min']-d)<1e-5]
  base=[r for r in q if r['id'].startswith('S')]
  o=[r for r in base if r['mode']=='ordinary'];e=[r for r in base if r['mode']=='extended']
  sens=[r for r in q if r['mode']=='sensitivity']
  summary.append({'day_real_min':round(d,6),'duration_factor':factor,'year_real_days':round(d*365/1440,6),'ordinary_fit':sum(r['fits_single_world_day'] for r in o),'ordinary_total':len(o),'extended_fit':sum(r['fits_single_world_day'] for r in e),'extended_total':len(e),'sensitivity_fit':sum(r['fits_single_world_day'] for r in sens),'sensitivity_total':len(sens),'chapter_total':len(base),'chapter_fit':sum(r['fits_single_world_day'] for r in base),'calendar_age18_real_years':round(d*18/1440,6),'world_hours_per_2h_session':round(2880/d,6),'scope':'synthetic_time_budget_only'})
write('rate-score.tsv',summary)
# Specific durations with proposed candidate rates. Physical actions: elapsed world time, no forced physical speed increase.
examples=[
('挨拶',0.5,'speech'),('会話',3,'speech'),('深い相談',15,'speech'),('会議一議題',12,'speech'),('全会議',30,'speech'),('ライブ演奏',60,'performance'),('買い物',10,'physical'),('100km車移動',75,'physical'),('500km鉄道',120,'physical'),('500km航空',50,'physical'),('回復ミニゲーム',3,'attention'),
]
q=[]
for D in rates:
 for n,p,u in examples:
  q.append(dict(unit=n,kind=u,actual_real_minutes=p,day_real_min=round(float(D),6),elapsed_world_minutes=round(float(F(str(p))*1440/D),6),world_hours=round(float(F(str(p))*24/D),6),status='physical_speech_one_to_one_assumption'))
write('direct-action-world-time.tsv',q)
units=[]
for D in rates:
 for p in profiles.values():
  a,b,c=[F(p[k]) for k in ['active_low_min','active_typ_min','active_high_min']]
  assert 0<=a<=b<=c
  units.append(dict(code=p['code'],sample_unit=p['sample_unit'],day_real_min=round(float(D),6),active_low_min=float(a),active_typ_min=float(b),active_high_min=float(c),elapsed_world_min_if_uninterrupted_low=round(float(a*1440/D),6),elapsed_world_min_if_uninterrupted_typ=round(float(b*1440/D),6),elapsed_world_min_if_uninterrupted_high=round(float(c*1440/D),6),basis=p['elapsed_basis'],status='active_slice_not_service_total; pre-start/editor exception'))
write('profile-rate-conversion.tsv',units)
phases=[]
for D in rates:
 phase=F(1440*1440,D)%1440
 # denominator of the fractional world day expresses the number of distinct starting phases.
 period=(phase/1440).denominator
 phases.append(dict(day_real_min=round(float(D),6),real_elapsed_1world_hour_min=round(float(F(D)/24),6),day_login_shift_world_min=round(float(phase),6),distinct_daily_start_phases=period,scope='continuous_world_equal_real_login_time'))
write('login-phase.tsv',phases)

# scheduled dates/clock age - real seconds in continuously running world only.
calendar=[]
for D in rates:
 for name,worldd in [('1週間',7),('2月',28),('30日月',30),('31日月',31),('北半球春',92),('北半球冬',90),('1年',365),('6歳まで',365*6),('18歳まで',365*18),('18歳から65歳',365*47),('80歳まで',365*80)]:
  real=F(D)*worldd/1440
  calendar.append(dict(day_real_min=round(float(D),6),period=name,world_days=worldd,real_continuous_days=round(float(real),6),real_days_if_only_2h_daily_world_runs=round(float(F(D)*worldd/120),6)))
write('calendar-horizon.tsv',calendar)
# validate equivalence of automatic/manual travel elapsed, independent of attention.
for factor in [0.8,1,1.2]:
 for D in rates:
  x=[r for r in scenarios if r['factor']==factor and abs(r['day_real_min']-float(D))<1e-5]
  c=next(r for r in x if r['id']=='S22');a=next(r for r in x if r['id']=='M05')
  assert c['elapsed_outside_real_min']==a['elapsed_outside_real_min']
  assert c['required_day_min']==a['required_day_min']
  assert c['free_after_reserved_and_elapsed_min']==a['free_after_reserved_and_elapsed_min']
  assert a['direct_attention_outside_real_min']<c['direct_attention_outside_real_min']
# 8 world h shift 60 real min direct, NOT 60+shift. At 185 day, reserve=61.666, fits.
row=next(r for r in scenarios if r['id']=='S07' and r['factor']==1 and r['day_real_min']==185)
assert row['fits_single_world_day'] and row['reserved_real_min']==61.666667
assert len(scens)==42 and len(scenarios)==1512
audit={'chapters':32,'detail_rows':280,'scope_rows':311,'profiles':len(profiles),'all_profiles_used':set(profiles)=={r['code'] for r in out},'scenario_count':len(scens),'scenario_variants':len(scenarios),'rates':len(rates),'sensitivity_factors':[0.8,1,1.2],'auto_and_manual_same_elapsed_checks':36,'same_work_time_not_double_counted':True,'actual_game_tests':0,'production_authorization':False,'source_hashes':{str(p.name):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((P/'source').glob('*'))}}
(P/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n')
print(audit)
