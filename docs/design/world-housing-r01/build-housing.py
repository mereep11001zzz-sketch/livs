"""WORLD93 design envelopes; no actual housing stock, households, building sites or rent generated."""
import json,sys,math,hashlib,gzip
from pathlib import Path
from collections import defaultdict,Counter,deque
O=Path(__file__).parent
def save(n,x):(O/n).write_text(json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n')
def split(n,w):
 den=sum(w); q=[n*a//den for a in w];r=[n*a%den for a in w]
 for i in sorted(range(len(w)),key=lambda i:(-r[i],i))[:n-sum(q)]:q[i]+=1
 assert sum(q)==n; return q
if len(sys.argv)>2:
 D=Path(sys.argv[1]); p=Path(sys.argv[2]);h=json.loads(p.read_text())
 roads=json.loads((D/'world-transport-r01/road-corridors.json').read_text());sea=json.loads((D/'world-transport-r01/sea-corridors.json').read_text());deg=Counter()
 for e in roads+sea:deg.update([e['from_hub'],e['to_hub']])
 z=[]
 for r in h:
  hid=r['zone_id'][2:] if r['zone_id'].startswith('U-') else None
  z.append({**r,'hub_id':hid,'transport_corridor_refs':deg[hid] if hid else None})
 save('housing-zone-input.json',{'source_commit':'b4e2b1a29097dcbebee1618b9376e9515fa150b0','source_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'zones':z})
src=json.loads((O/'housing-zone-input.json').read_text())
Z=src['zones'];C={r['country_id']:r for r in json.loads((O/'country-housing-input.json').read_text())}
assert len(Z)==528 and len(C)==172 and sum(r['population'] for r in Z)==500000000
group=defaultdict(list)
for z in Z:group[z['country_id'],z['kind']].append(z)
for (cid,k),zs in group.items():
 area=round(C[cid]['urban_footprint_km2' if k=='urban' else 'rural_footprint_km2']*1000000)
 parts=split(area,[r['population'] for r in zs])
 for r,p in zip(zs,parts):r['candidate_mixed_use_footprint_m2']=p
# Size class is comparison capacity (not legal minimum); net/gross floor area in m².
net=[30,45,62,80,100,120];gross=[36,54,75,96,120,144]
unit_mix={'urban':[31,32,19,11,5,2],'rural':[14,25,23,20,12,6]}
# Gross resident area cap from assumed residential land fraction and coverage x average floors.
scenarios={'low':{'urban':[35,40,150],'rural':[45,30,120]},'mixed':{'urban':[35,45,300],'rural':[45,35,140]},'compact':{'urban':[35,45,500],'rural':[45,40,200]}}
repair_pct={'urban':8,'rural':12}
budget_weights=[30,50,20]
budget_factors=[.65,1.0,1.4]
rent_factors=[.65,1.0,1.30]
size_factors=[1.0,1.25,1.5,1.75,2.0,2.25]
# Max flow: group-level size and hypothetical budget only. No real selection/lease.
def maxflow(supply,demand,cost,budgets):
 # src -> demand group -> suitable stock group -> sink
 N=38;S=0;T=37;g=[[] for _ in range(N)]
 def edge(a,b,cap):
  g[a].append([b,cap,len(g[b])]);g[b].append([a,0,len(g[a])-1]);return len(g[a])-1
 din=[];sin=[];arc=[]
 for i,n in enumerate(demand):din.append(edge(S,1+i,n))
 for j,n in enumerate(supply):sin.append(edge(19+j,T,n))
 for i,qty in enumerate(demand):
  for j,q in enumerate(supply):
   if qty and q and j//3>=i//3 and cost[j]<=budgets[i]:
    idx=edge(1+i,19+j,min(q,qty));arc.append((i,j,idx,min(q,qty)))
 flow=0
 while True:
  level=[-1]*N;level[S]=0;q=deque([S])
  while q:
   a=q.popleft()
   for b,cap,_ in g[a]:
    if cap and level[b]<0:level[b]=level[a]+1;q.append(b)
  if level[T]<0:break
  pos=[0]*N
  def dfs(a,f):
   if a==T:return f
   while pos[a]<len(g[a]):
    e=g[a][pos[a]];b,cap,rev=e
    if cap and level[b]==level[a]+1:
     r=dfs(b,min(f,cap))
     if r:e[1]-=r;g[b][rev][1]+=r;return r
    pos[a]+=1
   return 0
  while True:
   f=dfs(S,10**12)
   if not f:break
   flow+=f
 matched=[0]*18;used=[0]*18
 for i,j,ix,n in arc:
  f=n-g[1+i][ix][1];matched[i]+=f;used[j]+=f
 assert sum(matched)==sum(used)==flow
 return flow,matched,used
def make(z,sc,cost_factor=1.0,repair_factor=1.0):
 k=z['kind'];c=C[z['country_id']];n=z['household_count_candidate']
 assert n==sum(z['cohabitation_household_size_counts'].values())
 res,cover,floors100=scenarios[sc][k];mixed=z['candidate_mixed_use_footprint_m2'];resland=mixed*res//100
 floorcap=resland*cover*floors100//10000
 stock_goal=(n*105+50)//100
 # Independent design stock size mix, 105% quota; limited by floor area. No current building data.
 w=unit_mix[k];avg=sum(a*b for a,b in zip(w,gross))
 total=min(stock_goal,(floorcap*sum(w))//avg)
 sizes=split(total,w)
 while sum(a*b for a,b in zip(sizes,gross))>floorcap:
  i=max(i for i,v in enumerate(sizes) if v);sizes[i]-=1
 repair=[(n*round(repair_pct[k]*repair_factor)+50)//100 for n in sizes];usable=[a-b for a,b in zip(sizes,repair)]
 supply=sum([split(a,[35,45,20]) for a in usable],[])
 demand=sum([split(z['cohabitation_household_size_counts'][str(i)],budget_weights) for i in range(1,7)],[])
 # Reference-index units, never converted into an actual foreign currency. Same 39,200 MNR reference W76.
 local=1.0
 if z['country_id']=='N08':
  if z['hub_id']=='N08-U02':local=.78
  if k=='rural':local=.60
 cost=[round(39200*c['housing_price_index']*local*cost_factor*size_factors[i]*t) for i in range(6) for t in rent_factors]
 budget=[round(39200*c['wage_index']*size_factors[i]*t) for i in range(6) for t in budget_factors]
 m,byd,bys=maxflow(supply,demand,cost,budget)
 # Size-only ceiling distinguishes cost mismatch (upper bound difference, not actual hardship).
 m0,_,_=maxflow(supply,demand,[0]*18,[0]*18)
 usedgross=sum(a*b for a,b in zip(sizes,gross))
 age_weights=[20,50,30] if k=='urban' else [35,45,20]
 era_counts=split(sum(sizes),age_weights)
 held_by_era=split(sum(repair),[era_counts[i]*[24,7,2][i] for i in range(3)] if sum(sizes) else [1,1,1])
 assert all(h<=n for h,n in zip(held_by_era,era_counts))
 # Construction era and tenure directions are investigation flags, not actual counts or legal titles.
 return {'zone_id':z['zone_id'],'country_id':z['country_id'],'kind':k,'population':z['population'],'household_need':n,'special_group_residents_separate':z['non_private_household_or_group_setting_persons'],'candidate_mixed_use_footprint_m2':mixed,'residential_land_test_m2':resland,'gross_floor_cap_m2':floorcap,'gross_floor_used_candidate_m2':usedgross,'stock_goal_candidate':stock_goal,'stock_units_by_capacity':sizes,'repair_unavailable_by_capacity':repair,'usable_units_by_capacity':usable,'demand_groups_size_budget':demand,'supply_groups_size_cost':supply,'reference_costs':cost,'reference_budgets':budget,'matched_by_household_group':byd,'used_by_stock_group':bys,'size_only_ceiling':m0,'size_and_affordability_ceiling':m,'unmatched_households_at_ceiling':n-m,'unassigned_usable_units_at_ceiling':sum(usable)-m,'repair_hold_units':sum(repair),'building_era_stock_candidate':dict(zip(['older','middle','recent'],era_counts)),'repair_hold_by_era_candidate':dict(zip(['older','middle','recent'],held_by_era)),'transport_corridor_refs':z['transport_corridor_refs'],'history_context':c['history_context'],'tenure_profile_candidate':c['profile_id'],'actual_dwelling_ids_assigned':False,'actual_occupancy_or_price_verified':False}
def aggregate(rows):
 a=Counter()
 for x in rows:
  for k in ['population','household_need','special_group_residents_separate','candidate_mixed_use_footprint_m2','residential_land_test_m2','gross_floor_cap_m2','gross_floor_used_candidate_m2','stock_goal_candidate','size_only_ceiling','size_and_affordability_ceiling','unmatched_households_at_ceiling','unassigned_usable_units_at_ceiling','repair_hold_units']:a[k]+=x[k]
  a['stock_units']+=sum(x['stock_units_by_capacity']);a['usable_units']+=sum(x['usable_units_by_capacity'])
 return dict(a)
all_s={k:[make(z,k) for z in Z] for k in scenarios};base=all_s['mixed']
for r in base:
 assert r['gross_floor_used_candidate_m2']<=r['gross_floor_cap_m2']
 assert r['size_and_affordability_ceiling']<=r['size_only_ceiling']
 assert r['unmatched_households_at_ceiling']+r['size_and_affordability_ceiling']==r['household_need']
 assert r['unassigned_usable_units_at_ceiling']+r['size_and_affordability_ceiling']==sum(r['usable_units_by_capacity'])
g=defaultdict(list)
for r in base:g[r['country_id']].append(r)
country=[{'country_id':cid,'country_ja':C[cid]['country_ja'],'tenure_profile':C[cid]['profile_id'],**aggregate(rs),'actual_housing_verified':False} for cid,rs in g.items()]
save('zone-housing-comparison.json',base);p=O/'zone-housing-comparison.json';(O/'zone-housing-comparison.json.gz').write_bytes(gzip.compress(p.read_bytes(),mtime=0));p.unlink();save('country-housing-comparison.json',country)
summary={k:aggregate(v) for k,v in all_s.items()}
summary['mixed_cost_minus15pct']=aggregate([make(z,'mixed',.85,1.0) for z in Z])
summary['mixed_repair_hold_halved']=aggregate([make(z,'mixed',1.0,.5) for z in Z])
save('housing-review.json',{'status':'design scenario only, not actual stock, prices, occupancy or affordability','countries':172,'zones':528,'scenarios':scenarios,'comparisons':summary,'gross_net_area_m2_by_capacity':{'net':net,'gross':gross},'unit_size_mix_weights':unit_mix,'repair_pct':repair_pct,'stock_goal_percent':105,'price_reference_MNR_14d':39200,'budget_weights':budget_weights,'budget_factors':budget_factors,'rent_factors':rent_factors,'size_factors':size_factors,'actual_dwellings_generated':0})
for k,v in summary.items():print(k,{q:v[q] for q in ['housing_need' if 'housing_need' in v else 'household_need','stock_units','usable_units','size_only_ceiling','size_and_affordability_ceiling','unmatched_households_at_ceiling','unassigned_usable_units_at_ceiling','repair_hold_units']})
