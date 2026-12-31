"""W139-derived diagnostic: biological progress is independent of dates and demand.
One-dimensional crop physiology only; no new climate calibration or actual cultivar validation."""
from pathlib import Path
import csv,gzip,json,math,glob
import numpy as np
P=Path(__file__).resolve().parent
W=Path('recovered/w139/docs/design/world-local-surface-moist-dynamics-r01/w139-food')
def read(p,sep=','):
 with (gzip.open(p,'rt') if str(p).endswith('.gz') else open(p,encoding='utf-8-sig')) as f:return list(csv.DictReader(f,delimiter=sep))
def put(f,rs):
 with (P/f).open('w',newline='') as w:
  q=csv.DictWriter(w,fieldnames=list(rs[0]));q.writeheader();q.writerows(rs)
ids=['P143','P144','P145','P146','P147'];n=5;days=336
old=read(W/'daily.csv.gz');lookup={(r['scenario'],r['country_id'],int(r['day'])):r for r in old}
pop={(r['scenario'],r['country_id']):tuple(map(int,[r['total'],r['urban'],r['rural']])) for f in sorted(Path('livs-country-specific-r01').glob('population-sensitivity-*.tsv')) for r in read(f,'\t')}
area=np.array([float(lookup['PLAN_BASE',c,1]['plot_area_ha']) for c in ids]);weights=np.array([.2,.25,.4,.15]);kc=np.array([.45,.8,1.15,.65])
def alloc(req,cap):
 req=np.maximum(0,req);return req*min(1,cap/max(req.sum(),1e-30))
def crop():
 return dict(active=False,cycle=0,sow=0,age=0.,gdd=0.,pot=np.zeros(4),actual=np.zeros(4),heat=0.,heat_days=0.)
cases=[('old_replay',1,'W139','PLAN_BASE',False,14,False)]
for speed in [1,2,3,4,365/56]:
 for repeat in [False,True]:cases.append((f'P1_{speed:.5g}_'+('repeat_dry' if repeat else 'base'),speed,'P1_screen6','PLAN_DRY25' if repeat else 'PLAN_BASE',repeat,16,True))
allrows=[];events=[];summary=[];checks=[]
for name,speed,mode,clim,repeat,reserve,first in cases:
 gross=np.array([float(lookup[clim,c,1]['gross_household_water_demand_m3']) if mode=='W139' else (pop[mode,c][1]*120+pop[mode,c][2]*80)/750 for c in ids])
 food=np.array([float(lookup[clim,c,1]['cereal_demand_t']) if mode=='W139' else pop[mode,c][0]*.4/1000 for c in ids])
 state=[crop() for _ in ids];soil=np.zeros(n);stock=np.zeros(n);grain=np.zeros(n);daily=[]
 for d in range(1,days+1):
  closed=repeat and d>=71 and (d-71)%56<14
  rr=[lookup[clim,c,d] for c in ids]
  T=np.array([float(r['temperature_C']) for r in rr]);rain=np.array([float(r['crop_liquid_mm']) for r in rr])*.65;cap=np.array([float(r['local_capture_m3']) for r in rr])
  # same climate, field size, root storage and water physical quantity; no new catchment.
  stage=np.full(n,-1,dtype=int)
  for i,c in enumerate(state):
   if not c['active'] and (d-1)%56 in (0,28) and 5<=T[i]<=30:
    seq=c['cycle']+1;state[i]=crop();c=state[i];c.update(active=True,cycle=seq,sow=d)
   if c['active']:stage[i]=np.searchsorted([.1,.35,.8,1.],min(c['gdd']/2430,.999999),side='right')
  oldsoil=soil.copy();dr=np.maximum(0,soil+rain-80);soil=np.minimum(80,soil+rain)
  potential=np.array([550/135*kc[s]/.85*speed if s>=0 else 1. for s in stage]);rain_et=np.minimum(soil,potential);soil-=rain_et
  irrig_req=np.where(stage>=0,(potential-rain_et)*area*10/.7,0.)
  water_start=stock.copy();water_loss=.001*stock;avail=stock-water_loss+cap;ext=np.zeros(n)
  extcap=0 if closed else 6000000/14
  def water(req,floor=0):
   nonlocal_dummy=0
   a=np.minimum(req,np.maximum(0,avail-floor));avail[:]-=a
   b=alloc(np.minimum(req-a,np.maximum(0,gross*2.5-ext)) if not closed else np.zeros(n),max(0,extcap-ext.sum()))
   ext[:]+=b;return a+b
  def refill():
   b=alloc(np.minimum(np.maximum(0,gross*reserve-avail),np.maximum(0,gross*2.5-ext)) if not closed else np.zeros(n),max(0,extcap-ext.sum()))
   ext[:]+=b;avail[:]+=b
  home=water(gross)
  if first:refill()
  irrig=water(irrig_req,gross*reserve if first else 0.)
  if not first:refill()
  stock=np.minimum(gross*reserve,avail);spill=avail-stock
  et=rain_et+irrig*.7/(area*10)
  harvest=np.zeros(n)
  for i,c in enumerate(state):
   s=stage[i]
   if s<0:continue
   c['pot'][s]+=potential[i];c['actual'][s]+=et[i];c['age']+=speed;c['gdd']+=max(0,min(T[i],26))*speed
   if s in (1,2):c['heat']+=max(0,T[i]-26)*speed;c['heat_days']+=speed
   if (c['age']>=120 and c['gdd']>=2430) or c['age']>=200:
    mature=c['age']>=120 and c['gdd']>=2430
    ratios=np.divide(c['actual'],c['pot'],out=np.zeros(4),where=c['pot']>0)
    wf=float(np.clip(1-1.15*np.dot(weights,1-np.clip(ratios,0,1)),0,1));hf=float(np.clip(1-.04*c['heat']/max(c['heat_days'],1),0,1))
    harvest[i]=area[i]*4.229*.85*wf*hf if mature else 0
    events.append(dict(case=name,country=ids[i],sow_day=c['sow'],end_day=d,calendar_days=d-c['sow']+1,bio_age_days=c['age'],gdd=c['gdd'],ET_mm=float(c['pot'].sum()),actual_ET_mm=float(c['actual'].sum()),water_factor=wf,heat_factor=hf,harvest_t=harvest[i],mature=mature))
    c['active']=False
  # Existing W139 cereal ledger (no grain lead here); separate multi-commodity logistics follows.
  grain_start=grain.copy();grain_loss=grain*.0015;usable=grain-grain_loss+harvest
  imports=alloc(np.minimum(np.maximum(0,food*22-usable),0 if closed else 2500),0 if closed else 16000/14)
  eat=np.minimum(food,usable+imports);grain=np.minimum(food*21,usable+imports-eat);discard=usable+imports-eat-grain
  wr=np.max(abs(water_start-water_loss+cap+ext-home-irrig-spill-stock));fr=np.max(abs(grain_start-grain_loss+harvest+imports-eat-discard-grain));sr=np.max(abs(oldsoil+rain+irrig*.7/(area*10)-dr-et-soil))
  assert wr<1e-6 and fr<1e-7 and sr<1e-7 and min(stock.min(),grain.min(),soil.min())>=-1e-8
  assert sum(ext)<=extcap+1e-6 and sum(imports)<=(0 if closed else 16000/14)+1e-6
  for i,c in enumerate(ids):
   if mode=='W139':
    oldr=rr[i];matches=[('cereal_harvest_t',harvest[i]),('irrigation_gross_m3',irrig[i]),('water_end_m3',stock[i]),('grain_end_t',grain[i]),('cereal_import_t',imports[i])]
    for key,val in matches:assert abs(val-float(oldr[key]))<1e-5,(d,c,key,val,oldr[key])
   daily.append(dict(case=name,country=c,day=d,closed=closed,rate=speed,water_demand_m3=gross[i],water_unmet_net_m3=(gross[i]-home[i])*.75,water_end_m3=stock[i],external_water_m3=ext[i],irrig_requested_m3=irrig_req[i],irrig_delivered_m3=irrig[i],crop_age_end=state[i]['age'],crop_active=state[i]['active'],grain_demand_t=food[i],grain_harvest_t=harvest[i],grain_import_t=imports[i],grain_unmet_t=food[i]-eat[i],grain_end_t=grain[i],grain_loss_t=grain_loss[i],grain_discard_t=discard[i]))
  if d%56==0:
   a=[r for r in daily if d-55<=r['day']<=d]
   allrows.append(dict(case=name,year=d//56,rate=speed,harvest_t=sum(r['grain_harvest_t'] for r in a),grain_import_t=sum(r['grain_import_t'] for r in a),grain_unmet_t=sum(r['grain_unmet_t'] for r in a),water_unmet_net_m3=sum(r['water_unmet_net_m3'] for r in a),irrig_requested_m3=sum(r['irrig_requested_m3'] for r in a),irrig_delivered_m3=sum(r['irrig_delivered_m3'] for r in a),external_water_m3=sum(r['external_water_m3'] for r in a),water_end_m3=sum(stock),grain_end_t=sum(grain)))
 ev=[e for e in events if e['case']==name and e['mature']]
 summary.append(dict(case=name,rate=speed,repeat_outage=repeat,harvest_events=len(ev),first_harvest_day=min([e['end_day'] for e in ev],default=None),max_harvest_duration=max([e['calendar_days'] for e in ev],default=None),harvest_t=sum(r['grain_harvest_t'] for r in daily),water_unmet_net_m3=sum(r['water_unmet_net_m3'] for r in daily),irrig_requested_m3=sum(r['irrig_requested_m3'] for r in daily),irrig_delivered_m3=sum(r['irrig_delivered_m3'] for r in daily),external_water_m3=sum(r['external_water_m3'] for r in daily),grain_import_t=sum(r['grain_import_t'] for r in daily),grain_unmet_t=sum(r['grain_unmet_t'] for r in daily),grain_demand_t=sum(r['grain_demand_t'] for r in daily),actual_capacity=''))
 if name in ['P1_3_base','P1_3_repeat_dry','P1_1_repeat_dry']:
  put(name+'-daily.csv', daily)
 print(summary[-1],flush=True)
put('crop-events.csv',events);put('crop-yearly.csv',allrows);put('crop-summary.csv',summary)
print('old matched 336 days x 5 countries x 5 fields')
