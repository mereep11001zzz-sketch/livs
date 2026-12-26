#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,numpy as np
P=Path(__file__).resolve().parent;D=P.parent
d=np.load(P/'resources-candidate.npz');s=np.load(D/'world-soil-r01/soil-candidate.npz');z=np.load(D/'world-water-terrain-r01/elevation-candidate.npz');ice=np.load(D/'world-c7-ice-r01/c7-ice-candidate.npz')
r=json.load(open(P/'resource-review.json'));L=d['landmask'];C=ice['c7_mask'];a=4*np.pi*1250**2/L.size
hsh=lambda v:hashlib.sha256(v.tobytes()).hexdigest()
for k,v in dict(land=L,ocean=d['oceanmask'],height=z['height_m'],soil_capacity=s['capacity_mm'],vegetation=s['vegetation_potential'],water_overlay=s['water_overlay']).items():
    assert hsh(v)==r['source_hashes'][k]
assert np.array_equal(L,z['landmask']) and np.array_equal(d['oceanmask'],z['oceanmask']) and np.array_equal(d['water_overlay'],s['water_overlay'])
elig=d['terrain_eligible']>0;F=d['rainfed']>0;W=d['water_limited']>0;I=d['irrigation_context']>0
assert not np.any(F&W) and not np.any(I&~W)
assert not np.any((d['forest_potential']>0)&C) and not np.any(d['settlement_drivers'][C])
assert not np.any((d['drainage_near']>0)&C)
assert not np.any(elig&(ice['grounded_thickness_m']>0))
for k,v in r['candidate_area_km2'].items():
    assert not np.any((d[k]>0)&~elig)
    assert abs(v-np.count_nonzero(d[k])*a)<1e-8
    assert abs(sum(t['candidate_area_km2'][k] for t in r['regions'])-v)<1e-8
ids=set()
for t in r['representative_sites']:
    j=t['cell_id'];assert j not in ids;ids.add(j)
    assert elig.ravel()[j] and not t['water_source_verified']
    bit={'F':1,'P':2,'R':8}[t['id'].split('-')[-1]]
    assert d['settlement_drivers'].ravel()[j]&bit
    assert not d['seasonal_water_risk'].ravel()[j]
    assert t['prospect_bits']==d['prospect_bits'].ravel()[j]
assert len(ids)==19
assert all(x[1]==x[2]==0 for x in r['lake_seasonality'][1]['all_runs_spill'])
assert all(c['max_mismatch']<1e-8 for v in r['water_fixtures'] for c in v['cases'])
assert all(c['transfer_km3']==0 for c in r['water_fixtures'][0]['cases'])
assert sum(c['transfer_km3']>0 for c in r['water_fixtures'][1]['cases'])==1
result={'land_cells':int(L.sum()),'source_layers_preserved':True,'resource_area_totals_verified':True,'water_limited_separate':True,'polar_bed_route_and_forest_not_assumed':True,'site_examples_verified':len(ids),'lake_route_fixtures':12,'forest_and_grazing_overlap_km2':float(np.count_nonzero((d['forest_potential']>0)&(d['grazing_potential']>0))*a),'no_ore_or_supply_certified':True,'figure_sha256':hsh(np.frombuffer((P/'LIVS-WORLD-RESOURCES-01.png').read_bytes(),np.uint8))}
(P/'validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False))
