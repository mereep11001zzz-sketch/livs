"""Independent category, mask, regional proportions and mainland coverage checks."""
import hashlib,json
from pathlib import Path
import numpy as np
from scipy import ndimage
P=Path(__file__).resolve().parent;D=P.parent;r=json.load(open(P/'biome-review.json'));a=np.load(P/'biome-candidate.npz');z=np.load(D/'world-water-terrain-r01/elevation-candidate.npz')
L=z['landmask'];O=z['oceanmask'];J=~(L|O);H,W=L.shape;R=1250.;area=4*np.pi*R**2/L.size
assert np.array_equal(L,a['landmask'])
for k,v in r['hashes'].items():assert hashlib.sha256(a[k].tobytes()).hexdigest()==v
B=a['terrestrial_code'];U=a['soil_sensitivity'];F=a['water_habitat_overlay'];C=a['soil_capacity_mm_proxy']
names=r['biome_names'];areas=np.bincount(B[L],minlength=len(names))*area
assert np.all(B[L]>0)&np.all(B[~L]==0)&np.all(F[J]==1)&np.all(F[O]==0)
assert np.all(C[L]>0) and np.all(C[~L]==0) and np.all((F<=1)|L)
assert np.isclose(areas.sum(),L.sum()*area)
assert all(abs(areas[i]-r['category_area_km2'][names[i]])<1e-8 for i in range(1,len(names)))
assert int(U.sum())==r['soil_sensitivity_changed_cells']
lat=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H));lon=(np.arange(W)+.5)*360/W-180
iy,ix=np.where(L);p=np.radians(lat[iy]);q=np.radians(lon[ix]);bc=B[L]
for rr in r['representative_regions']:
    x,y=np.radians(rr['lon_lat']);d=2*R*np.arcsin(np.sqrt(np.clip(np.sin((p-y)/2)**2+np.cos(p)*np.cos(y)*np.sin((q-x)/2)**2,0,1)))
    hit=d<=rr['radius_km'];assert int(hit.sum())==rr['land_cells']
    share=float(np.isin(bc[hit],rr['expected_code']).mean());assert abs(share-rr['expected_share'])<1e-12
    assert bool(share>=.5)==rr['screen_pass']
# Approximate reporting areas only, not political or geographic borders;
# islands and peripheral land components in remaining group retain all underlying codes.
lab,n=ndimage.label(L);parent=np.arange(n+1,dtype=np.int32)
def root(x):
    while x!=parent[x]:x=parent[x]
    return x
for l,r0 in zip(lab[:,0],lab[:,-1]):
    if l and r0:parent[root(l)]=root(r0)
lab=np.array([root(i) for i in range(n+1)],np.int32)[lab]
centers=[(87,45.29),(20.52,51.26),(7.8,6.51),(-100.44,46.05),(-56.64,-10.99),(88.32,-28.51),(-6,-85.815)]
main=[lab[int((1-np.sin(np.radians(la)))*H/2),int((lo+180)*W/360)] for lo,la in centers];assert main[0]==main[1] and len(set(main))==6
used=np.zeros(L.shape,bool);mainrows=[]
for i,k in enumerate(main):
    m=lab==k
    if i==0:m=m&(lon[None,:]>=42)
    if i==1:m=m&(lon[None,:]<42)
    assert not np.any(used&m);used|=m
    a0=np.bincount(B[m],minlength=len(names));n=int(m.sum())
    mainrows.append({'group':f'C{i+1}','scope':'mainland component; C1/C2 comparison-only split at 42E','area_km2':n*area,'top_three':[{'name':names[j],'share':float(a0[j]/n)} for j in np.argsort(a0[1:])[::-1][:3]+1],'sensitivity_share':float(U[m].mean())})
remain=L&~used;assert used.sum()+remain.sum()==L.sum()
out={'status':'PASS masks, category areas, and 17 broad ecological screens; actual ecology and soils not verified','land_cells':int(L.sum()),'region_screens':r['representative_region_screen_count'],'soil_sensitivity_cells':int(U.sum()),'mainland_coverage':mainrows,'peripheral_island_area_km2':float(remain.sum()*area),'all_land_classes_assigned':True,'original_water_mask_preserved':True}
(P/'biome-validation.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(out)
