"""Read an unchanged .blend in Blender and compare first hits near every branch."""
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
import hashlib,csv,json,sys
import numpy as np


def sha(f):
    with f.open('rb') as s:
        return hashlib.file_digest(s,'sha256').hexdigest()


def digest(v):
    return hashlib.sha256(np.ascontiguousarray(v)).hexdigest()


root=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(root))
from read_rows import CAMERA,BODIES,TOPOLOGY
camera,dense,edges,out=map(Path,sys.argv[sys.argv.index('--')+1:])
src=Path(bpy.data.filepath)
fingerprint=sha(src)
scene=bpy.context.scene
rev=scene['version'][-2:]
if sha(camera)!=CAMERA or rev not in BODIES or scene['person']!='F01':raise ValueError('Study or camera')
cam=json.loads(camera.read_text())['art_head']
scene.frame_set(1)
dep=bpy.context.evaluated_depsgraph_get()
body=scene.objects['Body']
me=body.evaluated_get(dep).data
p=np.empty((len(me.vertices),3),np.float32)
me.vertices.foreach_get('co',p.ravel())
t=np.empty(len(me.loops),np.int32)
me.loops.foreach_get('vertex_index',t)
if digest(p)!=BODIES[rev] or digest(t)!=TOPOLOGY:raise ValueError('Different source')
tree=BVHTree.FromObject(body,dep)
u,w,n=map(Vector,cam['uvw'])
eye=(Vector(cam['center_mm'])+n*cam['d_mm'])*.001
r=np.load(dense,allow_pickle=False)
a,y=r['R'],r['V']
Y,F=r['Y'],r['F']
if str(r['version'])!=rev:raise ValueError('Wrong revision')
unique=set()
for row in csv.DictReader(edges.open()):
    j=int(np.argmin(abs(y-float(row['V']))))
    pos=float(row['U'])-174.5
    for value in [-1.,-.4,-.1,.1,.4,1.]:
        unique.add((j,int(np.argmin(abs(a-(pos+value))))))
events=[]
for j,k in sorted(unique):
    aim=((u*a[k]-w*(y[j]-161.))*(cam['width_mm']/400.)-n*cam['d_mm']).normalized()
    loc,_,index,_=tree.ray_cast(eye,aim,2.5)
    ref=Y[j,k,0]
    if loc is None and np.isnan(ref):continue
    if loc is None or not np.isfinite(ref):raise ValueError('Hit/miss discrepancy')
    err=abs(loc.y*1000.-float(ref))
    events.append([float(y[j]),float(a[k])+174.5,loc.y*1000.,float(ref),err,int(index),int(F[j,k,0])])
diff=[q for q in events if q[5]!=q[6]]
largest=max(events,key=lambda q:q[4])
res=dict(revision=rev,source_sha256=fingerprint,camera_sha256=CAMERA,body_sha256=digest(p),
    first_hit_samples=len(events),max_error_mm=largest[4],face_id_difference_count=len(diff),
    max_row_fields=['V','U','Y_Blender','Y_analytic','abs_error','id_Blender','id_analytic'],
    max_row=largest,face_id_differences=diff)
if sha(src)!=fingerprint:raise ValueError('Source changed')
with out.open('x') as f:f.write(json.dumps(res,indent=2)+'\n')
print('Blender first hit',rev,len(events),largest[4],len(diff))
