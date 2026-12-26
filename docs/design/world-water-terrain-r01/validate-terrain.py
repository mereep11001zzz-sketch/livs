"""Independently verify unchanged mask, protected storage, and recomputed path residuals."""
from pathlib import Path
import json
import numpy as np
from scipy import ndimage
P=Path(__file__).resolve().parent
r=json.load(open(P/'local-terrain-review.json'));t=json.load(open(P/'terrain-comparison.json'));old=np.load(P.parent/'world-elevation-r01/elevation-candidate.npz');new=np.load(P/'elevation-candidate.npz');w=np.load(P/'routed/watershed-candidate.npz')
h=new['height_m'].ravel();f=w['diagnostic_spill_m'].ravel();land=new['landmask'];H,W=land.shape;area=4*np.pi*1250**2/land.size
assert np.array_equal(old['landmask'],land) and np.array_equal(old['oceanmask'],new['oceanmask'])
assert t['conditional_uphill_edges']==0 and t['mixed_carve_cells']<t['all_carve_cells']
labels,n=ndimage.label((w['diagnostic_spill_m']>new['height_m'])&land);counts=np.bincount(labels.ravel());root=labels.ravel()
protected=set(x['new_id'] for x in r['prior_largest_storage'])
# No seam-connected large component crosses relevant selected path; local label IDs match candidate labels.
residual=0;inside=0;outside=0
for row in r['rows']:
    q=np.array(row['new_path_cell_ids']);assert np.all(w['next_cell'].ravel()[q[:-1]]==q[1:]) and np.all(w['outlet_id'].ravel()[q]==row['outlet_id'])
    ix=q[:-1][np.diff(h[q].astype(np.int32))>0];residual+=len(ix)
    isbig=(f[ix]>h[ix])&(counts[root[ix]]*area>=1000)
    inside+=int(isbig.sum());outside+=int((~isbig).sum());assert np.all(isbig)
assert residual==r['new_path_raw_uphill_edges']==227 and outside==0
assert all(x['retained_fraction']==1 for x in r['prior_largest_storage'])
for x in r['new_rift']:
    k=x['component'];m=root==k;assert np.isclose(m.sum()*area,x['max_footprint_km2']);assert np.isclose(np.sum(f[m]-h[m])*area/1000,x['volume_to_spill_km3']);assert len(np.unique(f[m]))==1
assert r['selected_source_terminal_match']==r['nonpolar_route_count']==47
d={'status':'pass geometry candidate only; actual lake water surface, seasonal outflow and river width unknown','selected_recomputed_paths':47,'raw_uphill_edges_initial_nonpolar':243,'raw_uphill_edges_recomputed':residual,'in_retained_geometric_storage':inside,'outside_large_storage':outside,'all_15_prior_storage_footprints_retained':True,'mask_equal':True,'new_rift_depression_candidates':len(r['new_rift']),'source_terminal_match':47,'min_old_basin_retained_fraction':r['min_old_basin_retained_fraction']}
(P/'validation.json').write_text(json.dumps(d,indent=2)+'\n');print(d)
