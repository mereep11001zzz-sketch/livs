"""Offline triangle check of selected Win64 poses using the exact baked data."""
from pathlib import Path
import json,sys,struct,hashlib
from mathutils.bvhtree import BVHTree
from mathutils import Vector, Matrix
import numpy as np
root=Path(__file__).resolve().parents[1]
app=Path(sys.argv[sys.argv.index('--')+1])
manifest=json.loads((root/'dist/LIVS-P2.08-Win64.json').read_bytes())
rows=[json.loads(l) for l in (root/'evidence/full-run.jsonl').read_bytes().splitlines() if b'"event":"frame"' in l]
for s in 'MF':
 file=app/(s+'.bin')
 assert hashlib.sha256(file.read_bytes()).hexdigest()==manifest['baked'][file.name]['sha256']
 f=file.open('rb')
 def read():return f.read(struct.unpack('<I',f.read(4))[0])
 def array(n,t='f'):return np.frombuffer(read(),'<'+t).reshape(-1,n)
 b=json.loads(read())['bones'];joint={n:i for i,(n,p,q) in enumerate(b)}
 for lod in range(2):
  vs=array(3);read();ids=array(4,'i');w=array(4);tri=array(3,'i')
  keys={k:(array(1,'i').ravel(),array(3)) for k in json.loads(read())}
  for r in [rows[i] for i in [8,223,241,717]]:
   bend=r['pose']['67'];raise_arm=r['pose']['82'];turn=r['pose']['84']
   x=vs.copy()
   for k,t in [('Raise',raise_arm),('Squat',bend)]:
    idx,d=keys[k];x[idx]+=d*t
   aff=[]
   for i,(name,parent,q) in enumerate(b):
    d=1 if name.endswith('L') else -1
    part=name[:-1]
    axis='X';angle=0.
    if part in ('Thigh','Shin','Foot'):angle={'Thigh':-.78,'Shin':1.48,'Foot':-.70}[part]*bend
    if name=='Spine':angle=.27*bend
    if part in ('Clavicle','Arm'):angle=(.19 if part=='Clavicle' else .95)*d*raise_arm;axis='Z'
    if part=='Fore':
     axis=(Vector(b[joint['Hand'+name[-1]]][2])-Vector(q)).normalized()
     angle=1.3*turn*d
    A=Matrix.Translation(q)@Matrix.Rotation(angle,4,axis)@Matrix.Translation(-Vector(q))
    if parent:A=aff[joint[parent]]@A
    aff.append(A)
   mat=np.array(aff)
   pose=(mat[ids]*w[:,:,None,None]).sum(1)
   pts=(pose[:,:3,:3]@x[:,:,None])[:,:,0]+pose[:,:3,3]
   # Restrict validation to frames where the recorded figure is full detail.
   m=r['models']['MF'.index(s)]
   for key,attr in [('ArmL','arm'),('ThighL','hip'),('HandL','wrist')]:
    v=aff[joint[key]]@Vector(b[joint[key]][2])
    assert (v+Vector(m['pos'])-Vector(m[attr])).length<.0001
   tree=BVHTree.FromPolygons(pts.tolist(),tri.tolist(),all_triangles=True)
   hits=[(a,c) for a,c in tree.overlap(tree) if a<c and not set(tri[a]).intersection(tri[c])]
   # Screen opposite leg triangles by their neutral half and vertical span.
   thighs=0;zones={}
   for a,c in hits:
    va=vs[tri[a]].mean(0);vc=vs[tri[c]].mean(0)
    if .35<va[1]<.97 and va[0]*vc[0]<0:thighs+=1
    z='lower' if va[1]<.72 else 'head' if va[1]>1.46 else 'arm' if abs(va[0])>.16 else 'trunk'
    zones[z]=zones.get(z,0)+1
   print(s,lod,'pose frame',r['n'],'nonadjacent triangle pairs',len(hits),'opposite leg candidates',thighs,zones)
