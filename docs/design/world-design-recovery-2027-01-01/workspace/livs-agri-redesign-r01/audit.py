from pathlib import Path
import csv,json,numpy as np,collections as C,math,hashlib
P=Path(__file__).resolve().parent;B=P.parent;M=P/'monthly-fresh-optimized';S=B/'livs-minashiro-south-r02';PR=B/'livs-production-logistics-r01'
def read(p):return list(csv.DictReader(p.open(encoding='utf-8-sig'),delimiter='\t'))
def wr(n,rs):
 with (P/n).open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rs)
E={r['country_id']:r for r in read(B/'livs-economy-r01/177-country-economy-candidates.tsv')};G={r['country_id']:r for r in read(B/'livs-history-society-r05/geo-177-crosswalk.tsv')};codes=sorted(E);F=json.loads((PR/'physical-profiles.json').read_text())['food'];K=list(F);DAYS=[31,28,31,30,31,30,31,31,30,31,30,31]
assert sum(int(r['population_P0']) for r in E.values())==500000000
edge={}
for r in read(S/'overlay-grade12-borders.tsv'):
 if r['path_found']=='1':edge['L-'+r['country_a']+'-'+r['country_b']]=(3723000.,float(r['distance_km'])/70+.5)
for r in read(S/'overlay-grade12-sea30.tsv'):
 h=(float(r['land_feeder_a_km'])+float(r['land_feeder_b_km']))/70+(float(r['sea_distance_km'])+float(r['coast_interface_km']))/25+1;edge['S30-'+r['country_a']+'-'+r['country_b']]=(5584500.,h)
terms={r['country_id']:int(r['capacity_t']) for r in read(S/'overlay-terminal-throughput.tsv') if r['scenario']=='CONDITIONAL_OPEN_TARGET'}
checks=[];plan_audits=[]
for dir in [P,P/'seasonal-optimized',M]:
 w=read(dir/'monthly-land-water-feed-plan.tsv');a=read(dir/'annual-country-food-plan.tsv');q=read(dir/'country-crop-sowing-plan.tsv');h=read(dir/'monthly-food-harvest.tsv');r=read(dir/'annual-flow-ceiling.tsv')
 errs=[0.,0.,0.,0.,0.,0.,0.];ct=0
 for x in w:
  n=lambda k:float(x[k]);errs[0]=max(errs[0],abs(n('opening_water_m3')+n('local_capture_m3')-n('domestic_served_m3')-n('irrigation_m3')-n('overflow_m3')-n('closing_water_m3')));errs[1]=max(errs[1],abs(n('feed_open_kg')+n('feed_harvest_kg')-n('feed_consumption_kg')-n('feed_close_kg')));errs[2]=max(errs[2],max(0,n('field_area_ha')-n('land_cap_ha')));ct+=3
  assert n('closing_water_m3')<=n('reservoir_limit_m3')+.002
 for x in a:errs[3]=max(errs[3],max(0,float(x['workers_used_total'])-float(x['workers_limit'])))
 H=C.Counter();importkg=C.Counter();exportkg=C.Counter();ec=C.Counter();tc=C.Counter();em=C.Counter();tm=C.Counter()
 for x in h:H[x['scenario'],x['country_id'],x['commodity']]+=int(x['net_harvest_kg'])
 for x in r:
  sc=x['scenario'];eid=x['edge'];fr=x['from_country'];to=x['to_country'];k=x['commodity'];n=float(x['gross_t']);m=int(x.get('departure_month',0))
  ec[sc,eid]+=n;tc[sc,fr]+=n;tc[sc,to]+=n;exportkg[sc,fr,k]+=n*1000;importkg[sc,to,k]+=n*1000*(1-int(x['loss_rate_bp'])/10000)
  if dir==M:
   if m:
    lead=max(1,math.ceil(edge[eid][1]/(185/60)));carry=min(1,lead/DAYS[m-1]);em[eid,m-1]+=n;tm[fr,m-1]+=n;tm[to,m-1]+=n*(1-carry);tm[to,m%12]+=n*carry
   else:
    for i,days in enumerate(DAYS):em[eid,i]+=n*days/365;tm[fr,i]+=n*days/365;tm[to,i]+=n*days/365
 for x in a:
  key=(x['scenario'],x['country_id'],x['commodity']);assert H[key]==int(x['net_food_kg']);balance=H[key]+importkg[key]+int(x['annual_plan_unmet_kg'])-exportkg[key]-int(x['annual_plan_unused_kg'])-int(x['demand_kg']);errs[4]=max(errs[4],abs(balance))
 for (sc,e),v in ec.items():errs[5]=max(errs[5],max(0,v-edge[e][0]))
 for (sc,c),v in tc.items():errs[6]=max(errs[6],max(0,v-terms[c]))
 assert errs[0]<1.0 and errs[1]<.1 and errs[2]<.002 and errs[3]<.002 and errs[4]<15 and errs[5]<.02 and errs[6]<.02,(dir,errs)
 maxem=max([0]+[max(0,v-edge[e][0]*DAYS[m]/365) for (e,m),v in em.items()]);maxtm=max([0]+[max(0,v-terms[c]*DAYS[m]/365) for (c,m),v in tm.items()])
 assert maxem<.02 and maxtm<.02
 plan_audits.append(dict(plan=dir.name,field_water_feed_rows=len(w),annual_food_rows=len(a),monthly_food_rows=len(h),crop_rows=len(q),flow_rows=len(r),max_water_numeric_residual_m3=errs[0],max_feed_numeric_residual_kg=errs[1],max_land_over_ha=errs[2],max_labor_over_workers=errs[3],max_annual_food_balance_rounding_kg=errs[4],max_edge_capacity_over_t=errs[5],max_terminal_over_t=errs[6],max_month_edge_over_t=maxem,max_month_terminal_over_t=maxtm,actual_supply=False))
# Recompute coastal and lake adjacency on R02 geometry. No capture rights or sustainable biomass claimed.
g=np.load(S/'N08-geography-design-r02.npz');own=g['territory'];sea=g['sea'].astype(bool);depth=g['z'];lake=g['lake']>0
coastal=np.zeros_like(sea);shallow=np.zeros_like(sea);lakeadj=np.zeros_like(sea)
for axis,delta in [(0,1),(0,-1),(1,1),(1,-1)]:
 se=np.roll(sea,delta,axis);sh=np.roll(sea&(depth>=-100)&(depth<0),delta,axis);la=np.roll(lake,delta,axis)
 if axis==0:
  j=0 if delta==1 else -1;se[j]=False;sh[j]=False;la[j]=False
 coastal|=se;shallow|=sh;lakeadj|=la
fish=[];summary=[]
crop=read(M/'country-crop-sowing-plan.tsv');annual=read(M/'annual-country-food-plan.tsv');water=read(M/'monthly-land-water-feed-plan.tsv')
for c in codes:
 mask=own==int(G[c]['stable_grid_index']);co=int((mask&coastal).sum());sh=int((mask&shallow).sum());la=int((mask&lakeadj).sum())
 fish.append(dict(country_id=c,name=E[c]['name'],coastal_land_cells=co,adjacent_shallow_sea_screen_land_cells=sh,lake_adjacent_land_cells=la,marine_fishery_candidate=bool(co),freshwater_candidate=bool(la),actual_fish_stock=False,annual_fish_output_credited_kg=0,required_inputs='海温・塩分・餌/生態量・繁殖・禁漁期・漁港/養殖用地・水質・取水・飼料・冷蔵・持続収穫上限'))
 cr=[r for r in crop if r['country_id']==c];ar=[r for r in annual if r['country_id']==c];ww=[r for r in water if r['country_id']==c];by=C.Counter()
 for r in cr:by[r['profile']]+=int(r['net_kg'])
 # Product profiles with explicitly allocated quantities. Feed crop distinct.
 prod=sum(int(r['net_food_kg']) for r in ar);dem=sum(int(r['demand_kg']) for r in ar)
 summary.append(dict(country_id=c,name=E[c]['name'],region=E[c]['region'],population_P0=E[c]['population_P0'],annual_local_food_kg=prod,annual_demand_kg=dem,local_coverage_pct=round(prod/dem*100,3),top_profile_1=by.most_common(3)[0][0] if by else '稼働ゼロ・外部供給候補',top_profile_2=by.most_common(3)[1][0] if len(by)>1 else '',top_profile_3=by.most_common(3)[2][0] if len(by)>2 else '',worker_use=ar[0]['workers_used_total'],workers_limit=ar[0]['workers_limit'],peak_field_area_ha=max(float(x['field_area_ha']) for x in ww),land_cap_ha=ww[0]['land_cap_ha'],domestic_water_gap_m3=round(sum(float(x['domestic_required_m3'])-float(x['domestic_served_m3']) for x in ww),3),annual_irrigation_m3=round(sum(float(x['irrigation_m3']) for x in ww),3),coastal_fish_survey=bool(co),actual_supply=False))
wr('177-country-fishery-aquaculture-screen.tsv',fish);wr('177-country-production-specialization.tsv',summary)
daily=[]
for dir in [P,P/'seasonal-optimized',M,P/'monthly-fresh-recovery']:
 if not (dir/'daily-case-audit.tsv').is_file():continue
 aud=read(dir/'daily-case-audit.tsv');r=read(dir/'country-daily-food-outcomes.tsv');rows=C.defaultdict(C.Counter)
 for x in r:
  d=int(x['demand_kg']);s=int(x['consumed_kg']);u=int(x['unmet_kg']);assert d==s+u
  for k in ('production','demand','consumed','unmet','expired','overflow','travel_expired','transport_loss','sent','received','processed_input','process_loss','preserved_consumed'):rows[x['scenario']][k]+=int(x[k+'_kg'])
 for x in aud:
  z=rows[x['scenario']];assert all(v==int(x[k]) for k,v in z.items());lhs=sum(int(x[k]) for k in ('opening_stock_kg','opening_transit_kg','opening_processing_kg','production'));rhs=sum(int(x[k]) for k in ('closing_stock_kg','closing_transit_kg','closing_processing_kg','consumed','expired','overflow','travel_expired','transport_loss','process_loss'));assert lhs==rhs and int(x['travel_expired'])==0
  daily.append(x)
wr('independent-planning-audit.tsv',plan_audits);wr('all-daily-scenario-comparison.tsv',daily)
print('plan audits',plan_audits)
print('daily',[(x['scenario'],round(int(x['unmet'])/1e9,3)) for x in daily])
