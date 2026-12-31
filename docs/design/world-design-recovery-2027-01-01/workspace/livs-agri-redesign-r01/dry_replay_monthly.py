# Fixed normal allocation, no re-planting or extra water. Dry climate applied to same cells/calendar.
import plan as core
from plan import *
P=P/"monthly-fresh-optimized";core.P=P
q=[r for r in read(P/'country-crop-sowing-plan.tsv') if r['scenario']=='NORMAL'];prof={p[0]:p for p in allprofiles};by=C.defaultdict(list)
for r in q:by[r['country_id']].append(r)
out=[];ledger=[]
for c in codes:
 ci=climate_input('DRY_HOT',c);opts=[]
 for r in by[c]:
  p=prof[r['profile']];s=int(r['sow_month'])-1;a=float(r['area_ha'])/1000;x=option('DRY_HOT',c,p,s,ci)
  # If new temperature does not allow this crop, lost crop, field remains reserved but no further irrigation credited.
  if x is None:continue
  opts.append((a,x))
 req=np.array([a*x['ir'] for a,x in opts]) if opts else np.empty((0,12));serve=np.zeros_like(req)
 stock=0
 for y in range(2):
  for m in range(12):
   available=stock+ci['inflow'][m];dom=min(available,ci['dom'][m]);available-=dom;total=req[:,m].sum();take=min(total,available);available-=take;stock=min(ci['capac'],available)
   if y==1:
    if total:serve[:,m]=req[:,m]*take/total
    ledger.append(dict(country_id=c,month=m+1,domestic_gap_m3=round((ci['dom'][m]-dom)*1e6),irrigation_gap_m3=round((total-take)*1e6),closing_water_m3=round(stock*1e6),actual_supply=False))
 harvest=C.defaultdict(float);feed=np.zeros(12);animal=np.zeros(12)
 for i,(a,x) in enumerate(opts):
  ratio=serve[i].sum()/req[i].sum() if req[i].sum()>0 else 1
  critical=np.min(np.divide(serve[i],req[i],out=np.ones(12),where=req[i]>1e-9));scale=.75*ratio+.25*critical
  for m in range(12):
   gross=a*x['gross']*x['monthly'][m]*scale;net=gross*.85
   if x['k']=='feed':feed[m]+=net
   elif x['k']=='animal':animal[m]+=gross
   else:harvest[x['k'],m]+=net
 # fixed normal feed storage cap remains 180 days of planned annual animal gross. Feed no new imports.
 maxfeed=sum(float(r['gross_kg'])/1e6*2.5*180/365 for r in by[c] if r['commodity']=='animal');st=0
 for y in range(2):
  for m in range(12):
   st+=feed[m];g=min(animal[m],st/2.5);st=min(maxfeed,st-g*2.5)
   if y==1:harvest['animal',m]+=g*.85
 for k in K:
  demand=int(oldfood[c,k]['demand_kg']);dm=np.floor(demand*DAYS/365).astype(np.int64);dm[-1]+=demand-dm.sum()
  for m in range(12):out.append(dict(scenario='DRY_FIXED_NORMAL',country_id=c,commodity=k,month=m+1,days=int(DAYS[m]),net_harvest_kg=math.floor(harvest[k,m]*1e6),demand_kg=int(dm[m]),actual_production=False))
wr('fixed-normal-plan-dry-harvest.tsv',out);wr('fixed-normal-plan-dry-water.tsv',ledger)
print('fixed dry production Mt',sum(r['net_harvest_kg'] for r in out)/1e9)
