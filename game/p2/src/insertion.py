"""Reroute the last two rings of left brachialis on the P2.53d adult masters."""
import bpy,json,sys
from pathlib import Path
from mathutils import Vector
# Local bind coordinates, game frame, millimetres. The final ring is aimed
# just outside the anterior-medial side of the proximal ulna shaft.
TARGET={
 'M':[(-6.,-4.,0.),(7.560,-8.815,-11.232)],
 'F':[(0.,-8.,-4.),(5.817,-6.588,-6.707)]}
def move(sex):
    rig=bpy.data.objects['Drive.'+sex]
    obj=bpy.data.objects['Muscle'+sex]
    assert 'distal_fit' not in obj
    path=next(p for p in json.loads(rig['arm_paths'])['Muscle'] if p[0:2]==['Brachialis','L'])
    start,end=path[-2:]
    assert end-start==240
    for ring,(x,y,z) in enumerate(TARGET[sex],13):
        shift=Vector((x,-z,y))*.001
        for j in range(start+ring*16,start+(ring+1)*16):
            old=obj.data.vertices[j].co.copy()
            for block in obj.data.shape_keys.key_blocks:
                block.data[j].co+=shift
            obj.data.vertices[j].co=old+shift
    obj['distal_fit']='P2.53h'
    obj.data.update()
    # Moving the collar affects the kernel normalization at the distal edge.
    import contraction
    import numpy as np
    for layer in ('Skin','Support'):
        o=bpy.data.objects[layer+sex]
        base=contraction.points(o.data.vertices)
        owners=np.array([sum(g.weight for g in v.groups if o.vertex_groups[g.group].name=='ArmL') for v in o.data.vertices])
        field=contraction.transfer(sex,layer,base,owners)
        o.data.shape_keys.key_blocks[contraction.KEY].data.foreach_set('co',((base+field)*.001).astype('f').ravel())
if __name__=='__main__':
    dest=Path(sys.argv[-1]).resolve()
    assert not dest.exists() and dest.stem=='Adults'
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    for s in 'MF':move(s)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
