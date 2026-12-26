from pathlib import Path
import json,numpy as np,hashlib
D=Path(__file__).resolve().parent
read=lambda n:json.loads((D/n).read_text())
v=read('land-use-review.json')
a=np.load(D.parent/'world-minashiro-r01/effective-atlas-candidate.npz')['territorial_index'];valid=(a>0)&(a<173)
p=np.load(D.parent/'world-population-r01/population-grid.npz')['population'];u=np.load(D.parent/'world-cities-r01/urban-grid.npz')['urban_population']
f=np.load(D.parent/'world-food-r01/food-land-comparison.npz');forest=f['forest_context_survey_only'];eligible=f['eligibility_bits']>0
n=np.load(D.parent/'world-minashiro-r01/nature-patch.npz');y0,y1,x0,x1=n['crop'];local=np.zeros(a.shape,bool);local[y0:y1,x0:x1]=n['forest_potential']&n['island_mask']
x=np.load(D/'land-use-candidate.npz')
keys=['urban_footprint','rural_footprint','nonforest_crop','nonforest_pasture','forest_history_conditional','restoration_candidate','protection_reservation']
total=np.zeros(a.shape,np.uint32)
for k in keys:
 q=x[k];assert q.shape==a.shape and not np.any(q[~valid]);total+=q
assert np.all(total<=1000)
assert not np.any(total[x['minashiro_known_water']])
assert not np.any((x['nonforest_crop']+x['nonforest_pasture']>0)&~eligible)
assert not np.any((x['forest_history_conditional']>0)&~forest)
assert not np.any((x['restoration_candidate']+x['protection_reservation']>0)&~(forest|local))
assert np.sum(p)==500000000 and np.sum(u)==350000000 and np.all(p>=u)
res=np.where(valid,1000-total,0)
area=v['cell_area_km2']
for k in keys:assert abs(float(np.sum(x[k]))*area/1000-v['areas_km2'][k])<1e-5
assert abs(float(np.sum(res))*area/1000-v['areas_km2']['unassigned'])<1e-5
assert np.sum(total)+np.sum(res)==int(valid.sum())*1000
assert len(read('country-land-use-candidates.json'))==172
assert v['actual_landuse_verified']==v['actual_historical_conversions_verified']==0
out={'territory_cells_reconciled':int(valid.sum()),'original_population':int(p.sum()),'original_urban':int(u.sum()),'area_overallocation_cells':int(np.sum(total>1000)),'known_water_overlap':int(np.sum((total>0)&x['minashiro_known_water'])),'nonforest_screen_errors':0,'conditional_forest_screen_errors':0,'conservation_restoration_outside_documented_context':0,'area_fraction_conservation':True,'actual_landcover_verified':False,'actual_law_verified':False,'full_original_nature_grids_missing':True,'grid_sha256':hashlib.sha256((D/'land-use-candidate.npz').read_bytes()).hexdigest()}
(D/'land-use-validation.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(out)
