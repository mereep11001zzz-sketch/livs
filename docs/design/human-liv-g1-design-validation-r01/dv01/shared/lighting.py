"""Neutral, soft, object-space lighting. Intended for Blender 4.3 Cycles on CPU."""
import bpy
from mathutils import Vector
LAMP=(
   ('Key', (1.85,1.25,2.85), 191, 1.39),
   ('Fill',(-1.62,1.27,1.88), 55, 1.80),
   ('Turn',(-.94,-2.1,2.50), 119, 1.75),
   ('Back',(1.70,-1.35,1.55), 45, 1.82),
)
def setup(s,collection=None):
    collection=collection or s.collection
    for o in list(s.objects):
        if o.type=='LIGHT':
            bpy.data.objects.remove(o,do_unlink=True)
    world=bpy.data.worlds.new('DV.Softbox')
    s.world=world
    world.use_nodes=True
    b=world.node_tree.nodes.get('Background')
    b.inputs['Color'].default_value=(.34,.34,.34,1)
    b.inputs['Strength'].default_value=.70
    for nm, point, energy, size in LAMP:
        name='DV.'+nm
        data=bpy.data.lights.new(name,'AREA')
        o=bpy.data.objects.new(name,data)
        collection.objects.link(o)
        o.location=Vector(point)
        o.rotation_euler=(Vector((0,0,1.24))-o.location).to_track_quat('-Z','Y').to_euler()
        data.shape='DISK'
        data.energy=energy
        data.size=size
        data.color=(1,1,1)
        o.hide_select=True
    s.render.engine='CYCLES'
    s.cycles.device='CPU'
    s.cycles.samples=48
    s.cycles.use_denoising=False
    s.cycles.use_adaptive_sampling=True
    s.cycles.adaptive_min_samples=12
    s.cycles.adaptive_threshold=.023
    s.cycles.seed=421
    s.cycles.use_animated_seed=False
    s.cycles.max_bounces=3
    s.cycles.diffuse_bounces=1
    s.cycles.glossy_bounces=1
    s.cycles.transparent_max_bounces=12
    s.cycles.sample_clamp_indirect=3
    s.render.film_transparent=True
    s.render.resolution_percentage=100
    s.render.pixel_aspect_x=s.render.pixel_aspect_y=1.0
    s.render.use_border=False
    s.render.use_stamp=False
    s.render.use_compositing=False
    s.render.use_sequencer=False
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_mode='RGBA'
    s.render.image_settings.color_depth='8'
    s.render.image_settings.compression=45
    s.display_settings.display_device='sRGB'
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    s.view_settings.exposure=-.68
    s.view_settings.gamma=1.0
    return s
