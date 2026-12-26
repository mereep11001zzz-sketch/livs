"""Read-back, same-state coupling and selected regression checks."""
import sys,json,pathlib,hashlib,numpy as np
r,w,cs,ws=map(pathlib.Path,sys.argv[1:5]);h=lambda a:hashlib.sha256(a.tobytes()).hexdigest();fh=lambda p:hashlib.sha256(p.read_bytes()).hexdigest(); checks={}
def ck(k,v):checks[k]=bool(v);assert v,k
t=json.load(open(r/'terrain/terrain-review.json'));q=json.load(open(r/'terrain/routing-review.json'));c=json.load(open(r/'climate/L-review.json'));o=json.load(open(r/'ocean/L-review.json'));z=json.load(open(r/'water/actual-L/water-review.json'));e=json.load(open(r/'ecology/review.json'));s=json.load(open(r/'water/actual-L/storage-review.json'))
C=np.fromfile(pathlib.Path(sys.argv[5]),dtype='<i2');L=np.fromfile(w/'L-z.bin',dtype='<i2');patch=np.load(r/'terrain/L-from-C-height-patch.npz');C[patch['cell_id']]=patch['height_m'];ck('L_height_patch_exact',np.array_equal(C,L));ck('same_exact_L_height',h(L)==t['terrain_sha256']['L']==o['source_height_hash']==c['native_height_sha256']==z['input']['routing_hashes']['z']==e['height_SHA256'])
ck('water_source_is_L',z['input']['routing_prefix']=='L' and not z['conditioned_on_old_climate'])
ck('climate_exact',fh(cs)==c['output_sha256']==z['input']['climate']==e['dynamic']['climate_sha256']==s['source_climate_sha256'])
ck('water_exact',fh(ws)==e['dynamic']['water_sha256']==s['source_water_sha256'])
ck('all_397_hub_cells',t['all_hub_cells_unchanged']==397)
ck('17_sites_5_contrasts',c['new_region_pass']==17 and c['new_contrast_pass']==5)
ck('air_land_conservative',max(c['maximum_atmosphere_residual_mm_cell'],c['maximum_land_residual_mm_cell'])<1e-6)
ck('ocean_conservative',o['max_flux_divergence']<1e-10 and all(o['checks'].values()))
ck('full_land_route_conserved',q['results']['L']['terminal_accumulation_sum']==1664541 and q['results']['L']['invalid_edges']==0)
ck('water_43_checks',z['passed']==43 and all(x['pass'] for x in z['checks']))
ck('ecology_bucket_conservative',e['dynamic']['root_bucket_residual_mm']==0)
ck('new_no_actual_reserves',e['physical_reserves'] is None and e['potable_supply'] is None and e['harvest_yield'] is None)
for name,fields in [('climate/climate-chunk-manifest.json','single'),('water/binary-manifest.json','water')]:
 p=r/name;j=json.load(open(p));j=[j] if fields=='single' else j['records']
 for a in j:
  blocks=[]
  for b in a['parts']:
   data=(p.parent/b.get('name',b.get('path'))).read_bytes();ck(b.get('name',b.get('path'))+'_hash',len(data)==b['bytes'] and hashlib.sha256(data).hexdigest()==b['sha256']);blocks.append(data)
  ck(a.get('name',a.get('filename'))+'_full_hash',hashlib.sha256(b''.join(blocks)).hexdigest()==a['sha256'])
json.dump({'all_pass':True,'count':len(checks),'checks':checks},open(r/'integrated-validation.json','w'),indent=2)
print(len(checks),'pass')
