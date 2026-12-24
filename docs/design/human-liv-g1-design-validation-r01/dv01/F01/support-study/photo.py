"""Counterpart to the already archived R09 frames. All comparisons use the original cameras."""
import csv
import bpy
from lid_test import readj, writej, objhash, lighting, clay, switchview

VIEWS = (('gray','art_head'), ('gray','eyes'), ('gray','head_q35'), ('gray','head_q-35'),
         ('gray','eye_q'), ('saved','eye_q'), ('mirror','eye_q'), ('saved','art_head'),
         ('mirror','art_head'))


def render(scene, ref, out, record):
    cams = readj(ref/'cameras.json')
    with (ref/'renders.csv').open() as f:
        entries = {r['view']:r for r in csv.DictReader(f) if r['frame'] == '1'}
    scene.render.use_persistent_data = True
    assert scene.render.engine == 'CYCLES' and scene.cycles.device == 'CPU'
    single = clay()
    rows = []
    folder = out/'views'
    folder.mkdir(exist_ok=False)
    for mode, key in VIEWS:
        uniform = mode != 'gray'
        scene.frame_set(1)
        lights = lighting(scene, mode == 'mirror')
        if uniform:
            spec = readj(ref/'relief'/mode/'uniform.json')
            assert spec['lights'] == lights
            row = spec['views'][key]
            n, samples = row['n'], spec['samples']
            previous = ref/'relief'/mode/row['filename']
            assert objhash(previous) == row['sha256']
        else:
            row = entries[key]
            n, samples = int(row['n']), int(row['samples'])
            previous = ref/'renders'/row['file']
            assert objhash(previous) == row['png_sha256']
        bpy.context.view_layer.material_override = single if uniform else None
        scene.cycles.samples = samples
        scene.cycles.adaptive_min_samples = min(samples, 12)
        switchview(scene, scene.objects['DV.'+key], key, cams[key], n)
        bpy.context.view_layer.update()
        photo = folder/(mode+'-'+key+'.png')
        scene.render.filepath = str(photo)
        bpy.ops.render.render(write_still=True)
        rows.append(dict(
            camera=key, n=n, samples=samples, mode=mode, frame=1,
            lighting=lights, exposure=scene.view_settings.exposure,
            saved_frame=previous.relative_to(ref.parent).as_posix(),
            saved_sha256=objhash(previous), trial=photo.name, trial_sha256=objhash(photo)))
        print('R09 POSE', photo.name, flush=True)
        writej(folder/'views.json', dict(source=record['source'], study=record['study'],
               cameras=record['cameras'], geometry=record['scope']['after']['geometry_sha256'],
               seed=scene.cycles.seed, color=scene.view_settings.view_transform,
               look=scene.view_settings.look, views=rows))
    bpy.context.view_layer.material_override = None
    lighting(scene,False)
