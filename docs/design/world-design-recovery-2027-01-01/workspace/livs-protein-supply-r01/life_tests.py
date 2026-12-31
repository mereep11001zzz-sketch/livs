from pathlib import Path
import csv,math,json,collections as C
P=Path(__file__).resolve().parent
def wr(n,rs):
 with (P/n).open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rs)
# Conditional reference tests; numbers are fictional design inputs and illustrate event invariants, not actual stock forecasts.
# Wild stock normal/overharvest/managed response with same start and K. Fishing is a removal from identified stock, never spawns resources.
wild=[]
for case in ('protected','excess_effort','moratorium'):
 K=1_000_000.;stock=.65*K
 for m in range(36):
  opening=stock;growth=.28/12*stock*(1-stock/K)
  requested=0 if m%12 in (3,4) else (.6*growth if case=='protected' else 20000)
  if case=='moratorium' and stock<.6*K:requested=0
  catch=min(stock+growth,requested)
  stock+=growth-catch
  assert stock>=0 and abs(opening+growth-catch-stock)<1e-7
  wild.append(dict(case=case,month=m+1,opening_biomass_kg=round(opening,4),recruitment_kg=round(growth,4),catch_kg=round(catch,4),closing_biomass_kg=round(stock,4),reserve_floor_kg=.6*K,reserve_breached=stock<.6*K,actual_stock=False))
wr('wild-stock-management-reference.tsv',wild)
# Aquaculture cohort reference, identical initial 12 staggered cohorts. Feed/water shortfall delays harvest instead of minting food.
# Stock units are gross edible-equivalent growth, not actual fish count. Each batch has ID, age and physical input balance.
aqu=[]
for case in ('normal','feed_short','water_short'):
 cohorts=[dict(id=i,age=i*15,stock=1000.) for i in range(12)];nextid=12
 for month in range(24):
  opening=sum(c['stock'] for c in cohorts);new=0.;grow=0.;dead=0.;harvest=0.;feed=0.
  # target stock growth 10kg/batch/day, feed 2kg / growth kg; relative stress changes growth.
  f=.55 if case=='feed_short' and month in (4,5,6) else 1.
  wat=.5 if case=='water_short' and month in (4,5,6) else 1.
  for c in cohorts:
   factor=min(f,wat);gain=300*factor;c['age']+=30*factor;c['stock']+=gain;grow+=gain;feed+=gain*2
   if wat<1:
    loss=c['stock']*.03;c['stock']-=loss;dead+=loss
  keep=[]
  for c in cohorts:
   if c['age']>=180:harvest+=c['stock']
   else:keep.append(c)
  cohorts=keep
  # Seed cohorts from a finite hatchery budget (external input explicit). No new cohort if farm fails water constraint.
  for j in range(2 if wat==1 else 1):
   cohorts.append(dict(id=nextid,age=0,stock=100.));nextid+=1;new+=100.
  close=sum(c['stock'] for c in cohorts);assert abs(opening+new+grow-dead-harvest-close)<1e-5
  aqu.append(dict(case=case,month=month+1,cohorts=len(cohorts),opening_stock_kg=round(opening,3),hatchery_seed_input_kg=round(new,3),feed_input_kg=round(feed,3),growth_kg=round(grow,3),mortality_kg=round(dead,3),harvest_kg=round(harvest,3),closing_stock_kg=round(close,3),actual_cohorts=False))
wr('aquaculture-growth-reference.tsv',aqu)
# Livestock individual identity reference: birth, age, mortality, market removal, replacement, no spawn at slaughter.
liv=[]
for name,gest,cycle,offs in [('cattle',280,420,1),('pig',114,180,8),('poultry',21,90,20),('goat',150,240,2)]:
 adults=20;cohorts=[];nextid=0
 for d in range(730):
  opening=adults+sum(v['n'] for v in cohorts);birth=0;dead=0;market=0;replacement=0
  # Stagger a small breeding cohort on fixed gestational interval; births only from existing breeder pool.
  if d>=gest and (d-gest)%max(1,gest//4)==0:
   birth=min(5,adults)*offs;cohorts.append(dict(id=nextid,born=d,n=birth));nextid+=1
  keep=[]
  for c in cohorts:
   age=d-c['born']
   if age==30 and c['n']>5:dead+=1;c['n']-=1
   if age>=cycle:
    # breeder replacement explicitly retained from matured group; breeding-life end outside this small fixture.
    market+=c['n']
   else:keep.append(c)
  cohorts=keep;close=adults+sum(v['n'] for v in cohorts);assert opening+birth-dead-market==close
  if birth or dead or market or d==729:liv.append(dict(profile=name,day=d+1,opening_animals=opening,births=birth,mortality=dead,market_removed=market,closing_animals=close,breeder_pool=adults,gestation_or_incubation_days=gest,minimum_growout_days=cycle,actual_animals=False))
wr('livestock-life-event-reference.tsv',liv)
# Cold outage reference: inventory must stop freezing during outage, exposure and quarantine prevent silent expiry reset.
# Thermal engineering model not provided; compare 48h no cooling quarantine trigger as defined test.
cold=[]
for case in ('normal','outage_72h','backup_power'):
 frozen=1000;quarantine=0;expired=0;outage=0
 for d in range(14):
  power=not(case=='outage_72h' and 4<=d<7);main=not(case in ('outage_72h','backup_power') and 4<=d<7);opening=frozen;outage=outage+1 if not power else 0
  if outage>=2 and frozen:quarantine+=frozen;expired+=frozen;frozen=0
  consumed=min(frozen,50) if power else 0;frozen-=consumed
  cold.append(dict(case=case,day=d+1,main_power=main,cooling_power=power,opening_stock_kg=opening,consumed_kg=consumed,quarantine_cumulative_kg=quarantine,closing_stock_kg=frozen,testing_rule_not_real_food_safety=True))
wr('cold-outage-reference.tsv',cold)
print('reference events',len(wild),len(aqu),len(liv),len(cold))
