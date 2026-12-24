"""M01 第7稿の実形状から試案を独立に比較。原本は保存しない。"""
from pathlib import Path
from hashlib import sha256
import sys
import json
import numpy as np
import bpy
from mathutils import Vector,Matrix

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path[:0]=[str(HERE),str(HERE.parent)]
ORIGINAL='a4f289fc374591d1783a80910d3c0f69ddd85cb41be46ecb1f81f5b25caf7461'
CAMERA='a201b2b03abfeb01e230fc97783916bf09e2b1e432d7ad3abbd90a07833c0a11'
LAMP='b7fb4291b20d67e4bc9c48c77575db60da19f49fe61ef5c188c3d0ba129853e2'
# 共通カメラ名または (中心 XYZ、幅、水平・垂直角)、画素数、顔の単一材、左右反転光、姿勢
STUDY={
    'art':('art_head',624,0,0,1),
    'front':('head_front',564,1,0,1),
    'right':('head_q35',584,0,0,1),
    'left':('head_q-35',584,0,0,1),
    'clay':('head_q35',584,1,0,1),
    'mirror':('head_q35',584,1,1,1),
    'side':('head_right',584,0,0,1),
    'profile':('head_left',584,1,1,1),
    'under':('head_low',536,1,0,1),
    'up':('head_high',536,1,1,1),
    'orbit':((22,135,1697,130,27,4),484,1,0,1),
    'mouth':((11,122,1620,150,55,-8),484,1,1,1),
    'jaw':((16,72,1570,218,64,-14),512,1,1,1),
    'full':('art_body',932,0,0,1),
    'back':('body_back',844,0,1,1),
    'wide':('body_front',944,0,0,2),
    'arm':((179,18,1208,624,18,4),552,0,0,1),
    'elbow':((253,20,1134,410,49,-4),484,0,1,1),
    'chest':((0,20,1280,648,0,0),592,0,0,1),
    'upper':((0,30,1329,696,34,6),612,0,0,1),
    'backarm':((165,0,1234,640,146,-3),544,0,1,1),
    'abduct':((214,20,1290,568,26,-10),548,0,0,2),
    'reverse':((214,20,1290,568,149,-8),548,0,1,2),
    'legs':((0,12,542,680,0,0),574,0,0,1),
    'medial':((4,10,473,776,-35,3),574,0,0,1),
    'knee':((120,10,560,465,62,-4),484,0,1,1),
    'shins':((0,24,326,715,18,-3),544,0,0,1),
    'calves':((0,0,370,766,146,8),536,0,1,1),
    'trunks':((0,26,920,492,23,4),470,0,0,1),
    'seat':((0,10,920,492,144,-2),470,0,1,1),
    'feet':((161,56,146,364,-37,10),508,0,1,1),
}


def check(path,digest):
    if sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError('入力が対象版と異なる '+path.name)


def launch(base):
    src=base/'source.blend'
    check(src,ORIGINAL)
    check(base/'r07'/'cameras.json',CAMERA)
    check(base.parent/'shared'/'lighting.py',LAMP)
    sys.path[:0]=[str(base),str(base.parent/'shared'),str(base/'brow-study-r06')]
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    assert s['revision']=='DV01-M01-07'
    s.frame_set(1)
    return s


def photograph(base,s,root,views,meta):
    import studio,lighting
    from brow_archive import split,pixels
    cfg=json.loads((base/'r07'/'cameras.json').read_text())
    cam=bpy.data.objects.new('M01 support',bpy.data.cameras.new('M01'))
    s.collection.objects.link(cam)
    s.camera=cam
    c=cam.data
    plain=studio.gray('Surface .44',.44)
    saved={n:list(s.objects[n].data.materials) for n in ('Body','Eye.R','Eye.L')}
    assert not s.objects['Trunks'].hide_render
    for key in views:
        view,res,clay,reflect,frame=STUDY[key]
        s.frame_set(frame)
        for n,slots in saved.items():
            mesh=s.objects[n].data
            for i,material in enumerate(slots):
                mesh.materials[i]=plain if clay else material
        lighting.setup(s)
        if reflect:
            for light in s.objects:
                if light.type=='LIGHT':
                    light.location.x*=-1
                    light.rotation_euler=(Vector((0,0,1.24))-light.location).to_track_quat('-Z','Y').to_euler()
        s.cycles.samples=16
        s.cycles.adaptive_min_samples=7
        s.cycles.adaptive_threshold=.031
        s.render.film_transparent=False
        s.render.resolution_x=s.render.resolution_y=res
        if isinstance(view,str):
            q=cfg[view]
            basis=np.asarray(q['uvw'])
            M=Matrix(basis.T.tolist()).to_4x4()
            M.translation=Vector((q['center_mm']+basis[2]*q['d_mm'])*.001)
            c.type=q['projection']
            c.ortho_scale=q['width_mm']*.001
            c.lens=36.*q['d_mm']/q['width_mm']
            c.shift_x,c.shift_y=q['shift']
        else:
            x,y,z,width,yaw,pitch=view
            a,b=np.deg2rad((yaw,pitch))
            axis=Vector((np.sin(a)*np.cos(b),np.cos(a)*np.cos(b),np.sin(b)))
            M=(-axis).to_track_quat('-Z','Y').to_matrix().to_4x4()
            M.translation=Vector((x,y,z))*.001+axis*4.
            c.type='ORTHO'
            c.ortho_scale=width*.001
            c.shift_x=c.shift_y=0.
        cam.matrix_world=M
        c.sensor_fit='HORIZONTAL'
        c.sensor_width=36.
        c.clip_start=.005
        c.clip_end=15.
        bpy.context.view_layer.update()
        path=root/(key+'.png')
        s.render.filepath=str(path)
        bpy.ops.render.render(write_still=True)
        raw=path.read_bytes()
        clean=raw[:8]+b''.join(block for kind,block in split(raw) if kind not in (b'tEXt',b'zTXt',b'iTXt'))
        if pixels(clean)!=pixels(raw):
            raise ValueError('画像データ不一致')
        path.write_bytes(clean)
        meta['views'][key]=dict(camera=view,uniform=bool(clay),reflected_lamps=bool(reflect),frame=frame,
            n=res,sha256=sha256(clean).hexdigest(),idat=pixels(clean),projection=c.type,
            width_mm=q['width_mm'] if isinstance(view,str) else width,shift=[c.shift_x,c.shift_y],
            matrix_m=[list(row) for row in cam.matrix_world])
        (root/'views.json').write_text(json.dumps(meta,indent=2,allow_nan=False)+'\n')


def main(base,output,code,*views):
    base=Path(base).resolve()
    out=Path(output).resolve()/code
    out.mkdir(parents=True,exist_ok=True)
    s=launch(base)
    meta=dict(input_sha256=ORIGINAL,camera_sha256=CAMERA,lamp_sha256=LAMP,
              blender=bpy.app.version_string,design=code,views={})
    if code!='R07':
        import support_release
        meta['edit']=support_release.edit(s,base,code,out)
    previous=out/'views.json'
    if previous.exists():
        old=json.loads(previous.read_text())
        meta['views']=old['views']
        assert old==meta
    photograph(base,s,out,views,meta)


if __name__=='__main__':
    main(*sys.argv[sys.argv.index('--')+1:])
