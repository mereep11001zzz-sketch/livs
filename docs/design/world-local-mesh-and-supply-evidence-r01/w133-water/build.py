from pathlib import Path
import numpy as np, csv,json,hashlib,subprocess,math
P=Path(__file__).resolve().parent; R=P.parent
BASE='13570f7789ed55360dfeb62757e8e902b6f1938a'
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
sources={
'w132-country/country-177-water-demand-and-conditions.csv':'docs/design/world-reference-production-evidence-r01/w132-country/country-177-water-demand-and-conditions.csv',
'w132-country/water-catchment-boundary.csv':'docs/design/world-reference-production-evidence-r01/w132-country/water-catchment-boundary.csv',
'w121-recovered/ecology-source/territorial-allocation-candidate.npz':'docs/design/world-177-natural-review-r01/ledger/territorial-allocation-candidate.npz',
'w133-water/source/water-review.json':'docs/design/world-integrated-natural-r01/water/actual-C/water-review.json',
'w133-water/source/storage-review.json':'docs/design/world-integrated-natural-r01/water/actual-L/storage-review.json',
'w131-country/source/water.json':'docs/design/world-177-natural-review-r01/hydro/five-country-water-review.json',
}
manifest=[]
for f,g in sources.items():
 p=R/f
 a=subprocess.check_output(['git','-C',str(R/'livs-geo-cache'),'rev-parse',BASE+':'+g],text=True).strip()
 b=subprocess.check_output(['git','hash-object',str(p)],text=True).strip()
 assert a==b,(a,b,g)
 manifest.append({'local':f,'repo':g,'git_blob':a,'sha256':sha(p)})
a=np.load(R/'w121-recovered/ecology-source/territorial-allocation-candidate.npz')
owner=a['territorial_index_candidate'].ravel(); land=a['physical_land_candidate'].ravel(); status=a['allocation_status'].ravel()
N=len(owner)
# replay Hstrict exact raw bytes; upstream W121 reconstructed route verified.
expect={'land':'f20a768d0e5eef894f078fe83c87062798f8afa6e2dfda9ff6ac1ce5ca0bad7e',
'out':'c2733b6e098b3af3abf2b7e46f17bdf3e260ce0f08fd32a784c343a88a75e96b',
'next':'49299ff527ecb21911a3a4cdcc780a071fee85b2c3547c01ff4c1b1bdd5679a4',
'acc':'0b4d72c238607280254ceb4d96c21323c6beb98ce7d5f53e0d5a9a51ea2cbde0',
'z':'64e08bc5b05b51e262c385ea3af12655a89b7a9f75535d4640cfc85a810bbf0b'}
arr={}
for k,h in expect.items():
 f=R/f'w121-recovered/terrain-base/Hstrict-{k}.bin'; assert sha(f)==h
 arr[k]=np.fromfile(f,{'land':'u1','z':'<i2'}.get(k,'<i4'))
checks=[]
def ck(id,v): checks.append({'id':id,'passed':bool(v)});assert v,id
ck('Hstrict land exactly current territory land',np.array_equal(arr['land'].astype(bool),land))
ck('Hstrict land topology terminal cell count conserved',arr['acc'][land&(arr['next']<0)].sum()==land.sum())
ck('detached 697 excluded', ((status==6)&land).sum()==697 and not np.any((status==6)&np.isin(owner,np.arange(175,180))))
# Actual detached codes identified by W131 source, all owner ranges >179 pending. No allocate any.
assert np.count_nonzero(np.isin(owner,np.arange(175,180)))==4043
old={r['country_id']:r for r in csv.DictReader(open(R/'w132-country/water-catchment-boundary.csv'))}
demand=list(csv.DictReader(open(R/'w132-country/country-177-water-demand-and-conditions.csv')))
water=json.load(open(P/'source/water-review.json'))
storage=json.load(open(P/'source/storage-review.json'))
assert water['candidate_only'] and water['input']['atlas']==manifest[2]['sha256']
pop=sum(int(x['migration_candidate_total']) for x in demand)
ck('177 populations unchanged', len(demand)==177 and pop==500000000)
top=[]; season=[]; balance=[]; trials=[]
for row in demand:
 cid=row['country_id']
 if cid not in old: continue
 c=int(row['stable_grid_index']); b=old[cid]; w=next(x for x in water['five_regions'] if x['id']==c)
 mask=owner==c; cells=np.flatnonzero(mask)
 ck(cid+' land count',len(cells)==w['land_cells'] and land[cells].all())
 out=arr['out']; nxt=arr['next']; outs=np.unique(out[cells]); sea=outs[(outs>0)&(outs<=N)]; inland=outs[outs>N]
 assoc=land&np.isin(out,outs); edgeorig=np.flatnonzero(land&(nxt>=0))
 inc=((owner[edgeorig]!=c)&(owner[nxt[edgeorig]]==c)).sum()
 exp=((owner[edgeorig]==c)&(owner[nxt[edgeorig]]!=c)).sum()
 oldsea=int(b['old_outlets']);outside=int((owner[sea-1]!=c).sum())
 top.append(dict(country_id=cid,current_code=c,land_cells=len(cells),W108_old_sea_outlets=oldsea,W109_C_all_outlets=w['runoff_origin_and_destination']['outlets'],Hstrict_sea_outlets=len(sea),Hstrict_inland_outlets=len(inland),Hstrict_sea_outlets_outside=outside,Hstrict_associated_catchment_cells=int(assoc.sum()),Hstrict_associated_outside_cells=int((assoc&~mask).sum()),Hstrict_cross_ownership_import_edges=int(inc),Hstrict_cross_ownership_export_edges=int(exp),actual_supply_m3_day='',actual_water_rights=''))
 ck(cid+' runoff accounting',np.allclose(np.array(w['runoff_origin_and_destination']['to_sea_km3'])+np.array(w['runoff_origin_and_destination']['to_inland_km3']),w['seasonal_generation_km3']['runoff'],atol=1e-12))
 ck(cid+' actual not inferred',w['actual_supply_L'] is None and w['transportable_water_L'] is None)
 net=float(row['water_net_required_L_day'])/1000;gross=net/.75
 ck(cid+' W132 loss round',abs(gross*1000-float(row['water_gross_required_L_day_loss25']))<1)
 runoff=np.array(w['seasonal_generation_km3']['runoff'])*1e9
 ck(cid+' km3 to m3',np.allclose(runoff/1e9,w['seasonal_generation_km3']['runoff'],rtol=1e-13))
 for days,label in [(14.,'HYPOTHETICAL_14_WORLD_DAYS'),(91.25,'HYPOTHETICAL_91_25_DAYS')]:
  for s,q in enumerate(runoff):
   season.append(dict(country_id=cid,time_mapping=label,season=s+1,days=days,W109_C_runoff_potential_m3=q,net_demand_m3=net*days,gross_demand_m3=gross*days,minimum_capture_fraction_if_no_storage=gross*days/q,minimum_external_m3_if_all_runoff=max(0,gross*days-q),actual_capacity=''))
  for capture in [0,.1,.5,1.]:
   for drought in [1.,.5]:
    # annual closed budget, unlimited storage no actual site
    supply=sum(runoff)*capture*drought; demand_year=gross*days*4
    balance.append(dict(country_id=cid,time_mapping=label,capture_fraction=capture,drought_fraction=drought,local_captured_m3=supply,gross_demand_m3=demand_year,lower_bound_other_sources_m3=max(0,demand_year-supply),minimum_daily_other_source_m3=max(0,demand_year-supply)/(days*4),annual_local_excess_m3=max(0,supply-demand_year),actual_capacity=''))
 # synthetic independent pipelines. gross input at treatment side, storage is gross upstream.
 for share in [.25,.5,.75]:
  for capacity_days in [0,1,3,7]:
   for mode in ['normal','7d_drought_local_half','3d_external_pipe_outage','3d_pipe_plus_7d_drought']:
    supply_daily=gross; cap=capacity_days*gross; stock=cap; inp=loss=delivery=deficit=spill=0; minstock=stock
    for day in range(14):
     domestic=gross*share; external=gross*(1-share)
     if 'drought' in mode and 0<=day<7:domestic*=.5
     if 'pipe' in mode and 0<=day<3:external=0
     incoming=domestic+external; avail=stock+incoming
     draw=min(gross,avail); remain=avail-draw; overflow=max(0,remain-cap); stock=remain-overflow
     inp+=incoming;delivery+=.75*draw;loss+=.25*draw;deficit+=net-.75*draw;spill+=overflow;minstock=min(minstock,stock)
    residual=cap+inp-delivery-loss-spill-stock
    ck(f'{cid} {share} {capacity_days} {mode} mass',abs(residual)<1e-5)
    trials.append(dict(country_id=cid,local_share=share,storage_initial_days=capacity_days,condition=mode,total_net_demand_m3=net*14,failed_net_m3=deficit,initial_gross_storage_m3=cap,end_gross_storage_m3=stock,minimum_storage_m3=minstock,conditional_source_input_m3=inp,domestic_and_transmission_losses_m3=loss,delivered_m3=delivery,spill_m3=spill,residual_m3=residual,actual_capacity=''))
def write(name,rows):
 with (P/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
write('Hstrict-boundary-comparison.csv',top);write('seasonal-requirement-bounds.csv',season);write('annual-other-source-bounds.csv',balance);write('storage-outage-14d.csv',trials)
(P/'source-manifest.json').write_text(json.dumps({'base':BASE,'git_sources':manifest,'W121_replayed_Hstrict_sha256':expect,'replay_reference':'w121-ecology/routing-replay.log; raw source reconstruct from W121 recovery scripts'},ensure_ascii=False,indent=2)+'\n')
(P/'validation.json').write_text(json.dumps({'scope':'source and conditional balance only, no actual capacity or adoption','checks':checks,'passed':len(checks),'count':len(checks),'actual_supply':None,'actual_water_rights':None,'actual_population':None,'W109_storage_scope':storage['status'],'world_population_candidate':pop,'new_owned_cells':4043,'detached_cells_excluded':697},ensure_ascii=False,indent=2)+'\n')
print('PASS',len(checks))
for r in top: print(r)
