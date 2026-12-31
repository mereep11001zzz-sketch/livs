from pathlib import Path
import csv,math,json,calendar
from fractions import Fraction as F
P=Path(__file__).resolve().parent
def put(n,rows):
 with (P/n).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def read(p,sep=','):return list(csv.DictReader(open(p),delimiter=sep))
rates=[120,150,165,180,185,216,222,240]
src=[r for p in sorted(Path('livs-country-specific-r01').glob('population-sensitivity-*.tsv')) for r in read(p,'\t')]
src=[r for r in src if r["scenario"] in ("P0_W130_retained","P1_screen6")]
assert len(src)==354
national=[]
for r in src:
 n,u,v=map(int,[r['total'],r['urban'],r['rural']]);assert n==u+v
 a=dict(country=r['country_id'],scenario=r['scenario'],population=n,urban=u,rural=v,net_water_m3_per_day=(u*120+v*80)/1000,gross_water_m3_per_day=(u*120+v*80)/750,home_power_kWh_per_day=u*3.5+v*2,meals_per_day=n*3,cereal_t_per_day=n*.4/1000,pulse_t_per_day=n*.06/1000,oil_t_per_day=n*.025/1000,ride_eq_per_day=(u*10+v*3)/14)
 for k,x in list(a.items())[5:]:a[k.replace('_per_day','_365d')]=x*365
 national.append(a)
put('national-demand.csv',national)
agg=[]
for s in sorted({r['scenario'] for r in national}):
 q=[r for r in national if r['scenario']==s];assert len(q)==177 and sum(r['population'] for r in q)==500_000_000 and sum(r['urban'] for r in q)==350_000_000
 for k in [k for k in q[0] if k.endswith('_per_day')]:
  d=sum(r[k] for r in q);agg.append(dict(scenario=s,resource=k,daily=d,old56=d*56,new365=d*365,ratio=365/56))
put('global-demand.csv',agg)
# Calendar duration vs actual real playback; no period reset.
tasks=[('day',1),('week',7),('14_day_outage',14),('month28',28),('month30',30),('month31',31),('season_90',90),('crop_120',120),('crop_150',150),('year',365),('age18',365*18)]
time=[]
for D in rates:
 for label,days in tasks:time.append(dict(real_min_per_world_day=D,task=label,world_days=days,real_hours=days*D/60,real_days=days*D/1440))
put('calendar-intervals.csv',time)
# Production capacity: exact rational operation duration, partial work in progress persists, no completion before cycle.
factory=[]
for D in rates:
 for machines in [1,2,3]:
  for h in [6,8,12]:
   for duration in [2,3,5]:
    for demand in [50,60]:
     stock=F(0);wip=F(0);produced=consumed=unmet=0
     for day in range(365):
      available=wip+F(h*D,24);units=available//duration;wip=available-units*duration
      new=machines*units;produced+=new;stock+=new
      sold=min(stock,demand);stock-=sold;consumed+=sold;unmet+=demand-sold
     assert produced==consumed+stock and consumed+unmet==365*demand
     assert produced==machines*(F(365*h*D,24)//duration)
     factory.append(dict(D=D,machines=machines,world_shift_h=h,physical_cycle_min=duration,demand_day=demand,produced=produced,consumed=consumed,unmet=unmet,end_stock=int(stock),wip_min_per_machine=float(wip),avg_units_day=produced/365))
put('factory-capacity.csv',factory)
# Calendar-native finite water/food buffer. normalized demand-day units, fixed-day outages,
# loss on storage, replenishment above current demand; same world-day balances for all D.
res=[]
for commodity,loss in [('water',F(1,1000)),('cereal',F(15,10000)),('pulse',F(2,1000)),('oil',F(1,1000))]:
 for year in [56,365]:
  for cap in [7,14,15,16,21]:
   for source in [1.,1.1,1.25,1.6]:
    for outset in [0,cap]:
     s=float(outset)
     for y in range(1,4):
      start=s;miss=0;inflow=losses=spill=0;maxerr=0
      for d in range(1,year+1):
       supply=0 if 15<=d<=28 else source
       lost=s*float(loss);a=s-lost+supply;served=min(1,a);left=a-served;end=min(cap,left);overflow=left-end
       maxerr=max(maxerr,abs(s-lost+supply-served-overflow-end));s=end;miss+=1-served;inflow+=supply;losses+=lost;spill+=overflow
      assert abs(start+inflow-losses-(year-miss)-spill-s)<1e-8 and maxerr<1e-10
      res.append(dict(commodity=commodity,year_days=year,reserve_cap=cap,source_factor=source,initial_stock=outset,year=y,unmet_demand_days=miss,ending_stock=s,loss=losses,spill=spill))
put('buffer-yearly.csv',res)
# Illustrative crop phenology, no real continent or cultivar. Same seed/field,
# heat and water requirements carried across calendar boundaries. 365-day climate probes.
# Thermal requirement from W139, growing season inputs are deliberately synthetic.
crop=[]
for condition in ['temperate_normal','temperate_dry','warm_normal']:
 for year in [56,365]:
  for speed in [1,2,3]:
   soil=50.;active=False;age=gdd=pet=aet=0;sow=0;events=[];supply=runoff=evap=0
   for d in range(1,3*year+1):
    phase=(d-1)%year/year
    T=(15+12*math.sin(2*math.pi*(phase-.2))) if condition.startswith('temperate') else (24+3*math.sin(2*math.pi*(phase-.2)))
    rain=(2.4+1.2*math.cos(2*math.pi*phase))*(.45 if condition.endswith('dry') else 1.)
    # sow from two fixed phase windows only; no sow while active; no yearly resets
    if not active and (d-1)%year in [round(year*.15),round(year*.55)] and 5<=T<=30:
     active=True;age=gdd=pet=aet=0;sow=d
    start=soil;irrig=0;water=soil+rain
    if active:irrig=min(2.,max(0,40-water));water+=irrig
    spill=max(0,water-80);soil=min(water,80)
    demand=4.0*speed if active else .7
    actual=min(soil,demand);soil-=actual
    assert abs(start+rain+irrig-spill-actual-soil)<1e-9
    supply+=irrig;runoff+=spill;evap+=actual
    if active:
     age+=speed;gdd+=max(0,min(T,26))*speed;pet+=demand;aet+=actual
     if (age>=120 and gdd>=2430) or age>=200:
      mature=age>=120 and gdd>=2430
      yield_t=4.229*.85*max(0,1-1.15*(1-aet/pet)) if mature else 0
      events.append(dict(sow=sow,end=d,days=d-sow+1,mature=mature,yield_t_ha=yield_t));active=False
   crop.append(dict(condition=condition,year_days=year,speed=speed,harvests=sum(e['mature'] for e in events),first_harvest=min([e['end'] for e in events if e['mature']],default=None),yield_t_ha_3years=sum(e['yield_t_ha'] for e in events),irrigation_mm_3years=supply,evap_mm_3years=evap,runoff_mm_3years=runoff,active_end=active,events=json.dumps(events,ensure_ascii=False)))
put('crop-diagnostic.csv',crop)
# cash ledger illustrative fictional Lyn only, actual days 28/30/31; fixed salary
# monthly rent and billing on days 1,15, payday 25; initial cash is explicit.
cash=[]
for mode in ['fixed_monthly','day_prorated']:
 for wage in [180000,200000,230000]:
  for food in [1200,1800,2400]:
   bal=100000;annual_income=annual_out=0;minimum=bal
   for y in [2301,2302,2303]:
    for m,n in enumerate([31,28,31,30,31,30,31,31,30,31,30,31],1):
     s=bal;inc=out=0;low=bal
     for d in range(1,n+1):
      cost=food+300+(70000 if d==1 else 0)+(12000 if d==15 else 0)+(5000 if d==20 else 0)
      pay=(wage if mode=='fixed_monthly' else round(wage*12*n/365)) if d==25 else 0
      bal+=pay-cost;inc+=pay;out+=cost;low=min(low,bal);minimum=min(minimum,bal)
     assert bal==s+inc-out
     cash.append(dict(mode=mode,monthly_nominal=wage,food_daily=food,year=y,month=m,days=n,start=s,pay=inc,outflow=out,minimum_cash=low,end=bal,shortfall=max(0,-low)))
     annual_income+=inc;annual_out+=out
   assert bal==100000+annual_income-annual_out
put('household-cash.csv',cash)
summary={'national_records':len(national),'global_rows':len(agg),'time_rows':len(time),'factory_cases':len(factory),'buffer_year_rows':len(res),'crop_cases':len(crop),'cash_month_rows':len(cash),'note':'all design arithmetic or synthetic tests; no capacity/implementation/actual geography approval'}
(P/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
print(summary)
