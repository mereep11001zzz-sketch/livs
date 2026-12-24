"""第9稿の照明・カメラを同一原本へ設定する。画素内容を保ち補助テキストだけを除く。"""
from hashlib import sha256
from pathlib import Path
import csv
import sys
import bpy

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import model
from model import BASE,studio,uniform,lighting,read,digest,r09
from brow_archive import split,pixels

SHOTS=(
    'regular-art_head','regular-eyes','saved-art_head','mirror-art_head',
    'regular-head_q35','regular-head_q-35','saved-eye_q','mirror-eye_q',
    'regular-head_right','saved-head_q35','mirror-head_q35',
)
PRIOR=('regular-art_head','saved-art_head')


def existing(mode,key):
    if mode=='regular':
        fn='1-'+key+'.png'
        loc=BASE/'r09/renders'/fn
        entry=next(r for r in csv.DictReader((BASE/'r09/renders.csv').open()) if r['file']==fn)
        assert entry['camera_sha256']==model.CAMERA
        sha,n,samples=entry['png_sha256'],entry['n'],entry['samples']
    else:
        folder=BASE/'r09/relief'/mode
        data=studio.readj(folder/'uniform.json')
        assert data['cameras_sha256']==model.CAMERA
        entry=data['views'][key]
        loc=folder/entry['filename']
        sha,n,samples=entry['sha256'],entry['n'],data['samples']
    assert studio.objhash(loc)==sha
    return loc.relative_to(BASE).as_posix(),sha,pixels(loc.read_bytes()),int(n),int(samples)


def shoot(out,case,tasks):
    root=out/case
    path=root/'dict.json'
    trials=studio.readj(out/'checks.json')
    s,raw=model.open_raw()
    if case=='fan':
        model.replay(s,raw,out)
    else:
        assert case=='prior'
    same=trials['evaluated']['Standing']['trial' if case=='fan' else 'prior']
    s.frame_set(1)
    s.unit_settings.system='METRIC'
    s.unit_settings.scale_length=1.
    lighting.setup(s)
    s.render.use_persistent_data=True
    c=studio.readj(BASE/'r09'/'cameras.json')
    cameras=studio.collection('DV.Cameras',s)
    mat=uniform.clay()
    data=dict(case=case,source_sha256=model.SOURCE,body_sha256=same,clay_sha256=r09.EXPECTED['Clay'],
              camera_sha256=model.CAMERA,lamp_sha256=model.LAMP,calibration=case=='prior',views={})
    if path.exists():
        prior=studio.readj(path)
        data['views']=prior['views']
        assert data==prior
    for code in tasks:
        assert code in SHOTS
        name=code+'.png'
        target=root/name
        if code in data['views']:
            if target.is_file() and studio.objhash(target)==data['views'][code]['sha256']:
                continue
            raise ValueError(code)
        mode,key=code.split('-',1)
        loc,prior_sha,old_idat,n,samples=existing(mode,key)
        cam=studio.cam_object(key,c[key],cameras)
        studio.switchview(s,cam,key,c[key],n)
        uniform.lighting(s,mode=='mirror')
        bpy.context.view_layer.material_override=None if mode=='regular' else mat
        s.cycles.samples=samples
        s.cycles.adaptive_min_samples=min(samples,12)
        dg=bpy.context.evaluated_depsgraph_get()
        bpy.context.view_layer.update()
        b=s.objects['Body'].evaluated_get(dg).data
        r09.topology(b,r09.EXPECTED['Clay'])
        assert digest(read(b.vertices))==same
        s.render.filepath=str(target)
        bpy.ops.render.render(write_still=True)
        raw=target.read_bytes()
        clean=raw[:8]+b''.join(v for k,v in split(raw) if k not in (b'iTXt',b'tEXt',b'zTXt'))
        assert pixels(clean)==pixels(raw)
        target.write_bytes(clean)
        q=data['views'][code]=dict(target=name,sha256=sha256(clean).hexdigest(),idat=pixels(clean),
               reference=loc,reference_sha256=prior_sha,reference_idat=old_idat,
               same_idat_as_reference=pixels(clean)==old_idat,frame=1,n=n,samples=samples,
               camera=key,mode=mode,seed=s.cycles.seed,exposure=s.view_settings.exposure,
               matrix_m=[list(row) for row in cam.matrix_world])
        studio.writej(path,data)
        model.check()
        print('PHOTO',case,code,q['sha256'],'matches base',q['same_idat_as_reference'],flush=True)


if __name__=='__main__':
    dest,case,*tasks=sys.argv[sys.argv.index('--')+2:]
    shoot(Path(dest).resolve(),case,tasks or (SHOTS if case=='fan' else PRIOR))
