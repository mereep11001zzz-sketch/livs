from pathlib import Path
import numpy as np,bpy,sys,struct
dest=Path(sys.argv[-1])/'Oral.bin'
def emit(a,kind='f'):
 data=np.array(a,dtype='<'+kind).tobytes()
 target.write(struct.pack('<I',len(data)));target.write(data)
with dest.open('wb') as target:
 for tag in 'MF':
  for name in ['Upper','Lower','Tongue']:
   o=bpy.data.objects[tag+'.'+name];me=o.data
   me.calc_loop_triangles()
   emit([(v.co.x,v.co.z,-v.co.y) for v in me.vertices])
   emit([(v.normal.x,v.normal.z,-v.normal.y) for v in me.vertices])
   emit([list(t.vertices)[::-1] for t in me.loop_triangles],'i')
   emit([o['follow']])
   print(o.name,len(me.vertices),len(me.loop_triangles))
