"""WORLD92 reversible *synthetic* life-year cohort/household comparisons, not actual world history."""
import json,sys,hashlib,gzip
from pathlib import Path
from collections import Counter,defaultdict
O=Path(__file__).parent
def save(n,x):(O/n).write_text(json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n')
def split(n,w):
 den=sum(w); q=[n*a//den for a in w]; rem=[n*a%den for a in w]
 for i in sorted(range(len(w)),key=lambda i:(-rem[i],i))[:n-sum(q)]:q[i]+=1
 assert sum(q)==n
 return q
if len(sys.argv)>2:
 D=Path(sys.argv[1]); z=json.loads(Path(sys.argv[2]).read_text())
 inputs={'zones':[{'zone_id':r['zone_id'],'country_id':r['country_id'],'kind':r['kind'],'population':r['population'],'age_cohorts':r['age_cohorts']} for r in z], 'cross_border_links':[{'id':x['id'],'from_country':x['from_country'],'to_country':x['to_country'],'length_km':x['length_km']} for p in ['road-corridors.json','sea-corridors.json'] for x in json.loads((D/'world-transport-r01'/p).read_text()) if x['from_country']!=x['to_country']],'source_W91_sha256':hashlib.sha256(Path(sys.argv[2]).read_bytes()).hexdigest(),'source_commit':'1569cdcffd6e14c9844aa4f44a2ab7440e12db12'}
 save('demography-input.json',inputs)
else:inputs=json.loads((O/'demography-input.json').read_text())
Z=inputs['zones']
assert len(Z)==528 and sum(r['population'] for r in Z)==500000000
C=defaultdict(Counter);households=[]
# Each zone keeps W91 4 groups exactly; split age band using a hypothetical internal pattern.
bands=[('0_17',0,18),('18_29',18,30),('30_64',30,65),('65_plus',65,101)]
weights={k:([100]*(hi-lo) if lo<30 else ([100-(i-lo) for i in range(lo,hi)] if lo<65 else [max(1,100-3*(i-lo)) for i in range(lo,hi)])) for k,lo,hi in bands}
# Treat final age as open 100+; do not force death at age 100.
weights['65_plus'][-1]=5
# Household size weights are person shares, not observed occupancy or building capacity.
house_w={'urban':[21,31,22,16,7,3],'rural':[14,25,24,20,11,6]}
for r in Z:
 cid=r['country_id']; C[cid].update(r['age_cohorts'])
 pop=r['population'];k=r['kind']; collective=(pop*(100 if k=='urban' else 50)+5000)//10000
 allocated=split(pop-collective,house_w[k]);hh=[allocated[i]//(i+1) for i in range(6)]
 leftover=pop-collective-sum(n*(i+1) for i,n in enumerate(hh));hh[0]+=leftover
 assert sum(n*(i+1) for i,n in enumerate(hh))+collective==pop
 households.append({'zone_id':r['zone_id'],'country_id':cid,'kind':k,'population':pop,'cohabitation_household_size_counts':{str(i+1):n for i,n in enumerate(hh)},'cohabitation_residents':pop-collective,'non_private_household_or_group_setting_persons':collective,'household_count_candidate':sum(hh),'actual_building_or_family_assigned':False})
ids=sorted(C);present={}
for cid,c in C.items():
 a=[]
 for k,lo,hi in bands:a+=split(c[k],weights[k])
 assert len(a)==101 and sum(a)==sum(c.values());present[cid]=a
assert len(C)==172
# Test a few disjoint cross-border corridor pairs; arbitrary scenario directions, no migration history claim.
raw=inputs['cross_border_links'];pick=[];used=set()
for x in sorted(raw,key=lambda x:(0 if x['id']=='SEA-0001' else 1,x['length_km'],x['id'])):
 a,b=x['from_country'],x['to_country']
 if a not in C or b not in C or a in used or b in used:continue
 pick.append(x);used.update((a,b))
 if len(pick)==12:break
assert len(pick)==12
# Backcast a synthetic life-year step. Actual historical/game time mapping unresolved.
# Rates in per 10,000 per life-year are hypothetical, not mortality tables.
def death_rate(age):
 if age==0:return 20
 if age<18:return 3
 if age<30:return 8
 if age<65:return 30
 if age<80:return 180
 if age<100:return 700
 return 1400
def deaths_from_survivors(n,age):
 r=death_rate(age);return (n*r+(10000-r)//2)//(10000-r)
current={k:list(v) for k,v in present.items()}
steps=[]
for year in range(0,-10,-1):
 pre_mig={k:list(v) for k,v in current.items()}; flows=[]
 for e in pick:
  a,b=e['from_country'],e['to_country']
  for origin,destination,den in [(a,b,1000),(b,a,2000)]:
   counts=[]
   for age in range(25,40):
    n=pre_mig[destination][age]//den
    pre_mig[destination][age]-=n;pre_mig[origin][age]+=n
    counts.append(n)
   flows.append({'corridor_candidate':e['id'],'from':origin,'to':destination,'age_start':25,'counts':counts})
 previous={};ledger=[]
 for cid,x in pre_mig.items():
  v=[0]*101; deaths=[0]*101
  # Age 0 = survived births; existing age 0 group advances to 1. Birth-year loss is separate.
  birth_loss=deaths_from_survivors(x[0],0);births=x[0]+birth_loss
  for i in range(99):
   sv=x[i+1];d=deaths_from_survivors(sv,i);v[i]=sv+d;deaths[i]=d
  # The age 100+ open group combines survivors aging in from 99, and already 100+.
  into,stay=split(x[100],[20,80])
  v[99]=into+deaths_from_survivors(into,99);deaths[99]=v[99]-into
  v[100]=stay+deaths_from_survivors(stay,100);deaths[100]=v[100]-stay
  assert all(n>=0 for n in v)
  previous[cid]=v
  incoming=sum(sum(f['counts']) for f in flows if f['to']==cid);outgoing=sum(sum(f['counts']) for f in flows if f['from']==cid)
  assert sum(v)+births-birth_loss-sum(deaths)+incoming-outgoing==sum(current[cid])
  ledger.append({'country_id':cid,'start_population':sum(v),'births_candidate':births,'birth_year_losses':birth_loss,'age_cohort_deaths':deaths,'migration_in':incoming,'migration_out':outgoing,'end_population':sum(current[cid])})
 steps.append({'from_life_year':year-1,'to_life_year':year,'migration_flows':flows,'country_events':ledger})
 current=previous
save('household-zone-candidates.json',households)
save('present-age-country-candidates.json',[{'country_id':k,'age_counts_0_to_99_plus_100':present[k],'source_four_cohorts':dict(C[k]),'actual_age_distribution_verified':False} for k in ids])
save('backcast-history-candidate.json',{'status':'synthetic arithmetic only; not actual histories or life clock calibration','start_life_year':-10,'end_life_year':0,'start_age_counts':current,'steps':steps[::-1],'corridor_candidates':pick,'death_rate_per_10000_by_age':[death_rate(i) for i in range(101)],'age100_inflow_stay_split':[20,80]})
p=O/'backcast-history-candidate.json';(O/'backcast-history-candidate.json.gz').write_bytes(gzip.compress(p.read_bytes(),mtime=0));p.unlink()
sumhh=Counter();people=0;hh=0
for r in households:sumhh.update(r['cohabitation_household_size_counts']);people+=r['non_private_household_or_group_setting_persons'];hh+=r['household_count_candidate']
summary={'countries':172,'zones':528,'population':500000000,'present_age_counts':[sum(v[i] for v in present.values()) for i in range(101)],'household_counts':dict(sumhh),'private_household_candidate_count':hh,'non_private_resident_candidate_count':people,'cohabitation_persons':500000000-people,'household_size_weights_person_share':house_w,'life_year_synthetic_steps':10,'cross_border_pair_count':len(pick),'historical_synthetic_totals':[{'life_year':-10,'population':sum(map(sum,current.values()))}]+[{'life_year':x['to_life_year'],'population':sum(e['end_population'] for e in x['country_events']),'births':sum(e['births_candidate'] for e in x['country_events']),'deaths':sum(sum(e['age_cohort_deaths'])+e['birth_year_losses'] for e in x['country_events']),'migrations':sum(sum(f['counts']) for f in x['migration_flows'])} for x in steps[::-1]],'actual_people_created':0,'actual_family_links_created':0}
save('demography-review.json',summary);print({k:v for k,v in summary.items() if k not in ['present_age_counts','historical_synthetic_totals']});print(summary['historical_synthetic_totals'][0],summary['historical_synthetic_totals'][-1])
