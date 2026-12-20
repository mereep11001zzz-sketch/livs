"""Write and reopen a small, editable Blender object library. No runtime data."""
import bpy,hashlib,json,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from thigh import points,tris

def state(o):
 d=hashlib.sha256()
 for k in o.data.shape_keys.key_blocks:
  d.update(k.name.encode())
  d.update(points(o,k.name).astype('<f4').tobytes())
 d.update(tris(o).astype('<i4').tobytes())
 d.update(o['axial'].encode())
 for v in o.data.vertices:
  for g in v.groups:
   d.update(o.vertex_groups[g.group].name.encode())
   d.update(np.float32(g.weight).tobytes())
 return d.hexdigest()
out=Path(sys.argv[-1]).resolve()
assert not out.exists() and out.name=='Axial.blend'
refs={}
scene=bpy.data.scenes.new('LIVS axial comparison')
scene.unit_settings.system='METRIC'
for s in 'MF':
 src=bpy.data.objects['Structure'+s]
 refs[s]=state(src)
 obj=src.copy()
 obj.parent=None
 obj.modifiers.clear()
 obj.animation_data_clear()
 obj.name='Axial.'+s
 obj.location.x=-.52 if s=='M' else .52
 scene.collection.objects.link(obj)
import tempfile
with tempfile.TemporaryDirectory() as folder:
 tmp=str(Path(folder)/'isolated.blend')
 bpy.data.libraries.write(tmp,{scene},fake_user=True,compress=True)
 bpy.ops.wm.open_mainfile(filepath=tmp)
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(out))
assert len(bpy.data.objects)==2 and len(bpy.context.scene.objects)==2
for s in 'MF':
 obj=bpy.data.objects['Axial.'+s]
 assert state(obj)==refs[s]
 print('MATCH',s,len(obj.data.vertices),len(obj.data.shape_keys.key_blocks),len(json.loads(obj['axial'])),refs[s])
