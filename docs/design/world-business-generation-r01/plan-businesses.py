"""Design feasibility fixtures: reserve hypothetical resources, never create real Livs/organizations."""
from pathlib import Path
import csv,json,hashlib,copy,math
P=Path(__file__).resolve().parent;D=P.parent
def read(p):return json.loads(p.read_text())
canonical=read(D/'world-brands-r01/organization-candidates.json')
canon_hash=hashlib.sha256(json.dumps(canonical,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
assert len(canonical)==224
countries=list(csv.DictReader(open(D/'world-cities-r01/countries.tsv'),delimiter='\t'))
# Hypothetical 14-day service demand: home and prepared meal equivalents partition 42 meals/person.
# Rates for other services are design fixtures, not real usage rates or legal service targets.
sectors={
 'grocery':dict(name='食料販売',unit='自炊材料の食事換算',urban_num=34,urban_den=1,rural_num=39,rural_den=1,capacity=6500,min=3200,capital=390000,hours=140,slot=1,license=None,priority=3,role='青果店'),
 'diner':dict(name='飲食店',unit='提供食事数',urban_num=8,urban_den=1,rural_num=3,rural_den=1,capacity=1400,min=600,capital=210000,hours=160,slot=1,license='food',priority=2,role='食堂'),
 'transit':dict(name='地域交通',unit='乗車回数',urban_num=10,urban_den=1,rural_num=3,rural_den=1,capacity=3000,min=1200,capital=540000,hours=195,slot=1,license='transit',priority=2.6,role='交通'),
 'clinic':dict(name='診療サービス',unit='予約枠',urban_num=10,urban_den=100,rural_num=10,rural_den=100,capacity=72,min=30,capital=450000,hours=150,slot=1,license='medical',priority=3.2,role='診療所'),
 'repair':dict(name='修理',unit='依頼件数',urban_num=4,urban_den=100,rural_num=4,rural_den=100,capacity=24,min=12,capital=110000,hours=96,slot=1,license=None,priority=1.4,role='修理工房'),
 'clothes':dict(name='衣料販売',unit='購入点数',urban_num=10,urban_den=100,rural_num=7,rural_den=100,capacity=80,min=35,capital=160000,hours=90,slot=1,license=None,priority=1.2,role='衣料店'),
 'leisure':dict(name='余暇施設',unit='利用回数',urban_num=18,urban_den=100,rural_num=12,rural_den=100,capacity=100,min=45,capital=150000,hours=115,slot=1,license=None,priority=.8,role='交流館')
}
seeds={x['id'] for x in canonical}
def round_ratio(n,d):return (2*n+d)//(2*d)
def demand(u,r):
 out={}
 for k,t in sectors.items():out[k]=round_ratio(u*t['urban_num']*t['rural_den']+r*t['rural_num']*t['urban_den'],t['urban_den']*t['rural_den'])
 assert out['grocery']+out['diner']==42*(u+r)
 return out
# National demand envelopes only; never translate directly into occupied businesses.
nat=[]
for c in countries:
 pop=int(c['population']);urban=int(c['urban_population']);dem=demand(urban,pop-urban)
 row=dict(country_id=c['id'],country_ja=c['country_ja'],population=pop,urban_population=urban,world_days=14,**dem)
 nat.append(row)
# Round national envelopes by stable largest remainder rather than accumulate rounding.
for k,t in sectors.items():
 den=t['urban_den']*t['rural_den']
 numer=[r['urban_population']*t['urban_num']*t['rural_den']+(r['population']-r['urban_population'])*t['rural_num']*t['urban_den'] for r in nat]
 target=round_ratio(sum(numer),den)
 q=[x//den for x in numer];rem=target-sum(q)
 for i in sorted(range(len(nat)),key=lambda i:(-(numer[i]%den),nat[i]['country_id']))[:rem]:q[i]+=1
 for r,x in zip(nat,q):r[k]=x
tot={k:sum(x[k] for x in nat) for k in sectors}
assert sum(x['population'] for x in nat)==500000000 and sum(x['urban_population'] for x in nat)==350000000
assert tot['grocery']+tot['diner']==21_000_000_000
with (P/'national-demand-envelopes.tsv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(nat[0]),delimiter='\t');w.writeheader();w.writerows(nat)
# Synthetic district assumptions; WORLD78 seed links are only proposed reference labels. No actual shops.
districts=[
 dict(id='FIX-CHINAGI',city='N08-U01',label='千凪・都市街区（比較用）',urban=1200,rural=0,
 existing={'grocery':24000,'diner':4200,'transit':6500,'clinic':60,'repair':18,'clothes':70,'leisure':110},
 anchors={'grocery':'L03','diner':'L02','transit':'L05','clinic':'L11','repair':'L07','clothes':'L09','leisure':'L15'},
 resources=dict(capital=2300000,labor_hours=1400,slots=8,owners=8,licenses={'medical':1,'food':3,'transit':1},supply={'grocery':14000,'diner':4200,'transit':4000,'clinic':72,'repair':48,'clothes':160,'leisure':200})),
 dict(id='FIX-KITANAGI',city='N08-U02',label='第二拠点・地域生活圏（比較用）',urban=0,rural=1200,
 existing={'grocery':23000,'diner':1500,'transit':1800,'clinic':18,'repair':12,'clothes':30,'leisure':40},
 anchors={'grocery':'L04','diner':'L19','transit':'L05','clinic':None,'repair':'L07','clothes':'L09','leisure':None},
 resources=dict(capital=1200000,labor_hours=850,slots=5,owners=5,licenses={'medical':0,'food':1,'transit':0},supply={'grocery':12000,'diner':1400,'transit':0,'clinic':0,'repair':30,'clothes':80,'leisure':100}))
]
# Above existing capacities and residual pools are fixture assumptions, not established service.
# Generated IDs are stable over reload and promotion; their distinct names are local naming stems.
stems=['潮橋','七瀬','灯丘','水枝','若帆','桐原','青野','春瀬','白木','野凪','港庭','朝葉','詩浜','遠峰','風見','春岬']
def plan(fixture,previous=None,extra=None):
 if previous is None:
  state=dict(id=fixture['id'],demand=demand(fixture['urban'],fixture['rural']),existing=copy.deepcopy(fixture['existing']),resources=copy.deepcopy(fixture['resources']),businesses=[],events=[],issued=0)
 else:state=copy.deepcopy(previous)
 if extra:
  for k,v in extra.items():
   if isinstance(v,dict):
    for s,n in v.items():state['resources'][k][s]=state['resources'][k].get(s,0)+n
   else:state['resources'][k]+=v
  state['events'].append(dict(id=state['id']+'-RES-'+str(len(state['events'])+1),type='fixture_resource_transfer',resources=extra))
 def cap(k):return state['existing'][k]+sum(x['capacity'] for x in state['businesses'] if x['sector']==k)
 def gap(k):return max(0,state['demand'][k]-cap(k))
 def feasible(k):
  t=sectors[k];f=state['resources'];q=min(gap(k),t['capacity'],f['supply'][k]);why=[]
  if gap(k)==0:return 0,['no_unmet_demand']
  if q<t['min']:why.append('minimum_viable_capacity_or_input_supply')
  for key,need in [('capital',t['capital']),('labor_hours',t['hours']),('slots',t['slot']),('owners',1)]:
   if f[key]<need:why.append('insufficient_'+key)
  if t['license'] and f['licenses'].get(t['license'],0)<1:why.append('missing_qualification_or_permission')
  return q,why
 while True:
  options=[]
  for k,t in sectors.items():
   q,why=feasible(k)
   if not why:
    options.append((t['priority']*gap(k)/max(state['demand'][k],1),k,q))
  if not options:break
  _,k,q=sorted(options,key=lambda x:(-x[0],x[1]))[0]
  t=sectors[k];f=state['resources']
  # Each unit reserves full minimum opening bundle. Service capacity is a plan, not fulfilled transactions.
  state['issued']+=1;i=state['issued'];bid=f"{state['id']}-ORG-{i:03d}"
  stem=stems[(i-1+(0 if fixture['urban'] else 6))%len(stems)]
  name=stem+t['role'];used={o['org_ja'] for o in canonical}|{o['name'] for o in state['businesses']}
  if name in used:name=f"{name} {i:02d}"
  reserved=dict(capital=t['capital'],labor_hours=t['hours'],slots=t['slot'],owners=1,input_units=q,qualification=t['license'])
  for key in ('capital','labor_hours','slots','owners'):f[key]-=reserved[key]
  f['supply'][k]-=q
  if t['license']:f['licenses'][t['license']]-=1
  state['businesses'].append(dict(id=bid,brand_id=bid+'-BR',name=name,sector=k,capacity=q,resource_reservation=reserved,owner_candidate_slot=f"{state['id']}-OWNER-{i:03d}",state='conditional_plan',editorial_class='generated_candidate',actual_registered=False,actual_operational=False))
  state['events'].append(dict(id=bid+'-CREATE',type='candidate_creation',sector=k,organization_id=bid,capacity=q))
 state['coverage']={k:dict(demand=state['demand'][k],prior_capacity=state['existing'][k],candidate_capacity=cap(k),planned_served=min(cap(k),state['demand'][k]),unmet=gap(k),blocked_by=feasible(k)[1]) for k in sectors}
 return state
for f in districts:
 assert all(v is None or v in seeds for v in f['anchors'].values())
 initial=plan(f);duplicate=plan(f)
 assert initial==duplicate
 before=[(x['id'],x['brand_id'],x['name']) for x in initial['businesses']]
 # No fresh resources -> no duplicated proposals or events.
 same=plan(f,initial);assert same==initial
 # New supply, site, owner and workforce available; preserve prior IDs, names and creation history.
 extra={'capital':900000,'labor_hours':350,'slots':2,'owners':2,'licenses':{'medical':1,'food':1,'transit':1},'supply':{'grocery':6500,'diner':1400,'clinic':72,'transit':3000,'repair':24,'clothes':80,'leisure':100}}
 later=plan(f,initial,extra)
 assert [(x['id'],x['brand_id'],x['name']) for x in later['businesses']][:len(before)]==before
 assert later['events'][:len(initial['events'])]==initial['events']
 assert len({x['id'] for x in later['businesses']})==len(later['businesses'])
 assert min(later['resources'][a] for a in ('capital','labor_hours','slots','owners'))>=0
 assert all(v>=0 for v in later['resources']['supply'].values()) and all(v>=0 for v in later['resources']['licenses'].values())
 # Example promotion keeps identity, ownership reference, capacity, earlier event history.
 assert initial['businesses']
 promoted=copy.deepcopy(initial);old=promoted['businesses'][0].copy();promoted['businesses'][0]['editorial_class']='authored_review_candidate'
 promoted['events'].append(dict(id=old['id']+'-PROMOTE',type='editorial_promotion_candidate',organization_id=old['id']))
 assert all(promoted['businesses'][0][k]==old[k] for k in ('id','brand_id','name','owner_candidate_slot','capacity','resource_reservation'))
 f['initial_result']=initial;f['after_resource_transfer']=later;f['promotion_example']=promoted['events'][-1]
 print(f['id'],len(initial['businesses']),len(later['businesses']),[(k,x['unmet']) for k,x in initial['coverage'].items()])
# negative fixture: no owner capital or physical slots means no new company.
negative=copy.deepcopy(districts[0]);negative['resources']={'capital':0,'labor_hours':0,'slots':0,'owners':0,'licenses':{},'supply':{k:0 for k in sectors}}
no=plan(negative);assert len(no['businesses'])==0 and any(v['unmet'] for v in no['coverage'].values())
assert hashlib.sha256(json.dumps(canonical,sort_keys=True,ensure_ascii=False).encode()).hexdigest()==canon_hash
v=dict(status='demand/capacity planning fixtures only, no game or real businesses',canonical_candidates_preserved=224,canonical_sha256=canon_hash,countries=172,population=500_000_000,urban_population=350_000_000,world_days=14,national_service_demand=tot,sector_count=len(sectors),district_fixtures=len(districts),initial_candidate_businesses=sum(len(f['initial_result']['businesses']) for f in districts),after_resource_transfer_businesses=sum(len(f['after_resource_transfer']['businesses']) for f in districts),deterministic_replay=True,no_duplicate_recheck=True,existing_identity_preserved_on_resource_transfer=True,editorial_promotion_preserves_identity=True,no_resource_creation_refused=True,actual_enterprises_created=False,actual_fulfilled_demand_verified=False,simulation_implemented=False)
(P/'generation-review.json').write_text(json.dumps(dict(sector_templates=sectors,district_fixtures=districts,validation=v),ensure_ascii=False,indent=2)+'\n')
(P/'validation.json').write_text(json.dumps(v,indent=2)+'\n')
print(v)
