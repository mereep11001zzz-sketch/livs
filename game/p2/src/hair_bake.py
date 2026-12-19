from pathlib import Path
import bpy, numpy as np,sys
out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
for o in bpy.context.scene.objects:
 data=o.data;name=o.name
 assert len(data.splines)==len(data['root_face'])==720
 arr=np.array([[p.co[:3] for p in s.points] for s in data.splines],dtype='<f')
 assert arr.shape==(720,17,3)
 arr=arr[:,:,[0,2,1]];arr[:,:,2]*=-1
 arr.tofile(out/(name+'.bin'))
 print(name,arr.shape,data['surface'])
