"""WORLD95 fictional service-capacity test. NOT clinical guidance, medical rates or staffing recommendations."""
from pathlib import Path
from collections import Counter,defaultdict
import json,gzip,sys,hashlib,heapq
O=Path(__file__).parent
def save(n,x):(O/n).write_text(json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n')
def j(p):return json.loads(Path(p).read_text())
def split(n,w):
 den=sum(w)
 if not den:assert n==0;return [0]*len(w)
 q=[n*a//den for a in w];r=[n*a%den for a in w]
 for i in sorted(range(len(w)),key=lambda i:(-r[i],i))[:n-sum(q)]:q[i]+=1
 assert sum(q)==n;return q
S=j(O/'health-input.json');Z=S['zones'];P={x['country_id']:x for x in S['policy']};U={x['zone_id']:x for x in S['utilities']};H={x['country_id']:x for x in S['housing']}
assert len(Z)==len(U)==528 and len(P)==len(H)==172 and sum(x['population'] for x in Z)==500000000
assert Counter(z['kind'] for z in Z)=={'urban':356,'rural':172}
assert sum(z['population'] for z in Z if z['kind']=='urban')==350000000
assert sum(z['population'] for z in Z if z['kind']=='rural')==150000000
# Retain WORLD79 50m clinic request envelope over 14 world days. Split, not add referrals twice.
weights=[sum(x['age_cohorts'][k]*w for k,w in [('0_17',2),('18_29',1),('30_64',2),('65_plus',3)]) for x in Z]
clinic=split(50000000,weights)
emergency=split(1000000,[x['population'] for x in Z]);bed=split(5000000,weights);pharmacy=split(30000000,clinic)
care=split(153000000,[x['age_cohorts']['65_plus']*5+(x['population']-x['age_cohorts']['65_plus'])*1 for x in Z])
services={'primary':{'ja':'基礎・地域診療','unit':'受診相当枠','work_points':1},'specialist':{'ja':'専門・紹介診療','unit':'受診相当枠','work_points':2},'emergency':{'ja':'救急対応','unit':'要請相当枠','work_points':3},'inpatient':{'ja':'入院・施設支援','unit':'病床日相当枠','work_points':4},'pharmacy':{'ja':'薬局・物品供給','unit':'提供相当枠','work_points':1},'care':{'ja':'介護・訪問支援','unit':'支援時間相当枠','work_points':1}}
keys=list(services)
# Entirely fictional abstract workload tokens, not staffing, clinical or time recommendations.
scenarios={'base':{'staff_pct':12,'points_per_staff_pool':56,'equipment_urban':90,'equipment_rural':75,'access_urban':90,'access_rural':75},'staff':{'staff_pct':20,'points_per_staff_pool':56,'equipment_urban':90,'equipment_rural':75,'access_urban':90,'access_rural':75},'facility_access':{'staff_pct':12,'points_per_staff_pool':56,'equipment_urban':104,'equipment_rural':95,'access_urban':96,'access_rural':92},'combined':{'staff_pct':20,'points_per_staff_pool':56,'equipment_urban':104,'equipment_rural':95,'access_urban':96,'access_rural':92}}
def rp(n,p):return (n*p+50)//100
refs=split(10000000,clinic)
for i,z in enumerate(Z):
 assert refs[i]<=clinic[i]
 z['demand']={'primary':clinic[i]-refs[i],'specialist':refs[i],'emergency':emergency[i],'inpatient':bed[i],'pharmacy':pharmacy[i],'care':care[i]}
def make(z,sc):
 cfg=scenarios[sc];k=z['kind'];d=z['demand'];cid=z['country_id'];req=[d[r]*services[r]['work_points'] for r in keys]
 staff_pool=rp(z['health_skill_interest_candidate'],cfg['staff_pct'])
 available_points=staff_pool*cfg['points_per_staff_pool']
 # Reserve fixed abstract workload capacity across roles, not clinical triage.
 points=split(min(sum(req),available_points),req)
 staff=[p//services[r]['work_points'] for p,r in zip(points,keys)]
 equipment=[rp(d[r],cfg['equipment_'+k]) for r in keys]
 access=[rp(d[r],cfg['access_'+k]) for r in keys]
 connected=[min(d[r],a,b,c) for r,a,b,c in zip(keys,staff,equipment,access)]
 used=sum(n*services[r]['work_points'] for r,n in zip(keys,connected))
 assert used<=sum(points)<=available_points
 return {'zone_id':z['zone_id'],'country_id':cid,'hub_id':z['hub_id'],'kind':k,'population':z['population'],'age_cohorts':z['age_cohorts'],'health_policy_candidate':P[cid]['health_policy'],'health_skill_interest_candidate':z['health_skill_interest_candidate'],'health_work_role_gap_candidate':z['health_demand_candidate']-z['health_local_match_ceiling'],'housing_context_unmatched_country_envelope':H[cid]['unmatched_households_at_ceiling'],'housing_context_special_group_country_envelope':H[cid]['special_group_residents_separate'],'water_service_survey':U[z['zone_id']]['water_source_direction'],'communication_survey':U[z['zone_id']]['telecom_direction'],'request_envelope':d,'workload_points_required':dict(zip(keys,req)),'staff_pool_equivalent_test':staff_pool,'workload_points_available_test':available_points,'workload_points_allocated':dict(zip(keys,points)),'staff_limit':dict(zip(keys,staff)),'equipment_limit_test':dict(zip(keys,equipment)),'access_limit_test':dict(zip(keys,access)),'service_ceiling':dict(zip(keys,connected)),'unconnected_at_ceiling':dict(zip(keys,[d[r]-n for r,n in zip(keys,connected)])),'workload_points_unused_test':available_points-used,'actual_staff_facility_or_patient_assigned':False,'actual_capacity_verified':False}
def agg(rows):
 out={'population':sum(r['population'] for r in rows)}
 for k in ['request_envelope','workload_points_required','workload_points_allocated','staff_limit','equipment_limit_test','access_limit_test','service_ceiling','unconnected_at_ceiling']:
  c=Counter()
  for r in rows:c.update(r[k])
  out[k]=dict(c)
 for k in ['staff_pool_equivalent_test','workload_points_available_test','workload_points_unused_test']:out[k]=sum(r[k] for r in rows)
 out['required_workload_points_total']=sum(out['workload_points_required'].values())
 out['served_workload_points_total']=sum(out['service_ceiling'][r]*services[r]['work_points'] for r in keys)
 return out
all_s={k:[make(z,k) for z in Z] for k in scenarios};base=all_s['base'];G=defaultdict(list)
for r in base:G[r['country_id']].append(r)
countries=[{'country_id':cid,'health_policy_candidate':P[cid]['health_policy'],'housing_context':H[cid],**agg(rs),'actual_capacity_verified':False} for cid,rs in G.items()]
save('country-health-envelopes.json',countries);save('zone-health-envelopes.json',base);p=O/'zone-health-envelopes.json';(O/'zone-health-envelopes.json.gz').write_bytes(gzip.compress(p.read_bytes(),mtime=0));p.unlink()
# Referral route investigation: only candidates whose entire road jurisdiction is domestic; sea needs later navigation checks.
D=Path(sys.argv[1])
roads=j(D/'world-transport-r01/road-corridors.json');sea=j(D/'world-transport-r01/sea-corridors.json')
hubs={z['hub_id']:z for z in Z if z['kind']=='urban'}
adj=defaultdict(list);E={}
for r in roads+sea:
 cid=r['from_country']
 if r['to_country']!=cid:continue
 if r['mode']=='road' and set(r['crossed_territories'])!={cid}:continue
 a,b=r['from_hub'],r['to_hub'];i=r['id'];E[i]=r
 adj[a].append((b,r['length_km'],i));adj[b].append((a,r['length_km'],i))
def path(a,b):
 q=[(0,a)];best={a:0};prev={}
 while q:
  d,x=heapq.heappop(q)
  if d!=best[x]:continue
  if x==b:break
  for y,l,i in adj[x]:
   if d+l<best.get(y,float('inf')):best[y]=d+l;prev[y]=(x,i);heapq.heappush(q,(d+l,y))
 if b not in best:return None
 legs=[];x=b
 while x!=a:
  y,i=prev[x];legs.append({'from':y,'to':x,'route_id':i,'mode':E[i]['mode'],'length_km':E[i]['length_km']});x=y
 return {'length_km':round(best[b],3),'legs':legs[::-1]}
routes=[]
for cid,rs in G.items():
 hr=[z for z in rs if z['kind']=='urban'];primary=max(hr,key=lambda x:(x['population'],x['hub_id']))['hub_id']
 for z in rs:
  if z['kind']=='rural':routes.append({'zone_id':z['zone_id'],'country_id':cid,'local_hub':None,'specialist_hub_survey':primary,'route_status':'rural location unresolved','route':None,'actual_referral_verified':False});continue
  a=z['hub_id'];p=path(a,primary)
  routes.append({'zone_id':z['zone_id'],'country_id':cid,'local_hub':a,'specialist_hub_survey':primary,'route_status':'same hub' if a==primary else 'domestic corridor candidate' if p else 'no verified candidate path','route':p,'actual_referral_verified':False})
assert len(routes)==528
save('referral-route-surveys.json',routes)
comp={k:agg(v) for k,v in all_s.items()}
save('health-review.json',{'status':'fictional capacity and route comparison, never actual epidemiology, clinical advice, treatment or staffing guidance','countries':172,'zones':528,'population':500000000,'health_policy_distribution':Counter(r['health_policy'] for r in P.values()),'services':services,'scenarios':scenarios,'comparisons':comp,'referral_route_status':Counter(r['route_status'] for r in routes),'route_leg_references':sum(len(r['route']['legs']) for r in routes if r['route']),'actual_facilities_staff_patients_generated':0})
for k,r in comp.items():print(k,r['required_workload_points_total'],r['served_workload_points_total'],r['service_ceiling'])
print(Counter(r['route_status'] for r in routes))
