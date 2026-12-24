"""M01 第2〜4稿の縦断面と第4稿に対する局所試験。原本を変更しない。

python3 -B inspect_nose.py 出力用の新しいディレクトリ [--sections-only]
"""
import os
os.environ['OPENBLAS_NUM_THREADS'] = '1'
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'

from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'shared')]
CUTS = ('r02','r03','r04','local','A','B','C')
VIEWS = {
    'r04': ('main','reverse','lower','lowq','profile','art','nose'),
    'local': ('main',),
    'A': ('main','profile'),
    'B': ('main','profile','lowq'),
    'C': ('main','reverse','lower','lowq','profile','art','nose'),
}
X = np.array([-18.,-14.,-11.,-8.,-6.,-4.,-2.,-1.,0.,1.,2.,4.,6.,8.,11.,14.,18.])
Z = np.arange(1621.,1654.1,.5)


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def write(path, data):
    path.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,indent=2)+'\n',
                    encoding='utf8')


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def scan(scene):
    from profiles import ray
    import bpy
    scene.frame_set(1)
    body = scene.objects['Body'].evaluated_get(bpy.context.evaluated_depsgraph_get())
    if not np.allclose(np.array(body.matrix_world),np.eye(4)):
        raise ValueError('Body の原点を要確認')
    y = np.array([[ray(body,(u,219.,w),(0,-1,0),1) for w in Z] for u in X])
    if not np.isfinite(y).all() or y.min() < 120.:
        raise ValueError('縦断面の欠測')
    return y


def draw(scene, path, key):
    import bpy, lighting
    from mathutils import Vector, Matrix
    lighting.setup(scene)
    scene.render.film_transparent = False
    scene.cycles.adaptive_min_samples = 6
    scene.cycles.adaptive_threshold = .033
    c = bpy.data.cameras.new('鼻下面の確認')
    cam = bpy.data.objects.new(c.name,c)
    scene.collection.objects.link(cam)
    scene.camera = cam
    c.sensor_fit = 'HORIZONTAL'
    if key in ('art','nose'):
        # 原画角と鼻口斜めの投影は共通撮影と合わせ、試写の解像度と標本数だけを下げる。
        scene.render.resolution_x = scene.render.resolution_y = 556
        scene.cycles.samples = 18
        spec = read(HERE/'r04/cameras.json')['art_head' if key == 'art' else 'nose_q']
        basis = np.array(spec['uvw'])
        matrix = Matrix(basis.T.tolist()).to_4x4()
        matrix.translation = Vector((spec['center_mm']+basis[2]*spec['d_mm'])/1000.)
        cam.rotation_mode = 'QUATERNION'
        cam.matrix_world = matrix
        c.type = spec['projection']
        c.ortho_scale = spec['width_mm']/1000.
        c.sensor_width = 36.
        c.lens = 36.*spec['d_mm']/spec['width_mm']
        c.clip_start = spec['near_mm']/1000.
        c.clip_end = spec['far_mm']/1000.
        c.shift_x,c.shift_y = spec['shift']
    else:
        scene.render.resolution_x = 338
        scene.render.resolution_y = 268
        scene.cycles.samples = 15
        c.type = 'ORTHO'
        c.ortho_scale = .063
        target = Vector((0.,.151,1.640))
        angles = {'lowq':(48.,-18.),'profile':(90.,0.)}
        yaw,pitch = np.deg2rad(angles.get(key,(0.,0.)))
        axis = Vector((np.sin(yaw)*np.cos(pitch),np.cos(yaw)*np.cos(pitch),np.sin(pitch)))
        cam.location = target + axis*4.
        cam.rotation_euler = (-axis).to_track_quat('-Z','Y').to_euler()
        if key == 'reverse':
            for ob in scene.objects:
                if ob.type == 'LIGHT':
                    ob.location.x *= -1.
                    ob.rotation_euler = (Vector((0.,0.,1.24))-ob.location).to_track_quat('-Z','Y').to_euler()
        if key == 'lower':
            keylamp = scene.objects['DV.Key']
            keylamp.location = Vector((-.54,1.86,.88))
            keylamp.data.energy = 135.
            keylamp.rotation_euler = (target-keylamp.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def blender_run(case, work, out, mode):
    import bpy
    import studio
    work,out = Path(work),Path(out)
    if case.startswith('r'):
        obj = read(HERE/case/'readback.json')
        if case == 'r04':
            path,sha = HERE/'source.blend',obj['source_sha256']
        else:
            path,sha = HERE/case/'study.blend',obj['blend_sha256']
        if digest(path) != sha or obj['person'] != 'M01' or obj['revision'] != case:
            raise ValueError('入力原本の照合失敗 '+case)
        bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
        scene = bpy.context.scene
    else:
        scene = studio.new_scene()
        with np.load(work/'head.npz') as data:
            studio.surface(data['v'],data['q'],data['t'])
        studio.eyes()
    np.save(work/'front.npy',scan(scene))
    if mode == 'full':
        for key in VIEWS.get(case,()):
            draw(scene,out/f'inspect-{case}-{key}.png',key)


def measures(y):
    # 正中縦断面。正の傾きで面が下を向く。鼻孔の奥行で飛ぶ外側の縦断面には適用しない。
    i = np.where(X == 0)[0][0]
    dz = np.gradient(y[i],Z)
    dx = (y[i+1]-y[i-1])*.5
    slope = np.degrees(np.arctan(dz))
    q = (Z>=1628.) & (Z<=1644.)
    j = np.where(q)[0][np.argmax(slope[q])]
    # 左右方向の傾きも含む。点光源近似で、遮蔽や環境光の効果は含めない。
    u,v,w = 1850.,1250.-y[i],2850.-Z
    dot = (-u*dx+v-w*dz)/np.sqrt((u*u+v*v+w*w)*(1.+dz*dz+dx*dx))
    # 既存 profiles.py の「隣り合う割線の向きの差」と絶対的な面の傾きは別に残す。
    cut = (Z>=1628.) & (Z<=1638.)
    secants = np.degrees(np.arctan(np.diff(y[i,cut])/np.diff(Z[cut])))
    return dict(peak_z_mm=float(Z[j]),peak_down_deg=round(float(slope[j]),3),
                min_cos_to_key=round(float(dot[q].min()),4),
                max_secant_turn_deg=round(float(np.max(np.abs(np.diff(secants)))),3),
                central_angle_deg=slope.round(3).tolist(),central_key_cos=dot.round(4).tolist(),
                y_mm=y.round(5).tolist())


def darkness(path):
    from PIL import Image
    with Image.open(path) as image:
        a = np.asarray(image.convert('RGB'),float)
    if a.shape != (268,338,3):
        raise ValueError('正面正投影の寸法が不一致')
    c = a @ np.array([.2126,.7152,.0722])
    row,col = np.indices(c.shape)
    x = (168.5-col)*63./338.
    z = 1640.+(133.5-row)*63./338.

    def median(x0,x1,z0,z1):
        return float(np.median(c[(x>=x0)&(x<x1)&(z>=z0)&(z<z1)]))

    def band(z0,z1):
        center = median(-2.,2.,z0,z1)
        right = median(5.,8.,z0,z1)
        left = median(-8.,-5.,z0,z1)
        return {k:round(v,2) for k,v in dict(center=center,person_R=right,person_L=left,
                                              side_mean_minus_center=(right+left)*.5-center).items()}

    h = np.arange(1631.,1642.1,.5)
    values = np.array([median(-2.,2.,p-.5,p+.5) for p in h])
    return dict(philtrum=band(1632.,1636.),under_tip=band(1637.,1641.),
                up_1_mm=band(1633.,1637.),down_1_mm=band(1631.,1635.),
                min_z_mm=float(h[values.argmin()]),min_center=round(float(values.min()),2))


def run(out, mode):
    import inspect_floor
    out = out.resolve()
    out.mkdir(parents=True,exist_ok=False)
    data = dict(blender='4.3.2',x_mm=X.tolist(),z_mm=Z.tolist(),
                method='First +Y hit on frame 1. Sagittal angle atan(dY/dZ) at X=0, centered 1 mm '
                       'baseline. Peak in Z 1628–1644 mm. Max turn uses adjacent 0.5 mm secants '
                       'in Z 1628–1638 mm. PNG medians on display RGB. See README.',
                samples={})
    baseline = read(HERE/'landmarks.json')['face']
    with TemporaryDirectory(dir=out) as root:
        work = Path(root)
        for case in CUTS:
            entry = {}
            if case.startswith('r'):
                path = HERE/'source.blend' if case=='r04' else HERE/case/'study.blend'
                entry.update(input=path.relative_to(HERE).as_posix(),sha256=digest(path))
            else:
                pts = inspect_floor.sample(case,work/'head.npz')
                delta = {k:np.round(np.subtract(p,baseline[k]),5).tolist()
                         for k,p in pts.items() if p is not None and
                         np.linalg.norm(np.subtract(p,baseline[k])) > .0001}
                entry.update(input='Procedural head only, temporary',face_point_delta_mm=delta)
            subprocess.run(['blender','-b','--factory-startup','--disable-autoexec','-t','2',
                            '--python-exit-code','1','-P',str(Path(__file__).resolve()),'--',
                            'sample',case,str(work),str(out),mode],check=True)
            y = np.load(work/'front.npy')
            entry.update(measures(y))
            if case=='r04':
                ref = y
                stored = read(HERE/'profiles-r04.json')['1']['subnasal_Z_to_frontY_at_X0']
                if abs(entry['max_secant_turn_deg']-stored['max_turn_deg']) > .002:
                    raise ValueError('第4稿との既存検査値の不一致')
            if not case.startswith('r'):
                mask = (Z>=1628.) & (Z<=1644.)
                entry['max_abs_y_change_x0_mm'] = round(float(np.max(np.abs((y-ref)[X==0][:,mask]))),5)
            if mode=='full':
                for key in VIEWS.get(case,()):
                    path = out/f'inspect-{case}-{key}.png'
                    view = dict(image=path.name,sha256=digest(path))
                    if key in ('main','reverse','lower'):
                        view.update(darkness(path))
                    entry.setdefault('views',{})[key] = view
            data['samples'][case] = entry
            print(case,entry['peak_z_mm'],entry['peak_down_deg'],entry['max_secant_turn_deg'],flush=True)
            write(out/'inspect-nose.json',data)


if __name__ == '__main__':
    if '--' in sys.argv and sys.argv[sys.argv.index('--')+1:][:1] == ['sample']:
        blender_run(*sys.argv[sys.argv.index('--')+2:])
    else:
        from argparse import ArgumentParser
        cli = ArgumentParser(description=__doc__)
        cli.add_argument('out',type=Path)
        cli.add_argument('--sections-only',action='store_true')
        args = cli.parse_args()
        run(args.out,'sections' if args.sections_only else 'full')
