import numpy as np,json,pathlib,hashlib,sys
s,t,o=map(pathlib.Path,sys.argv[1:4]); H,W=1500,3000
sha=lambda a:hashlib.sha256(a.tobytes()).hexdigest()
fh=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
e=np.load(s/'elevation-candidate.npz');c=e['height_m'].copy();old=e['landmask'].copy()
i=np.load(s/'island-patch.npz');y,Y,x,X=i['crop'];c[y:Y,x:X]=i['height_m'];old[y:Y,x:X]=i['landmask']
z=np.load(s/'combined-land-topology.npz');land=z['landmask'];ocean=z['largest_ocean_4near']
p=np.load(s/'terrain-C-patch.npz');c[p['rows'],p['cols']]=p['height_m']
def patched(v,p):
 z=np.load(p);idx=z['cell_id'];assert len(idx)==len(np.unique(idx));a=v.copy();a.ravel()[idx]=z['height_m'];return a
l=patched(c,s/'L-from-C-height-patch.npz');d=patched(l,t/'D-from-L-height-patch.npz');d2=patched(c,t/'D-from-C-height-patch.npz')
r=json.load(open(t/'terrain-review.json'));z=d!=l; checks={'C_hash':sha(c)==r['native_height_hashes']['C'],'L_hash':sha(l)==r['native_height_hashes']['L'],'D_hash':sha(d)==r['native_height_hashes']['D'],'patch_dual_identical':np.array_equal(d,d2),'positive_land':(d[land]>0).all(),'unchanged_original_land':np.array_equal(l[old],d[old]),'unchanged_non_land':np.array_equal(l[~land],d[~land]),'only_new_land':(land&~old)[z].all(),'same_mask':sha(land)==r['land_mask_sha256'],'same_ocean':sha(ocean)==r['ocean_mask_sha256'],'atlas_hash':fh(s/'territorial-allocation-W108.npz')==r['atlas_sha256'],'changed_count':int(z.sum())==r['new_relief_cells']}
hubs=json.load(open('/tmp/livs-w111-terrain-work/hubs.json'));ids=[h['cell_id'] for h in hubs];checks['397_hubs_positions_and_heights']=len(ids)==397 and np.array_equal(l.ravel()[ids],d.ravel()[ids])
for name,reg in r['transects'].items():
 vals=[v for v in reg['samples'] if v['medium']=='land']; checks[name+'_exact_sample_replay']=all(l.ravel()[v['native_cell_id']]==v['L_height_m'] and d.ravel()[v['native_cell_id']]==v['D_height_m'] for v in vals)
checks={k:bool(v) for k,v in checks.items()}; assert all(checks.values()), checks
json.dump({'checks':checks,'count':len(checks),'all_pass':True,'D_height_sha256':sha(d),'changed_native':int(z.sum())},open(o/'independent-terrain-qa.json','w'),indent=2)
print(checks)
