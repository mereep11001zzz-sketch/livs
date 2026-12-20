"""BF9. Map the current origins to the actual humerus, without editing it."""
import bpy,json,csv,sys
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from contraction import points,frame
def test(s,w):
    paths=json.loads(bpy.data.objects['Drive.'+s]['arm_paths'])
    bone=bpy.data.objects['Structure'+s]
    b=points(bone.data.vertices)
    bone.data.calc_loop_triangles()
    lo,hi=paths['Structure'][0][3:]
    t=np.array([p.vertices[:] for p in bone.data.loop_triangles])
    t=t[(t.min(1)>=lo)&(t.max(1)<hi)]-lo
    b=b[lo:hi]
    tree=BVHTree.FromPolygons(b.tolist(),t.tolist(),all_triangles=True)
    m=points(bpy.data.objects['Muscle'+s].data.vertices)
    shoulder,axis,u,front,_=frame(s)
    side=np.cross(front,u)
    for name,l,kind,i,j in paths['Muscle']:
        if l!='L' or name not in ['Brachialis','BrachialisDeep']:continue
        for ring in range(4):
            row=m[i+ring*16:i+ring*16+16]
            p=row.mean(0)
            hit,n,k,gap=tree.find_nearest(p)
            hr=np.asarray(hit)-shoulder
            ratio=hr@axis/(axis@axis)
            lateral,anterior=hr@side,hr@front
            w.writerow([s,name,ring,k,*t[k],*[round(float(x),6) for x in [gap,ratio,lateral,anterior]]])
with Path(sys.argv[-1]).open('w',newline='') as fp:
    w=csv.writer(fp)
    w.writerow('rig head ring face v0 v1 v2 gap_mm arm_fraction lateral_mm anterior_mm'.split())
    for s in 'MF':test(s,w)
