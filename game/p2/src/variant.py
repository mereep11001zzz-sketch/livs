"""Dedicated adult right forearm variant, preserving the left working hand.
Run on Adults.blend. Rebuild the terminal skin as a capped, weighted loop."""
from pathlib import Path
import bpy,bmesh
from mathutils import Vector as V
from math import sqrt
root=Path(__file__).resolve().parents[1]
for o in list(bpy.context.scene.objects):
 if o.name[:-1] not in ('Skin','Drive.'):bpy.data.objects.remove(o,do_unlink=True)
for sex in 'MF':
 o=bpy.data.objects['Skin'+sex]
 arm=bpy.data.objects['Drive.'+sex]
 wrist=arm.data.bones['HandR'].head_local
 elbow=arm.data.bones['ForeR'].head_local
 axis=(wrist-elbow).normalized()
 end=elbow.lerp(wrist,.58)
 bm=bmesh.new()
 bm.from_mesh(o.data)
 # Distal region is disconnected below the elbow in this A pose.
 zone=[v for v in bm.verts if v.co.x<-.19 and abs(v.co.z-end.z)<.082]
 edges=set(e for v in zone for e in v.link_edges)
 faces=set(f for e in edges for f in e.link_faces)
 result=bmesh.ops.bisect_plane(bm,geom=zone+list(edges)+list(faces),dist=.00001,plane_co=end,plane_no=axis,clear_outer=False)
 cut=[e for e in result['geom_cut'] if isinstance(e,bmesh.types.BMEdge)]
 assert len(cut)>6
 ring=set(v for e in cut for v in e.verts)
 assert len(ring)==len(cut)
 todo=[min((v for v in bm.verts if v.co.x<-.24),key=lambda v:v.co.z)]
 remove=set()
 while todo:
  v=todo.pop()
  if v in ring or v in remove:continue
  remove.add(v)
  todo.extend(e.other_vert(v) for e in v.link_edges)
 assert 250<len(remove)<1800,len(remove)
 bmesh.ops.delete(bm,geom=list(remove),context='VERTS')
 deform=bm.verts.layers.deform.active
 group=o.vertex_groups['ForeR'].index
 for v in ring:
  v[deform].clear();v[deform][group]=1
 # Form three new circumferential loops. No hand scaling or buried digits.
 center=sum((v.co for v in ring),V())/len(ring)
 for distance,taper in [(.016,.92),(.028,.69),(.035,.39)]:
  copy={}
  for v in ring:
   n=bm.verts.new(center+(v.co-center).normalized()*taper*(.042 if sex=='M' else .034)+axis*distance)
   n[deform][group]=1
   for layer in bm.verts.layers.shape.values():n[layer]=n.co
   copy[v]=n
  edges=[]
  for e in cut:
   a,b=e.verts
   bm.faces.new((a,b,copy[b],copy[a]))
   edges.append(bm.edges.get((copy[a],copy[b])))
  ring=set(copy.values());cut=edges
  center=sum((v.co for v in ring),V())/len(ring)
  center-=axis*distance
 bmesh.ops.holes_fill(bm,edges=cut,sides=0)
 bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
 for f in bm.faces:f.smooth=True
 print(sex,len(remove),'removed;',len(ring),'loop;',sum(not e.is_manifold for e in bm.edges),'boundary')
 bm.to_mesh(o.data);bm.free();o.data.update()
 bpy.context.view_layer.objects.active=arm
 bpy.ops.object.mode_set(mode='EDIT')
 bones=arm.data.edit_bones
 for b in list(bones):
  if b.name.endswith('R') and b.name.startswith(('Hand','Digit','Tip')):bones.remove(b)
 bones['ForeR'].tail=end
 bpy.ops.object.mode_set(mode='OBJECT')
 for g in list(o.vertex_groups):
  if g.name.endswith('R') and g.name.startswith(('Hand','Digit','Tip')):o.vertex_groups.remove(g)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'master'/'Forearm.blend'),compress=True)
