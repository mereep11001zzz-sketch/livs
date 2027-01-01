import bpy,json,pathlib,math
from mathutils import Vector
P=pathlib.Path(__file__).resolve().parent
for row in json.loads((P/'SCENE-INPUT.json').read_text())['variants']:
 bpy.ops.wm.open_mainfile(filepath=str(P/(row['variant_id']+'.blend')))
 objs=[x for x in bpy.context.scene.objects if x.type=='MESH']
 corners=[o.matrix_world@Vector(c) for o in objs for c in o.bound_box]
 lo=Vector(tuple(min(v[i] for v in corners) for i in range(3)));hi=Vector(tuple(max(v[i] for v in corners) for i in range(3)))
 mid=(lo+hi)/2
 bpy.ops.object.camera_add(location=mid+Vector((3,-4,3)))
 c=bpy.context.object;c.rotation_euler=(mid-c.location).to_track_quat('-Z','Y').to_euler();c.data.type='ORTHO';c.data.ortho_scale=3.5
 s=bpy.context.scene;s.camera=c
 s.render.engine='BLENDER_WORKBENCH'
 s.render.resolution_x=1000;s.render.resolution_y=800;s.render.resolution_percentage=100
 s.display.shading.light='STUDIO';s.display.shading.color_type='MATERIAL';s.display.shading.show_shadows=True;s.display.shading.show_cavity=True;s.display.shading.cavity_type='BOTH'
 s.display.shading.background_type='WORLD';s.world=bpy.data.worlds.new('neutral-render-only');s.world.color=(.1,.1,.1)
 s.render.image_settings.file_format='PNG';s.render.filepath=str(P/(row['variant_id']+'-blender.png'))
 bpy.ops.render.render(write_still=True)
