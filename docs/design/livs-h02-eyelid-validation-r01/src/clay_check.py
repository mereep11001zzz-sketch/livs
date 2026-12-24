"""Historic, pre-correction clay only. Re-open the originals, do not rebuild them with later controls."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from recheck import motion_fingerprint
from examine import extract,digest
from edit import token
from audit import ROOT,SUBJECTS,writecsv
import bpy,numpy as np

def read(out):
    rows=[]
    for p in SUBJECTS:
        fn=ROOT/'stages/primary'/(p+'-base.blend')
        bpy.ops.wm.open_mainfile(filepath=str(fn.resolve()),load_ui=False,use_scripts=False)
        sc=bpy.context.scene
        bpy.context.view_layer.update()
        count,curves,faces=motion_fingerprint(sc)
        meshes=[o for o in sc.objects if o.type=='MESH']
        assert not bpy.data.libraries and not any(t.use_module for t in bpy.data.texts)
        assert meshes and all(np.isfinite(extract(ob)).all() for ob in meshes)
        parts={ob.name:(np.array(ob.matrix_world).tolist(),digest(extract(ob))) for ob in meshes}
        rows.append(dict(source=fn.name,mesh_objects=len(meshes),total_points=sum(len(m.data.vertices) for m in meshes),
                         topology=faces,coordinates=token(parts),fcurves=count,animation=curves))
        print('CLAY',fn.name,len(meshes),rows[-1]['total_points'],flush=True)
    writecsv(out,rows)
    if 'record' not in sys.argv:
        assert out.read_bytes()==(ROOT/'data/clay.csv').read_bytes()

if __name__=='__main__':
    read(Path(sys.argv[sys.argv.index('--')+1]))
