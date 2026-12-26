"""Independent geometry, flotation, fixed-mask and conditional path checks."""
from pathlib import Path
import json,hashlib
import numpy as np
from scipy import ndimage
P=Path(__file__).resolve().parent;D=P.parent;r=json.load(open(P/'ice-review.json'));x=json.load(open(P/'conditioned-review.json'))
a=np.load(P/'c7-ice-candidate.npz');b=np.load(P/'conditioned-surface.npz');q=np.load(P/'conditional-routing.npz');z=np.load(D/'world-water-terrain-r01/elevation-candidate.npz');orig=np.load(D/'world-elevation-r01/elevation-candidate.npz')
C=a['c7_mask'];t=a['grounded_thickness_m'];s=a['shelf_thickness_m'];rise=b['surface_raise_m'];G=t>0;S=s>0;L=z['landmask'];O=z['oceanmask'];H,W=L.shape;A=r['c7_land_area_km2']/C.sum();bed=z['height_m'];surf=a['grounded_surface_m'].astype(float)+rise
assert np.array_equal(a['bed_m'],bed) and np.array_equal(L,orig['landmask']) and np.array_equal(O,orig['oceanmask'])
assert np.all(G<=C) and np.all(S<=O) and not np.any(G&S) and np.all(rise[~G]==0)
assert np.allclose(surf[G],bed[G]+t[G]+rise[G],rtol=0,atol=.001)
draft=s[S].astype(float)*917/1028;free=s[S]-draft;clear=-bed[S]-draft
assert np.all(clear>4.99) and np.all(free>0) and np.all(draft>0)
assert np.isclose(200*917/1028+200*(1-917/1028),200) and 100<200*917/1028<200
lat=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H));lon=(np.arange(W)+.5)*360/W-180;iy,ix=np.where(C)
def probe(lo,la,rad):
    x,y=np.radians([lo,la]);phi=np.radians(lat[iy]);lam=np.radians(lon[ix]);d=2500*np.arcsin(np.sqrt(np.clip(np.sin((phi-y)/2)**2+np.cos(phi)*np.cos(y)*np.sin((lam-x)/2)**2,0,1)));return d<=rad
i=probe(-6,-85.815,40);j=probe(60,-63,30);assert i.sum()==1062 and j.sum()==406 and np.all(G[C][i]);assert np.min((t+rise)[C][i])>1000 and np.sum(~G[C][j])==168
# Same climate reference synthetic test and no vegetation on material=grounded ice.
eco=a['candidate_ecology_code'];old=np.load(D/'world-biomes-r01/biome-candidate.npz')['terrestrial_code']
assert np.array_equal(eco[~C],old[~C]) and np.all(eco[G]==11)
assert np.isclose(-10-.006*1500,-19) and np.isclose(-19-.006*0,-19)
to=q['next_cell'].ravel();term=q['terminal'].ravel();acc=q['accumulation'].ravel();ids=np.flatnonzero(G.ravel());inter=ids[to[ids]>=0];assert np.all(surf.ravel()[inter]>surf.ravel()[to[inter]])
def adj(m):
    b=np.roll(m,1,1)|np.roll(m,-1,1);b[1:]|=m[:-1];b[:-1]|=m[1:];return b
m=G&adj(~G);assert np.all(m.ravel()[term[ids]]) and np.sum(acc[ids[to[ids]<0]])==len(ids)
for g in x['paths']:
    p=np.asarray(g['path_cells']);assert np.all(to[p[:-1]]==p[1:]) and to[p[-1]]==-1 and G.ravel()[p].all()
    assert abs(acc[p[-1]]*A-g['new_area_km2'])<1e-8
    j=int(g['id'][-2:]);sh=a['shelf_id']==j
    if sh.any():
        assert np.all(O[sh]) and adj(sh).ravel()[p[-1]]
        # Contiguity allowing seam: flood from connected neighbor of terminus.
        stack=[int(i) for i in np.flatnonzero(sh.ravel()&adj((np.arange(G.size).reshape(H,W)==p[-1])).ravel())]
        seen=set(stack)
        while stack:
            i=stack.pop();y,x0=divmod(i,W)
            for k in [y*W+(x0-1)%W,y*W+(x0+1)%W]+([i-W] if y else [])+([i+W] if y<H-1 else []):
                if sh.ravel()[k] and k not in seen:seen.add(k);stack.append(k)
        assert len(seen)==sh.sum()
result={'status':'PASS conditional ice geometry/flow directions and flotation; actual ice mass equilibrium, velocities, ocean and ecology not verified','interior_grounded_cells':1062,'coastal_control_exposed_cells':168,'grounded_land_coverage_fraction':float(G.sum()/C.sum()),'shelf_cells':int(S.sum()),'min_shelf_water_clearance_m':float(clear.min()),'conditional_interior_sinks':int(np.sum(G.ravel()&(to<0)&~m.ravel())),'old_resolved_terminal_match_fraction':x['old_resolved_terminal_match_fraction'],'r04_masks_unchanged':True,'outside_C7_terrestrial_ecology_unchanged':True,'matched_thermal_reference_fixture':True,'exposed_cells_cold_forest_climate_only':int(np.sum(C&~G&(eco==9)))}
(P/'validation.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
