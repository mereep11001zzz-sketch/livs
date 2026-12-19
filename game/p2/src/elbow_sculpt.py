"""Add the two measured arm poses to a fresh copy of a P2.22 master."""
import sys,csv
from pathlib import Path
import bpy,numpy as np
from mathutils.kdtree import KDTree
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'thorax'))
from layers import parts

stage,raw,out=map(Path,sys.argv[-3:])
assert not out.exists() and out.name==Path(bpy.data.filepath).name
with (raw/'landmarks.csv').open() as f:rows=list(csv.DictReader(f))
for tag in 'MF':
 ob=bpy.data.objects['Skin'+tag]
 v=ob.data.vertices
 neutral=np.array([p.co[:] for p in v])
 rest=neutral[:,[0,2,1]]*[1,1,-1]
 meta,layers=parts(stage/(tag+'.bin'))
 source=layers[0][0]*.001
 mesh=np.fromfile(raw/(tag+'0-0.raw'),'<f').reshape(-1,len(source),3).astype(float)
 steps=[int(x['step']) for x in rows if x['model']==tag and x['profile']==x['lod']=='0']
 assert len(mesh)==len(steps)
 # Copy only the displacement, including the shoulder deformation. Keep
 # the dedicated shorter right limb and all unrelated edits unchanged.
 kd=KDTree(len(source))
 for j,p in enumerate(source):kd.insert(p,j)
 kd.balance()
 mapping=np.asarray([kd.find(p)[1] for p in rest])
 if out.stem=='Adults':mapping=np.arange(len(rest))
 active=(rest[:,0]>.0)&(np.linalg.norm(source[mapping]-rest,axis=1)<.003)
 for key,step in [('SculptReach',25),('SculptCarry',74)]:
  assert key not in ob.data.shape_keys.key_blocks
  delta=(mesh[steps.index(step)]-mesh[0])[mapping]
  delta[~active]=0
  coords=((neutral+delta[:,[0,2,1]]*[1,-1,1])).astype('f').ravel()
  k=ob.shape_key_add(name=key,from_mix=False)
  k.value=0.
  k.data.foreach_set('co',coords)
  ref=ob.data.attributes.new(key+'Reference','FLOAT_VECTOR','POINT')
  ref.data.foreach_set('vector',coords)
  print(ob.name,key,len(v),np.linalg.norm(delta,axis=1).max())
 ob['ElbowEdit']='Solo SculptReach or SculptCarry. Edit within 125 mm of the left elbow. Return both sliders to zero.'
bpy.ops.wm.save_as_mainfile(filepath=str(out.resolve()),compress=True)
