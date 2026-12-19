"""1 mm change in a temporary copy of the M carry example only."""
import bpy,numpy as np,sys
from pathlib import Path
out=Path(sys.argv[-1]).resolve()
assert out.name=='Adults.blend' and not out.exists()
skin=bpy.data.objects['SkinM']
elbow=bpy.data.objects['Drive.M'].data.bones['ForeL'].head_local
verts=np.asarray([p.co[:] for p in skin.data.vertices])
assert np.linalg.norm(verts[4280]-np.array(elbow))<.090
field=skin.data.shape_keys.key_blocks['SculptCarry']
r=np.linalg.norm(verts-verts[4280],axis=1)
changed=np.flatnonzero(r<.036)
for j in changed:field.data[j].co.x+=.001*(1.-r[j]/.036)**2
print("M example changed",len(changed),4280,round(float(field.data[4280].co.x-skin.data.attributes['SculptCarryReference'].data[4280].vector.x)*1000,5))
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
