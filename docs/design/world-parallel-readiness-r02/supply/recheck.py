"""R02 independent limited candidate robustness, no source or delivery admission."""
import csv,json,hashlib,pathlib,collections,math
D=pathlib.Path(__file__).parent; S=D/'sources'; P='livs-priority-protein-r01/'; C=P+'case-PRIORITY_TRADE_NO_NEW_SOURCE/'
ROOT=D.parent.parent/'parallel-r01'; FIX='de9d5abefe5c826a77a650713f81b01b5f7d2c7e'; CS=['N03','N06']; DAYS=[31,28,31,30,31,30,31,31,30,31,30,31]
def rows(p):return list(csv.DictReader((S/p).open(),delimiter='\t'))
def f(r,k): return float(r[k])
def put(name,rs):
 assert rs
 with (D/name).open('w') as h:
  w=csv.DictWriter(h,fieldnames=rs[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rs)
def group(rs,*keys):
 g=collections.defaultdict(list)
 for r in rs:g[tuple(r[k] for k in keys)].append(r)
 return g
def ss(rs,key):return sum(f(r,key) for r in rs)
def rnd(n):return round(n,3)
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
tests=[]
def check(n,c):
 tests.append({'test':n,'passed':bool(c)}); assert c,n
for r in json.loads((D/'source-lock.json').read_text())['records']:
 p=S/r['path'];check('hash:'+r['path'],h(p)==r['sha256'] and p.stat().st_size==r['bytes'] and r['source_commit']==FIX)
pm=json.loads((ROOT/'PUBLICATION-MANIFEST.json').read_text()); pub={r['path']:r for r in pm['files']}
for p in ['climate/results/intake-month-handoff.tsv','climate/results/country-month-handoff.tsv','climate/F06-NATURAL-HANDOFF.json','supply/country-dependency-177.tsv','supply/P1-fixed-delivery-stress-885.tsv']:
 q=ROOT/p; check('R01 publication '+p,h(q)==pub[p]['sha256'] and q.read_bytes()==(ROOT/'readback/restored'/p).read_bytes())
econ={r['country_id']:r for r in rows('livs-economy-r01/177-country-economy-candidates.tsv')}
check('P0 177/500m/350m',len(econ)==177 and ss(econ.values(),'population_P0')==500000000 and ss(econ.values(),'urban_P0')==350000000)
food=rows(C+'country-daily-food-outcomes.tsv'); check('food unique 177*5',len(group(food,'country_id','commodity'))==885 and all(r['actual_delivery']=='False' for r in food))
check('food finite demand closure',all(int(r['consumed_kg'])+int(r['unmet_kg'])==int(r['demand_kg']) for r in food))
F=group(food,'country_id'); summary=[]
for cid in CS:
 e=econ[cid]; rr=F[(cid,)]; summary.append({'country_id':cid,'name':e['name'],'population_P0':int(e['population_P0']),'area_km2':e['area_km2'],'annual_food_demand_kg':int(ss(rr,'demand_kg')),'food_gap_kg':int(ss(rr,'unmet_kg')),'animal_gap_kg':int(next(r['unmet_kg'] for r in rr if r['commodity']=='animal')),'actual_supply':False})
old=list(csv.DictReader((ROOT/'supply/country-dependency-177.tsv').open(),delimiter='\t'))
ob={r['country_id']:r for r in old}
for x in summary:
 r=ob[x['country_id']]; check('P0 exact priority population '+x['country_id'],int(r['P0_W130_population'])==x['population_P0'] and int(r['no_new_source_demand_kg'])==x['annual_food_demand_kg'])
 x.update({'population_P1_alternative':int(r['P1_population_alternative']),'P1_fixed_delivery_stress_gap_kg':r['P1_fixed_delivery_stress_unmet_kg'],'P1_adopted':False})
put('priority-p0-bound.tsv',summary)
# Geo coverage: compare exact intake ID and matched diagnostic rows; never sum overlapping basins.
hubs=rows(P+'priority-hub-cold-targets.tsv'); water=rows(P+'priority-water-source-candidates.tsv')
geo=rows(P+'priority-geographic-field-envelope.tsv'); shapes=rows(P+'priority-local-route-shapes.tsv')
intakes=list(csv.DictReader((ROOT/'climate/results/intake-month-handoff.tsv').open(),delimiter='\t'))
ig=group(intakes,'country_id','hub_id','intake_cell'); gs=group(geo,'country_id','hub_id'); hg=group(hubs,'country_id','hub_id')
hrows=[]
for w in water:
 if w['country_id'] not in CS:continue
 c=w['country_id']; k=(c,w['hub_id']); hr=hg[k][0]; irr=ig.get(k+(w['candidate_intake_cell'],),[]); g=gs[k]; 
 check('geo unique cells '+w['hub_id'],len({x['cell_id'] for x in g})==len(g))
 check('intake qualified false '+w['hub_id'],all(r['allow_as_supply']=='False' and r['withdrawal_qualified']=='False' for r in irr))
 hrows.append({'country_id':c,'hub_id':w['hub_id'],'reference_cell':hr['candidate_reference_cell'],'field_cells':len(g),'field_area_ha':rnd(ss(g,'allocated_total_ha')),'candidate_intake_cell':w['candidate_intake_cell'] or 'MISSING','basin_outlet_id':w['basin_outlet_id'] or 'MISSING','intake_path_km':w['intake_path_km'] or 'MISSING','max_field_path_km':hr['max_field_to_hub_path_km'],'max_road_real_h':hr['max_road_physical_real_h'],'matched_old_diagnostic_months':len(irr),'min_diagnostic_runoff_m3_world_month':rnd(min(f(x,'runoff_upstream_m3') for x in irr)) if irr else 'UNKNOWN','max_diagnostic_runoff_m3_world_month':rnd(max(f(x,'runoff_upstream_m3') for x in irr)) if irr else 'UNKNOWN','candidate_coastal_cell':w['candidate_coastal_source_cell'] or 'MISSING','qualification':'DIAGNOSTIC_ONLY','actual_intake':False})
check('geo no duplicate cell across hubs',len({(r['country_id'],r['cell_id']) for r in geo if r['country_id'] in CS})==len([r for r in geo if r['country_id'] in CS]))
for r in hrows:r['field_geometry_scope']='PRIOR_MAX_ENVELOPE_NOT_TRAINING075_ACTIVE_FARMS'
put('hub-intake-crosswalk.tsv',hrows)
ww={(r['country_id'],r['hub_id']):r for r in water}; pathout=[]
for (cid,hub,kind),rr in group(shapes,'country_id','hub_id','route_kind').items():
 if cid not in CS:continue
 rr=sorted(rr,key=lambda r:int(r['seq'])); ids=[int(r['cell_id']) for r in rr]
 check('route contiguous seq '+cid+hub+kind,[int(r['seq']) for r in rr]==list(range(len(rr))))
 check('route starts hub '+cid+hub+kind,ids[0]==int(hg[(cid,hub)][0]['candidate_reference_cell']))
 check('route 4-neighbor steps '+cid+hub+kind,all(abs(a-b) in [1,3000] for a,b in zip(ids,ids[1:])))
 if kind in ['water_intake','coastal_source']:
  key='candidate_intake_cell' if kind=='water_intake' else 'candidate_coastal_source_cell'
  check('route endpoint '+cid+hub+kind,ids[-1]==int(ww[(cid,hub)][key]))
 else:check('farm endpoint '+cid+hub+kind,ids[-1] in {int(r['cell_id']) for r in gs[(cid,hub)]})
 pathout.append({'country_id':cid,'hub_id':hub,'kind':kind,'cells':len(rr),'start_cell':ids[0],'end_cell':ids[-1],'actual_road_or_pipeline':False})
put('geo-route-crosswalk.tsv',pathout)

# Monthly water envelope replay: same capture and scheduled uses, domestic first, food second, no new water.
wbase=group([r for r in rows(P+'trade-investment-target/priority-monthly-land-water-animal.tsv') if r['case']=='TRADE25_TRAINING075'],'country_id')
oldcap={r['country_id']:f(r,'water_capacity_m3') for r in rows(P+'priority-monthly-land-water-animal.tsv') if r['case']=='STRICT_NORMAL'}
wout=[];ws=[]
for cid in CS:
 rr=sorted(wbase[(cid,)],key=lambda r:int(r['month'])); cap=f(rr[0],'water_capacity_m3'); start=f(rr[0],'water_open_m3')
 check('water 12 months '+cid,len(rr)==12 and all(f(r,'conditional_extra_source_m3')==0 for r in rr))
 check('water original ledger '+cid,all(abs(f(r,'water_open_m3')+f(r,'capture_m3')-f(r,'domestic_industry_served_m3')-f(r,'human_herd_feed_water_m3')-f(r,'water_overflow_m3')-f(r,'water_close_m3'))<0.005 for r in rr))
 check('water original cyclic '+cid,all(abs(f(rr[i],'water_close_m3')-f(rr[(i+1)%12],'water_open_m3'))<.005 for i in range(12)))
 for tag,fac,st,limit in [('matched_candidate',1,start,cap),('greedy_candidate',1,start,cap),('strict_storage',1,min(start,oldcap[cid]),oldcap[cid]),('capture_90',.9,start,cap),('capture_75',.75,start,cap),('capture_50',.5,start,cap),('empty_opening',1,0,cap),('empty_strict_75',.75,0,oldcap[cid])]:
  x=st; ds=fs=over=0; bad=0; mw=[]
  for r in rr:
   capture=f(r,'capture_m3')*fac; domestic=f(r,'domestic_industry_served_m3'); planned=f(r,'human_herd_feed_water_m3')
   avail=x+capture; a=min(avail,domestic); b=min(avail-a,planned); ov=max(0,avail-a-b-limit); ov=max(ov,min(avail-a-b,f(r,'water_overflow_m3'))) if tag=='matched_candidate' else ov; close=avail-a-b-ov; 
   check('bounded water '+cid+tag+r['month'],min(a,b,ov,close)>=-1e-6 and close<=limit+1e-5 and abs(avail-a-b-ov-close)<1e-4)
   gd=domestic-a; gf=planned-b; ds+=gd;fs+=gf;over+=ov;bad+=int(gd+gf>1)
   mw.append({'country_id':cid,'scenario':tag,'month':r['month'],'opening_m3':rnd(x),'candidate_capture_m3':rnd(capture),'domestic_requirement_m3':rnd(domestic),'domestic_gap_m3':rnd(gd),'planned_crop_herd_feed_m3':rnd(planned),'crop_herd_feed_gap_m3':rnd(gf),'overflow_m3':rnd(ov),'closing_m3':rnd(close),'storage_cap_m3':rnd(limit),'new_source_m3':0,'actual_water':False}); x=close
   if tag=='matched_candidate': check('water original closure '+cid+r['month'],abs(x-f(r,'water_close_m3'))<.01)
  wout+=mw;ws.append({'country_id':cid,'scenario':tag,'capture_fraction':fac,'opening_m3':rnd(st),'closing_m3':rnd(x),'storage_cap_m3':rnd(limit),'domestic_gap_m3':rnd(ds),'crop_herd_feed_gap_m3':rnd(fs),'overflow_m3':rnd(over),'months_with_deficit':bad,'actual_water':False})
put('water-monthly-counterfactual.tsv',wout);put('water-annual-sensitivity.tsv',ws)
# Original supplier stock / regional arrivals: source loss not erased, no double-counted export.
ship=[r for r in rows(P+'regional-feed-shipments.tsv') if r['case']=='FEED_TRADE_25']; source=[r for r in rows(P+'regional-feed-source-stock-ledger.tsv') if r['case']=='FEED_TRADE_25']; arr=[r for r in rows(P+'regional-feed-target-arrivals.tsv') if r['case']=='FEED_TRADE_25']
sg=group(ship,'source','target','ingredient'); shg=group(ship,'source','ingredient','departure_month')
dkg=group(source,'source','ingredient'); srcout=[]
for k,rr in dkg.items():
 rr=sorted(rr,key=lambda r:int(r['month']))
 check('source feed stock closure '+str(k),all(abs(f(r,'stock_open_kg')+f(r,'harvest_kg')-f(r,'ship_kg')-f(r,'stock_close_kg'))<2 for r in rr))
 check('source feed stock continuous '+str(k),all(abs(f(rr[i],'stock_close_kg')-f(rr[i+1],'stock_open_kg'))<2 for i in range(11)))
 for r in rr:
  gross=ss(shg.get(k+(r['month'],),[]),'gross_kg')
  check('source shipments match '+str(k)+r['month'],abs(gross-f(r,'ship_kg'))<3)
 srcout.append({'source':k[0],'ingredient':k[1],'opening_kg':rnd(f(rr[0],'stock_open_kg')),'harvest_kg':int(ss(rr,'harvest_kg')),'gross_sent_kg':int(ss(rr,'ship_kg')),'closing_kg':rnd(f(rr[-1],'stock_close_kg')),'candidate_actual':False})
put('feed-source-ledger.tsv',srcout)
arrg=group(arr,'country_id','ingredient')
for k,rr in arrg.items():
 a=ss(rr,'conditional_arrival_kg'); b=sum(f(s,'arriving_net_kg') for s in ship if s['target']==k[0] and s['ingredient']==k[1]);check('year feed arrivals '+str(k),abs(a-b)<=len(rr))
for r in ship:check('feed route net <= gross '+r['source']+r['target']+r['ingredient']+r['departure_month'],0<=f(r,'arriving_net_kg')<=f(r,'gross_kg'))
routes=rows(P+'regional-feed-source-path-candidates.tsv'); rg=group(routes,'source','target'); srows=[]
for k,rr in sg.items():
 sourceid,target,ing=k; a=rg[(sourceid,target)][0]
 srows.append({'source':sourceid,'target':target,'ingredient':ing,'gross_departure_kg':int(ss(rr,'gross_kg')),'net_arrival_kg':int(ss(rr,'arriving_net_kg')),'transport_loss_kg':int(ss(rr,'gross_kg')-ss(rr,'arriving_net_kg')),'route_edges':a['path_edges'],'lead_world_days':a['world_days'],'physical_real_h':a['travel_real_h'],'annual_unused_water_source_candidate_m3':a['annual_unallocated_water_m3'],'actual_capacity':False})
put('feed-corridor-dependency.tsv',srows)
# Donor water/worker budgets shared across recipients; annual envelopes only.
ef=[r for r in rows(P+'regional-feed-export-field-plan.tsv') if r['case']=='FEED_TRADE_25']
er=group(ef,'country_id'); rsby=group(routes,'source'); ew=[]
for (src,),rr in er.items():
 caps=rsby[(src,)]
 def one(k):
  vals={f(x,k) for x in caps};check('donor cap not duplicated '+src+k,len(vals)==1);return vals.pop()
 wcap=one('annual_unallocated_water_m3'); workcap=one('conditional_other_sector_transfer_cap'); existing=one('existing_unused_worker_candidate'); wused=ss(rr,'water_m3'); used=ss(rr,'workers')
 check('donor annual candidate water cap '+src,wused<=wcap+.01);check('donor worker cap '+src,used<=workcap+existing+.01)
 for fac in [1,.75,.5,.25,0]:
  ew.append({'source':src,'water_availability_fraction':fac,'annual_candidate_unused_water_m3':rnd(wcap),'required_export_crop_water_m3':rnd(wused),'annual_water_gap_m3':rnd(max(0,wused-fac*wcap)),'workers_required':rnd(used),'existing_unused_workers_candidate':rnd(existing),'conditional_transfer_cap':rnd(workcap),'worker_gap_without_transfer':rnd(max(0,used-existing)),'candidate_harvest_kg':int(ss(rr,'net_feed_kg')),'actual_water_or_crop':False})
put('feed-donor-finite-budget.tsv',ew)
# Inventory stress, local harvest/requirements held fixed; independent of water case, not combined.
feed=group([r for r in rows(P+'trade-investment-target/priority-feed-material-inventory.tsv') if r['case']=='TRADE25_TRAINING075'],'country_id','ingredient')
fout=[];fsummary=[]
for (cid,ing),rr in feed.items():
 assert cid in CS
 rr=sorted(rr,key=lambda r:int(r['month'])); cap=f(rr[0],'storage_cap_kg'); start=f(rr[0],'opening_kg')
 check('feed original mass '+cid+ing,all(abs(f(r,'opening_kg')+f(r,'harvest_kg')+f(r,'conditional_import_kg')-f(r,'unused_feed_kg')-f(r,'feed_used_kg')-f(r,'closing_kg'))<2 for r in rr))
 check('feed original cyclic '+cid+ing,all(abs(f(rr[i],'closing_kg')-f(rr[(i+1)%12],'opening_kg'))<2 for i in range(12)))
 for tag,fac,st,capf in [('matched_candidate',1,start,1),('arrival_90',.9,start,1),('arrival_75',.75,start,1),('arrival_50',.5,start,1),('arrival_0',0,start,1),('empty_opening',1,0,1),('half_storage',1,min(start,cap/2),.5)]:
  x=st; unmet=excess=0; bad=0
  for r in rr:
   har=f(r,'harvest_kg'); ar=f(r,'conditional_import_kg')*fac; req=f(r,'feed_used_kg')
   avail=x+har+ar; served=min(avail,req); overflow=max(0,avail-served-cap*capf); close=avail-served-overflow 
   # Original unused represents withheld material; baseline allocate it as a separate planned output, not assume extra feed.
   planned_unused=min(close,f(r,'unused_feed_kg')); close-=planned_unused
   gap=req-served; unmet+=gap; excess+=overflow+planned_unused;bad+=int(gap>1)
   check('feed counterfactual ledger '+cid+ing+tag+r['month'],abs(avail-served-overflow-planned_unused-close)<.001 and 0<=close<=cap*capf+1e-4)
   fout.append({'country_id':cid,'ingredient':ing,'scenario':tag,'month':r['month'],'opening_kg':rnd(x),'harvest_kg':rnd(har),'conditional_arrival_kg':rnd(ar),'requirement_kg':rnd(req),'served_kg':rnd(served),'gap_kg':rnd(gap),'unused_or_overflow_kg':rnd(overflow+planned_unused),'closing_kg':rnd(close),'actual_adequacy':False});x=close
   if tag=='matched_candidate': check('feed original close '+cid+ing+r['month'],abs(x-f(r,'closing_kg'))<.02)
  fsummary.append({'country_id':cid,'ingredient':ing,'scenario':tag,'opening_kg':rnd(st),'closing_kg':rnd(x),'unmet_kg':rnd(unmet),'unused_or_overflow_kg':rnd(excess),'months_with_deficit':bad,'actual_adequacy':False})
put('feed-monthly-counterfactual.tsv',fout);put('feed-annual-sensitivity.tsv',fsummary)
# Dispatch concentration: preserve all countries' original allocations; no reallocation and no receipt assertion.
disp=rows(C+'shortest-route-dispatch.tsv'); cold=rows(C+'cold-equipment-and-energy-targets.tsv'); wh=rows(C+'seasonal-warehouse-capacity.tsv'); cg={r['country_id']:r for r in cold}; wg=group(wh,'country_id','commodity'); an={r['country_id']:r for r in food if r['commodity']=='animal'}
inb=group([r for r in disp if r['commodity']=='animal'],'destination')
cout=[]; rout=[]; impacts=[]
for cid in an:
 rr=inb.get((cid,),[]); by=collections.Counter()
 for r in rr:by[r['source']]+=int(r['gross_shipped_kg'])
 gross=by.total(); a=an[cid]; rec=f(a,'received_kg'); gap=f(a,'unmet_kg')
 if gross:
  for src,n in by.most_common():
   rout.append({'destination':cid,'source':src,'gross_animal_dispatch_kg':n,'fraction_of_gross':round(n/gross,8),'actual_delivery':False})
  for src in ['P107','N02','N05']:
   share=by[src]/gross; exp=rec*share*.5
   impacts.append({'country_id':cid,'scenario':src+'_gross_dispatch_halved','baseline_gap_kg':int(gap),'inbound_gross_share':round(share,8),'receipt_exposure_proxy_kg':rnd(exp),'gap_if_proxy_unreplaced_kg':rnd(gap+min(exp,f(a,'consumed_kg'))),'actual_supply':False})
 if cid in CS:
  cc=cg[cid]; ww=wg[(cid,'animal')][0]
  for days in [7,14,30]:
   inbound_need=rec/365*days; peak=f(cc,'frozen_stock_peak_kg'); storage=f(ww,'warehouse_preserved_kg')
   cout.append({'country_id':cid,'interruption_world_days':days,'inbound_mean_kg_day':rnd(rec/365),'inbound_receipt_exposure_kg':rnd(inbound_need),'peak_frozen_stock_kg':int(peak),'candidate_preserved_capacity_kg':int(storage),'residual_exposure_if_all_peak_stock_available_kg':rnd(max(0,inbound_need-peak)),'empty_capacity_is_not_stock':True,'actual_supply':False})
put('animal-corridor-concentration-177.tsv',rout);put('animal-corridor-regional-exposure.tsv',impacts);put('cold-buffer-exposure.tsv',cout)
check('all no actual food',all(x['actual_supply'] is False for x in impacts+cout) and all(x['actual_water'] is False for x in ws))
# A minimal binding gate: never turn R02/legacy observations into qualified physical resources.
def can_admit(d):
 required={'world_id','snapshot_id','branch_id','population_version','unit','scenario','geography_hash','drainage_hash','qualified_source','qualified_inventory','actual_delivery'}
 return required<=d.keys() and d['population_version']=='P0' and d['unit']=='kg' and d['scenario']=='PRIORITY_TRADE_NO_NEW_SOURCE' and d['geography_hash']=='8820467565c5ff6b7e9d32d67901dbc3a8904f78d11371dd0fc1f42b3b3305d3' and d['drainage_hash']=='2d5ee45a5809a2289c86dc1f008f305a190803f94ab6bd6dfd3773bb4d5fdc81' and all(d[k] is True for k in ['qualified_source','qualified_inventory','actual_delivery']) and all(d[k] not in ('','MISSING',None) for k in ['world_id','snapshot_id','branch_id'])
mock={'world_id':'TEST_ONLY','branch_id':'TEST_ONLY','snapshot_id':'TEST_ONLY','population_version':'P0','unit':'kg','scenario':'PRIORITY_TRADE_NO_NEW_SOURCE','geography_hash':'8820467565c5ff6b7e9d32d67901dbc3a8904f78d11371dd0fc1f42b3b3305d3','drainage_hash':'2d5ee45a5809a2289c86dc1f008f305a190803f94ab6bd6dfd3773bb4d5fdc81','qualified_source':True,'qualified_inventory':True,'actual_delivery':True}
check('synthetic complete shape only',can_admit(mock))
for k,v in [('population_version','P1'),('unit','t'),('scenario','PRIORITY_TRADE_WATER25'),('geography_hash','wrong'),('drainage_hash','wrong'),('qualified_source',False),('qualified_inventory',False),('actual_delivery',False),('snapshot_id','MISSING'),('branch_id','MISSING')]:
 check('binding negative '+k,not can_admit({**mock,k:v}))
result={'status':'CANDIDATE_SENSITIVITY_ONLY_NO_ACTUAL_DELIVERY','fixed_source_commit':FIX,'source_count':len(json.loads((D/'source-lock.json').read_text())['records']),'passed':sum(r['passed'] for r in tests),'checks':tests,'admission':{'qualified_water_sources':0,'actual_food_delivery':False,'no_new_water':True,'production_authorization':False}}
(D/'audit-results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print('PASS checks',result['passed'])
