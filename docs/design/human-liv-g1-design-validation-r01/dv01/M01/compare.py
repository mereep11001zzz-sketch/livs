import bpy,numpy as np,hashlib,sys,json
from pathlib import Path
def calc(path):
 bpy.ops.wm.open_mainfile(filepath=str(path/'source.blend'),load_ui=False,use_scripts=False)
 d={}
 for frame in (1,2):
  scene=bpy.context.scene; scene.frame_set(frame)
  dg=bpy.context.evaluated_depsgraph_get()
  d[str(frame)]={}
  for name in ('Body','Trunks','Eye.R','Eye.L'):
   obj=bpy.data.objects[name].evaluated_get(dg)
   m=obj.data
   sha=hashlib.sha256()
   for key, channel, size, ty in [('vertices','co',3,'<f4'),('loops','vertex_index',1,'<i4'),('polygons','loop_start',1,'<i4'),('polygons','material_index',1,'<i4')]:
    group=getattr(m,key)
    prop=np.empty(len(group)*size,dtype=ty)
    group.foreach_get(channel,prop)
    sha.update(prop.tobytes())
   if name=='Body':
    g=m.attributes['Clay']; a=np.empty(len(g.data),'<f4'); g.data.foreach_get('value',a);sha.update(a.tobytes())
   d[str(frame)][name]=sha.hexdigest()
 return d
args=sys.argv[sys.argv.index('--')+1:]
a,b=map(lambda s:Path(s).resolve(),args[:2])
p,q=calc(a),calc(b)
assert p==q,(p,q)
for nm in ('landmarks.json','reopen.json'):
 assert (a/nm).read_bytes()==(b/nm).read_bytes()
print('REPEAT OK')
Path(args[2]).write_text(json.dumps({'method':'SHA256 of evaluated coordinates <f4, loop vertices / polygon starts / material IDs <i4, Body Clay <f4, in this order','match':True,'poses':p,'landmarks_and_reopen_byte_identical':True},indent=2)+'\n')
