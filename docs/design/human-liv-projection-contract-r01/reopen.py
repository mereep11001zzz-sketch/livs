"""Run as a second Blender process with calibration.blend loaded."""
import bpy,json,hashlib
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view
P=Path(__file__).parent
m=json.loads((P/'manifest.json').read_text())
s=bpy.context.scene
assert Path(bpy.data.filepath).resolve()==(P/m['source']).resolve()
assert hashlib.sha256((P/m['source']).read_bytes()).hexdigest()==m['source_sha256']
points={p['id']:p for p in m['points']}
assert set(points).issubset(bpy.data.objects.keys())
errs=[]
for v in m['views']:
    cam=bpy.data.objects[v['view']]
    assert cam.type=='CAMERA' and cam.data.type=='ORTHO'
    assert abs(cam.data.ortho_scale-v['ortho_scale_m'])<1e-6
    for id,p in points.items():
        ob=bpy.data.objects[id]
        assert (ob.matrix_world.translation-__import__('mathutils').Vector(p['xyz_m'])).length < 1e-6
        uv=world_to_camera_view(s,cam,ob.matrix_world.translation)
        target=v['projection_px'][id]
        err=((uv.x*384-.5-target[0])**2+((1-uv.y)*384-.5-target[1])**2)**.5;errs.append(err)
assert max(errs)<.01
s.camera=bpy.data.objects['front']
s.render.filepath=str(P/'reopened-front-normal.png')
bpy.ops.render.render(write_still=True)
for o in bpy.data.objects:
    if o.type=='MESH': o.hide_render=o.name not in points
s.render.filepath=str(P/'reopened-front-markers.png')
bpy.ops.render.render(write_still=True)
(P/'reopen-result.json').write_text(json.dumps({'status':'reopened same synthetic .blend in a separate process','source_sha':m['source_sha256'],'projection_checks':len(errs),'max_reopened_ndc_error_px':max(errs)},indent=2)+'\n')
