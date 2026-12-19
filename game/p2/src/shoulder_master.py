"""Bake editable shoulder slide shapes on the adult muscle originals."""
from pathlib import Path
import sys,json,numpy as np,bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from thorax import read,reset,key
src,dest=map(Path,sys.argv[-2:])
assert not dest.exists() and Path(bpy.data.filepath).stem==dest.stem=='Adults'
for tag in 'MF':
 ob=bpy.data.objects['Muscle'+tag]
 paths=json.loads(bpy.data.objects['Drive.'+tag]['arm_paths'])['Muscle']
 first=paths[0][3]
 rest=read(ob.data.vertices)
 # The previous concave terminal cap had almost collinear triangle edges.
 # Preserve the centroid and ordering with a planar elliptic terminal ring.
 for name,side,kind,a,b in paths:
  if name=='Medial':
   q=rest[b-16:b]
   th=np.arange(16)*np.pi/8.
   basis=np.stack([np.ones(16),np.cos(th),np.sin(th)],axis=1)
   q[:]=basis@np.linalg.lstsq(basis,q,rcond=None)[0]
 reset(ob,rest)
 fields=dict(np.load(src/(tag+'.npz')))
 reverse=np.zeros_like(fields['stride'])
 for n,side,kind,a,b in paths:
  other=next(p for p in paths if p[0]==n and p[1]!=side)
  reverse[a-first:b-first]=fields['stride'][other[3]-first:other[4]-first]*[-1,1,1]
 fields['reverse']=reverse
 for name,change in fields.items():
  delta=np.zeros_like(rest)
  delta[first:]=change
  print(tag,name,int(sum(np.linalg.norm(delta,axis=1)>.001)))
  key(ob,'Slide'+name.capitalize(),rest,delta)
bpy.ops.wm.save_as_mainfile(filepath=str(dest.resolve()),compress=True)
