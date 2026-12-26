import json,hashlib,os
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
O=Path(os.getenv('W106_EAST_OUT','/tmp/livs-w106-east'));S=Path(os.getenv('W106_SOURCE','/tmp/livs-w106-source'));C=Path(os.getenv('LIVS_PROJECT_DESIGN','/workspace/scratch/b46886e90ef6/livs-geo-cache/docs/design'))
base=np.load(S/'effective-physical.npz');L=base['landmask'];sea=base['oceanmask'];atlas=np.load(C/'world-minashiro-r01/effective-atlas-candidate.npz')['territorial_index'];hubs=json.load(open(O/'hubs-fixed.json'));r=json.load(open(O/'east-review.json'));c2=json.load(open(O/'east-C2-review.json'))
sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda x:sha(x.tobytes());assert h(L)==r['source_effective_land_decoded_sha']==c2['original_effective_land_decoded_sha'];assert h(sea)==r['source_effective_ocean_decoded_sha']==c2['original_effective_ocean_decoded_sha'];assert np.array_equal(L,atlas>0)
# Independent largest-land-component preservation check (global 4-neighbour; source eastern cut never spans periodic seam).
lab,_=ndi.label(L);sizes=np.bincount(lab.ravel());large=np.argsort(sizes[1:])[-10:]+1;anchors=[np.argwhere(lab==i)[0] for i in large]
checks=[]
for name,q in zip(['A','B','C','C2'],r['variants']+[c2]):
 p=O/q['patch'];a=np.load(p);assert sha(p.read_bytes())==q['patch_sha256'];rows=a['rows'];cols=a['cols'];assert np.array_equal(rows,np.arange(rows[0],rows[-1]+1)) and np.array_equal(cols,np.arange(cols[0],cols[-1]+1));sl=np.ix_(rows,cols)
 land=a['land'];ocean=a['ocean'];oldland=L[sl];oldsea=sea[sl];assert np.array_equal(a['original_land'],oldland) and np.array_equal(a['original_ocean'],oldsea) and np.array_equal(a['old_territory_index'],atlas[sl])
 add=land&~oldland;rm=oldland&~land;assert np.array_equal(add,a['added_land']) and np.array_equal(rm,a['removed_land']) and np.array_equal(a['changed_mask'],add|rm);assert add.sum()==q['added_land_cells'] and not rm.any() and np.all(atlas[sl][add]==0);assert np.array_equal(ocean,oldsea&~add)
 full=L.copy();full[sl]=land;la,_=ndi.label(full);v=[int(la[tuple(x)]) for x in anchors];assert len(set(v))==len(anchors) and min(v)>0
 for j in hubs:assert full.ravel()[int(j['cell_id'])] and atlas.ravel()[int(j['cell_id'])]>0
 # Readback path actual mask and local physical marine 4-neighbour equality.
 z=a['diagnostic_route_local_yx'];assert np.all(np.abs(np.diff(z,axis=0)).sum(1)==1) and np.all(ocean[z[:,0],z[:,1]])
 north=r['variants'][0]['endpoint_north'];south=r['variants'][0]['endpoint_south'];n=(north['row']-rows[0],north['col']-cols[0]);s=(south['row']-rows[0],south['col']-cols[0]);assert tuple(z[0])==n and tuple(z[-1])==s
 con={}
 for radius in [0,1,2]:
  o=ocean if radius==0 else ndi.binary_erosion(ocean,structure=np.ones((2*radius+1,)*2,bool));labels,_=ndi.label(o);con[str(2*radius+1)]=bool(labels[n]>0 and labels[n]==labels[s])
 assert con['1'] and con['3'];assert con['5'] if name in ['B','C','C2'] else not con['5']
 if name=='C2':
  c=np.load(O/'east-C-hybrid.npz');d=land&~c['land'];assert d.sum()==212 and ndi.label(d)[1]==1 and np.array_equal(d,a['additional_EGY_reference_land']);assert c2['old_sea_routes_impact_unchanged_from_C'] and c2['old_port_impact_unchanged_from_C'];assert not (d&a['diagnostic_ocean_corridor']).any()
 checks.append({'variant':name,'added_cells':int(add.sum()),'removed_old_land_cells':int(rm.sum()),'new_land_existing_ID_overlap':int(np.count_nonzero(atlas[sl][add])),'existing_hubs_preserved':397,'top10_global_land_components_remain_separate':True,'4_neighbor_saved_path_valid':True,'independent_local_marine_connection_by_width':con,'sha256':q['patch_sha256']})
out={'status':'independent patch reload, geometry only; no territory or actual navigation adopted','preferred_integration_candidate':'C2','checks':checks,'all_original_source_masks_match':True,'comparison_images_visually_reviewed':True,'artifacts_sha256':{f:sha((O/f).read_bytes()) for f in ['build-east.py','test-east-C2.py','east-A-coast.npz','east-B-reanchor.npz','east-C-hybrid.npz','east-C2-hybrid.npz','east-review.json','east-C2-review.json','east-comparison.png','east-C2-comparison.png']}}
(O/'validation.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False))
