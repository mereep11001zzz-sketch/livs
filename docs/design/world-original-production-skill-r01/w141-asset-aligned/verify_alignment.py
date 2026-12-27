from pathlib import Path
import sys,json,hashlib
import numpy as np
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'w141-asset'))
import r1,verify
G=json.loads((P/'contract.json').read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check(path):
 data=verify.verify(path,P/'FX01/source-truth.json');j,bins=r1.load(path)
 rows={}
 for branch in 'AB':
  n=next(x for x in j['nodes'] if x['extras']['assetId']=='FX01-'+branch+'-leaf')
  # Independently decode actual POSITION and convert glTF local Y-up to native Z-up.
  xyz=[]
  for pr in j['meshes'][n['mesh']]['primitives']:
   xyz.extend(r1.read_accessor(j,bins,pr['attributes']['POSITION']))
  native=np.asarray(xyz)@r1.C[:3,:3]
  bounds=np.array([native.min(axis=0),native.max(axis=0)])
  e=float(np.max(abs(bounds-np.array(G['leaf_bounds_native_m']))));assert e<=G['bound_tolerance_m']
  a=data['records']['FX01-'+branch+'-hinge']['position'];b=data['records']['FX01-'+branch+'-latch']['position'];offset=np.array(b)-a
  assert np.max(abs(offset-G['world_latch_offset_'+branch+'_gltf_m']))<=G['offset_tolerance_m']
  root=data['records']['FX01-'+branch]['position'];assert np.max(abs(np.array(root)-G['root_'+branch+'_gltf_m']))<=G['offset_tolerance_m']
  rows[branch]={'native_local_bounds_m':bounds.tolist(),'max_bound_error_m':e,'gltf_world_hinge_to_latch_m':offset.tolist(),'gltf_root_m':root}
 return {'asset_sha256':sha(path),'asset_file':path.name,'mesh_triangles':data['triangles'],'rows':rows,'nodes':data['records'],'r2_max_errors':data['max_errors']}
out={'status':'PASS_STATIC_ALIGNMENT_ONLY','scope':G['scope'],'contract_sha256':sha(P/'contract.json'),'original_r2_verifier_sha256':sha(P.parent/'w141-asset/verify.py'),'source_truth_sha256':sha(P/'FX01/source-truth.json'),'assets':[check(P/'FX01/asset.glb'),check(P/'FX01/asset.gltf')]}
(P/'alignment-result.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
