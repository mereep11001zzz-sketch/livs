"""WORLD94 education envelope tests only. Not actual students, schools, teachers or policy."""
from pathlib import Path
from collections import defaultdict,Counter
import sys,json,gzip,hashlib
O=Path(__file__).parent
def j(p):return json.loads(Path(p).read_text())
def save(n,x):(O/n).write_text(json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n')
def split(n,w):
 den=sum(w)
 if not den:assert n==0;return [0]*len(w)
 q=[n*a//den for a in w];r=[n*a%den for a in w]
 for i in sorted(range(len(w)),key=lambda i:(-r[i],i))[:n-sum(q)]:q[i]+=1
 assert sum(q)==n;return q
if len(sys.argv)>2:
 Z=j(sys.argv[1]);A=j(sys.argv[2]);h=j(sys.argv[3])
 H={r['zone_id']:r for r in h}
 source={'source_commit':'e60c5d4f82ad79a004ae9b9f47e727f59cce226c','zones':[{'zone_id':r['zone_id'],'country_id':r['country_id'],'kind':r['kind'],'population':r['population'],'age_cohorts':r['age_cohorts'],'education_skill_envelope':r['skill_interest_envelope']['E'],'skill_interest_envelope':r['skill_interest_envelope'],'work_demand_envelope':r['work_demand_envelope'],'local_group_match_ceiling':r['local_group_match_ceiling'],'household_candidate_count':H[r['zone_id']]['household_count_candidate'],'special_group_residents':H[r['zone_id']]['non_private_household_or_group_setting_persons']} for r in Z],'country_age_counts':A,'source_hashes':{str(i):hashlib.sha256(Path(p).read_bytes()).hexdigest() for i,p in enumerate(sys.argv[1:4])}}
 save('education-demographic-input.json',source)
else:source=j(O/'education-demographic-input.json')
pa=j(O/'policy-access-input.json');pol={r['country_id']:r for r in pa['policy']};util={r['zone_id']:r for r in pa['utilities']}
Z=source['zones'];A={x['country_id']:x['age_counts_0_to_99_plus_100'] for x in source['country_age_counts']}
assert len(Z)==len(util)==528 and len(A)==len(pol)==172
assert Counter(z['kind'] for z in Z)=={'urban':356,'rural':172}
assert sum(z['population'] for z in Z if z['kind']=='urban')==350000000
assert sum(z['population'] for z in Z if z['kind']=='rural')==150000000
g=defaultdict(list)
for z in Z:g[z['country_id']].append(z)
# Distribute finer W92 age groups to W91 zones using remaining exact country subtotals.
parts=['0_5','6_11','12_14','15_17'];ranges=[(0,6),(6,12),(12,15),(15,18)]
for cid,rows in g.items():
 remaining=[sum(A[cid][a:b]) for a,b in ranges]
 for r in rows:
  n=r['age_cohorts']['0_17'];v=split(n,remaining);remaining=[a-b for a,b in zip(remaining,v)];assert all(a>=0 for a in remaining)
  r['finer_youth_cohorts']=dict(zip(parts,v))
 assert remaining==[0]*4
# All W81 systems preserve primary/secondary, tertiary, vocational and adult paths.
stages=['childcare','primary','lower_secondary','upper_general','upper_vocational','tertiary','adult_training']
ratio=[12,24,22,22,16,20,12] # comparison group capacity per qualified teaching FTE
room_seats=[16,24,24,24,16,20,12] # indicative training groups, not actual schools
voc_share={'P':25,'M':35,'V':50}
# Not real teachers: education/ research potential W91 had no actual occupation records.
scenarios={'base':{'urban':90,'rural':75,'qualified_in_E_pct':12,'access_urban':92,'access_rural':80},'staff_training':{'urban':90,'rural':75,'qualified_in_E_pct':20,'access_urban':92,'access_rural':80},'room_and_access':{'urban':105,'rural':95,'qualified_in_E_pct':12,'access_urban':97,'access_rural':92},'combined':{'urban':105,'rural':95,'qualified_in_E_pct':20,'access_urban':97,'access_rural':92}}
def round_pct(n,p):return (n*p+50)//100
def make(z,sc):
 cfg=scenarios[sc];cid=z['country_id'];p=pol[cid]['education_policy'];a=z['finer_youth_cohorts'];k=z['kind']
 # Optional early, tertiary, adult support. Educational ages as design bands not legal requirements.
 upper_v=round_pct(a['15_17'],voc_share[p])
 # skill gap category envelope W91; modules, not unique adults or actual unemployed.
 shortage={r:n-z['local_group_match_ceiling'][r] for r,n in z['work_demand_envelope'].items()}
 gap=sum(shortage.values())
 demand=[round_pct(a['0_5'],40 if k=='urban' else 30),a['6_11'],a['12_14'],a['15_17']-upper_v,upper_v,round_pct(z['age_cohorts']['18_29'],35 if k=='urban' else 22),round_pct(gap,20)]
 assert demand[-1]<=z['population']-z['age_cohorts']['0_17'] # distinct module slots may overlap higher education.
 # Rooms and teacher requirement independent, no actual institution or teacher assigned.
 roomcap=[round_pct(n,cfg[k]) for n in demand]
 staff_need=[(n+cap-1)//cap for n,cap in zip(demand,ratio)]
 qualified=round_pct(z['education_skill_envelope'],cfg['qualified_in_E_pct'])
 allocated=split(min(sum(staff_need),qualified),staff_need)
 assert all(a<=b for a,b in zip(allocated,staff_need))
 teachcap=[n*c for n,c in zip(allocated,ratio)]
 access=[round_pct(n,cfg['access_'+k]) for n in demand]
 actual_ceiling=[min(n,r,t,a) for n,r,t,a in zip(demand,roomcap,teachcap,access)]
 unfilled=[n-m for n,m in zip(demand,actual_ceiling)]
 groups=[(n+cap-1)//cap for n,cap in zip(roomcap,room_seats)]
 training_by_role=split(demand[-1],list(shortage.values()))
 return {'zone_id':z['zone_id'],'country_id':cid,'kind':k,'population':z['population'],'household_candidate_count':z['household_candidate_count'],'special_group_residents':z['special_group_residents'],'age_youth_bands':a,'education_policy_candidate':p,'teaching_training_prior_group_E':z['education_skill_envelope'],'qualified_teaching_FTE_test_available':qualified,'staff_allocated_by_stage':dict(zip(stages,allocated)),'staff_need_by_stage':dict(zip(stages,staff_need)),'stage_demand_seats':dict(zip(stages,demand)),'stage_room_seats_test':dict(zip(stages,roomcap)),'stage_teaching_seats_test':dict(zip(stages,teachcap)),'stage_access_ceiling_test':dict(zip(stages,access)),'stage_service_ceiling':dict(zip(stages,actual_ceiling)),'unserved_seats_at_ceiling':dict(zip(stages,unfilled)),'class_group_equivalents':dict(zip(stages,groups)),'adult_training_module_role_candidates':dict(zip(shortage,training_by_role)),'neighbor_corridor_candidates':util[z['zone_id']]['same_country_corridor_neighbors'],'telecom_survey':util[z['zone_id']]['telecom_direction'],'actual_school_teacher_or_student_assigned':False,'actual_education_capacity_verified':False}
def summary(rows):
 out={'population':sum(r['population'] for r in rows),'qualified_teaching_FTE_test_available':sum(r['qualified_teaching_FTE_test_available'] for r in rows)}
 for k in ['stage_demand_seats','stage_room_seats_test','stage_teaching_seats_test','stage_access_ceiling_test','stage_service_ceiling','unserved_seats_at_ceiling','class_group_equivalents','staff_allocated_by_stage','staff_need_by_stage','adult_training_module_role_candidates']:
  c=Counter()
  for r in rows:c.update(r[k])
  out[k]=dict(c)
 out['total_demand_seats']=sum(out['stage_demand_seats'].values());out['total_service_ceiling']=sum(out['stage_service_ceiling'].values());out['total_unserved_seats']=sum(out['unserved_seats_at_ceiling'].values())
 return out
all_s={sc:[make(z,sc) for z in Z] for sc in scenarios};base=all_s['base']
gg=defaultdict(list)
for r in base:gg[r['country_id']].append(r)
country=[{'country_id':cid,'education_policy':pol[cid]['education_policy'],**summary(rs),'actual_education_capacity_verified':False} for cid,rs in gg.items()]
save('country-education-envelopes.json',country);save('zone-education-envelopes.json',base);p=O/'zone-education-envelopes.json';(O/'zone-education-envelopes.json.gz').write_bytes(gzip.compress(p.read_bytes(),mtime=0));p.unlink()
comp={sc:summary(rs) for sc,rs in all_s.items()}
save('education-review.json',{'status':'fictional design envelopes only; course seats not unique people, actual attendance or institutions','countries':172,'zones':528,'population':500000000,'policy_counts':Counter(r['education_policy'] for r in pol.values()),'stages':stages,'students_per_FTE_test':ratio,'class_group_equivalent_seats_test':room_seats,'vocational_split_test_pct':voc_share,'scenarios':scenarios,'comparisons':comp,'actual_schools_generated':0,'actual_teachers_assigned':0})
for k,r in comp.items():print(k,r['total_demand_seats'],r['total_service_ceiling'],r['total_unserved_seats'],r['qualified_teaching_FTE_test_available'],r['stage_demand_seats'])
