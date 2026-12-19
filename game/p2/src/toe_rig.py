"""Author left and right MTP, PIP/IP and DIP chains in a P2.36 master."""
from pathlib import Path
import bpy,numpy as np,sys,json
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).parent))
from extremities import points,game,blender,foot_fields
from toes import layout,weights,shape,frame
from segments import Blueprint
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'thorax'))
from layers import parts
from pinch import comps

def joint(label,side):
 n=label[-1]
 return ('Toe' if label.startswith('Proximal') else 'ToeMid' if label.startswith('Middle') else 'ToeEnd')+n+side

def setup(s):
 rig=bpy.data.objects['Drive.'+s]
 blue=Blueprint(s)
 q=blue.points['FootL']
 origin,Q=frame(s)
 forms,joints=layout(s)
 paths=json.loads(rig.get('foot_paths','{}'))
 delta=json.loads(rig['segment_offsets'])
 def fields(v):
  extra=blue.fields(v[:,[0,2,1]]*[1,-1,1])
  return {**{k:x[:,[0,2,1]]*[1,1,-1] for k,x in extra.items()},**foot_fields(v,s,q[2],q[0],False)}
 bpy.context.view_layer.objects.active=rig
 rig.hide_set(False)
 bpy.ops.object.mode_set(mode='EDIT')
 for side,sign in zip('LR',[1,-1]):
  def game_space(p):return (origin+p@Q.T)*[sign,1,1]
  names=[joint(n,side) for n in joints]
  slots=game_space(np.array(list(joints.values())))
  for key,x in fields(slots).items():
   for name,d in zip(names,x):
    if np.linalg.norm(d)>.001:delta.setdefault(key,{})[name]=(d*.001).tolist()
  for j,(part,name)in enumerate(zip(joints,names)):
   tip=forms['Structure'][part][0][-1]
   child=rig.data.edit_bones.new(name)
   start=part.startswith('Proximal')
   child.parent=rig.data.edit_bones['Foot'+side if start else names[j-1]]
   child.head=Vector(blender(slots[j]))
   child.tail=Vector(blender(game_space(tip) if part.startswith('Distal') else slots[j+1]))
   child.use_connect=not start
 bpy.ops.object.mode_set(mode='OBJECT')
 rig['segment_offsets']=json.dumps(delta,separators=(',',':'))
 for layer in ('Skin',*paths.keys()):
  obj=bpy.data.objects[layer+s]
  v=points(obj);base=v.copy()
  obj.data.calc_loop_triangles()
  t=np.array([list(a.vertices) for a in obj.data.loop_triangles])
  if layer=='Skin':
   # Resolve pre-existing web intersections before computing skinning.
   # P2.36's baked near mesh uses exactly the authored vertex order.
   tag=s+('X' if Path(bpy.data.filepath).stem=='Forearm' else '')
   mesh=parts(Path(sys.argv[-2])/(tag+'.bin'))[1][0][0]
   assert v.shape==mesh.shape
   keep=(v[:,1]<78)&(v[:,2]>65)
   assert np.max(abs(mesh[keep]-v[keep]))<10
   v[keep]=mesh[keep]
  for side,sign in zip('LR',[1,-1]):
   if layer=='Structure':
    # Follow the individual shank sections near the malleoli, with the
    # lateral shaft lying more posterior than the broad medial shaft.
    group=obj.vertex_groups['Shin'+side].index
    owned=np.array([any(g.group==group and g.weight>.99 for g in p.groups) for p in obj.data.vertices])
    for ids in comps(owned,t):
     if v[ids,1].min()>115:continue
     lateral=np.mean(v[ids,0])*sign>(101 if s=='M' else 86)
     for ring in np.array(ids).reshape(7,10):
      x,y,z=v[ring].mean(0)
      f=np.interp(y,[82,111,185,289,410],[.8,1.,1.,.55,0.])
      if s=='M':
       if lateral:
        shift=np.interp(y,[97,125,204,310,415],[.25,.9,1.,.6,0.])
        v[ring,0]-=sign*3.8*shift
        v[ring,2]-=4.*shift
       continue
      if lateral:
       v[ring,0]-=sign*6.9*f
       v[ring,2]-=9.7*f
      else:
       v[ring,0]-=(v[ring,0]-x)*.14*f+sign*1.3*f
       v[ring,2]-=np.interp(y,[82,111,185,289,410],[0.,3.,6.,4.,0.])
   names=['Foot'+side]+[joint(n,side)for n in joints]
   gs=[obj.vertex_groups.get(n) or obj.vertex_groups.new(name=n) for n in names]
   def bind(ids,co,label):
    W=weights(s,co,joints,layer,label)
    assert np.min(W)>-1e-8
    for i,k in enumerate(ids):
     x=W[i]
     if x[0]>.999999:continue
     for group in [g.group for g in obj.data.vertices[int(k)].groups]:
      obj.vertex_groups[group].remove([int(k)])
     for j in np.flatnonzero(x>1e-6):gs[j].add([int(k)],float(x[j]),'REPLACE')
   if layer=='Skin':
    local=(v*[sign,1,1]-origin)@Q
    ids=np.where((v[:,0]*sign>0)&(local[:,2]>68)&(local[:,1]<96))[0]
    back=np.full(len(v),-1);back[ids]=np.arange(len(ids))
    f=back[t];f=f[f.min(1)>=0]
    before=local[ids]
    co=shape(s,before,f)
    v[ids]+=(co-before)@Q.T*[sign,1,1]
    bind(ids,co,'')
   else:
    for name,d,lo,hi in paths[layer]:
     if d!=side:continue
     co=forms[layer][name][0]
     converted=(origin+co@Q.T)*[sign,1,1]
     assert np.max(np.abs(v[lo:hi]-converted))<6
     v[lo:hi]=converted
     bind(range(lo,hi),co,name)
  changed=np.where(np.linalg.norm(base-v,axis=1)>.0005)[0]
  moves=fields(v[changed])
  old=fields(base[changed])
  for key in obj.data.shape_keys.key_blocks:
   off=v[changed]-base[changed]
   if key.name in moves:off+=moves[key.name]-old[key.name]
   for i,d in zip(changed,blender(off)):
    key.data[int(i)].co+=Vector(d)
    # Pose examples are encoded relative to the matching frozen reference.
    if key.name in ('SculptReach','SculptCarry'):
     obj.data.attributes[key.name+'Reference'].data[int(i)].vector+=Vector(d)
  for i in changed:obj.data.vertices[int(i)].co=Vector(blender(v[i]))
  obj.data.update()
  print(s,layer,'modified',len(changed),'groups',len(obj.vertex_groups))
if __name__=='__main__':
 out=Path(sys.argv[-1]).resolve()
 assert out.stem==Path(bpy.data.filepath).stem and out.stem in ('Adults','Forearm') and not out.exists()
 for s in 'MF':setup(s)
 bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
