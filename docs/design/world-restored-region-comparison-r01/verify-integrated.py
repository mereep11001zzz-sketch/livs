import sys,json,pathlib,numpy as np
root,source,tsource=map(pathlib.Path,sys.argv[1:]);checks={}
def check(k,test):
 checks[k]=bool(test);assert test,k
geo=json.load(open(root/'region-geometry.json'));ledger=json.load(open(root/'ledger/region-ledger.json'));cases=json.load(open(root/'ledger/country-count-scenarios.json'))
a=np.load(source/'territorial-allocation-candidate.npz')
check('five_pending_exact',sum(x['cells'] for x in geo.values())==4043)
check('regions_match',all(geo[r['reference']]['cells']==r['land_cells'] and geo[r['reference']]['temporary_grid_code']==r['W106_numeric_pending_code'] for r in ledger))
check('all_32_cases',len(cases)==32 and len({x['case_id'] for x in cases})==32)
check('old_population_totals_all',all((x['world_population'],x['world_urban'],x['world_rural'],x['preserved_existing_hubs'],x['pending_detached_cells'])==(500000000,350000000,150000000,397,697) for x in cases))
check('all_32_unadopted',all(not x['adopted'] and not x['territory_state_changed'] for x in cases))
check('none_live_assigned',all(r['live_population'] is None and r['natural_25pct_input'] is None and r['actual_region_assignment'] is None for r in ledger))
w=np.load(tsource/'elevation-candidate.npz');old=w['landmask'].copy();z=w['height_m'].copy();q=np.load(tsource/'island-patch.npz');r0,r1,c0,c1=q['crop'];old[r0:r1,c0:c1]=q['landmask'];z[r0:r1,c0:c1]=q['height_m']
t=np.load(source/'combined-land-topology.npz');land=t['landmask'];ocean=t['largest_ocean_4near'];new=land&~old
h=json.load(open(tsource/'hubs.json'));h=h['hubs'] if isinstance(h,dict) else h;hc=np.array([r['cell_id'] for r in h])
check('new_land_count',new.sum()==31755)
check('old_land_preserved',old.sum()==1632786 and (old&~land).sum()==0)
check('hubs_397',len(hc)==397 and np.unique(hc).size==397 and old.ravel()[hc].all())
for v in 'ABC':
 p=np.load(root/f'terrain/terrain-{v}-patch.npz');y,x=p['rows'],p['cols'];out=z.copy();out[y,x]=p['height_m']
 check(v+'_unique_patch_cells',len(np.unique(y.astype('i8')*3000+x))==len(y))
 check(v+'_unchanged_old_land',np.array_equal(out[old],z[old]))
 check(v+'_all_new_land_positive',(out[new]>0).all())
 check(v+'_all_ocean_negative',(out[ocean]<0).all())
 check(v+'_all_hub_heights_unchanged',np.array_equal(z.ravel()[hc],out.ravel()[hc]))
 check(v+'_exact_masks',np.array_equal(p['new_land'],land[y,x]) and np.array_equal(p['new_ocean'],ocean[y,x]))
 check(v+'_two_unresolved_inland',all(out.ravel()[i]==-32768 for i in [1327825,1914778]))
r=json.load(open(root/'transport/routes.json'))
check('old_graph',r['old_356_before']==[356] and r['old_356_after']==[354,1,1])
check('isolates',sorted(sum(r['old_356_isolated'],[]))==['N02-U05','P063-U01'])
check('three_route_hubs',{x['hub_id'] for x in r['candidate_routes']}=={'N02-U05','P063-U01','P124-W105-C01'})
for u in r['candidate_routes']:
 for v in u['land_candidates'].values():
  if v:check('land_medium_'+u['hub_id']+'_'+str(v['target'])+'_'+str(v['distance_km']),land.ravel()[v['cells']].all())
 for k in ['source_land','sea','target_land']:
  v=u['sea_feeder'][k];check('feeder_'+u['hub_id']+'_'+k,(ocean if k=='sea' else land).ravel()[v['cells']].all())
json.dump({'count':len(checks),'all_pass':all(checks.values()),'checks':checks},open(root/'integration-validation.json','w'),indent=2)
print(len(checks),'checks pass')
