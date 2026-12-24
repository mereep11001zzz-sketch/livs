"""Check the actual open-file route, including a default render without the DV01 setup code.

python3 -B qa/open_blends.py OUT
Four separate background sessions. No save or camera changes in the input files.
"""
import csv,json,hashlib,sys,subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def dump(out,info):
    out.write_text(json.dumps(info,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')


def inspect_loaded(out):
    import bpy
    b=bpy.data
    p=Path(b.filepath).resolve()
    local=p.relative_to(ROOT)
    pid=local.parts[0]
    source=p.name=='source.blend'
    folder=ROOT/pid/'r09'
    ref=json.loads((folder/'readback.json').read_text())
    scene=bpy.context.scene
    s=scene
    assert b.filepath and not b.libraries and sha(p)==ref['source_sha256' if source else 'blend_sha256']
    assert bpy.app.version_string==ref['blender'] and ref['revision']=='r09' and ref['person']==pid
    assert (s.frame_start,s.frame_current,s.frame_end)==(1,1,2)
    assert (s.unit_settings.system,s.unit_settings.scale_length)==('METRIC',1.)
    draw={'Body','Eye.R','Eye.L'}|({'Trunks'} if pid=='M01' else {'Bra','Briefs'})
    def body():
        return {o.name:len(o.data.vertices) for o in s.objects if o.type=='MESH' and o.visible_get() and not o.hide_render}
    assert set(body())==draw
    report=dict(file=local.as_posix(),sha256=sha(p),blender=bpy.app.version_string,scene=s.name,
                mode=bpy.context.mode,units=s.unit_settings.system,scale=s.unit_settings.scale_length,
                initial_frame=s.frame_current,meshes=body(),initial_camera=s.camera.name if s.camera else None,
                layout=[dict(projection=a.spaces.active.region_3d.view_perspective,
                             distance_m=a.spaces.active.region_3d.view_distance,
                             focus_m=list(a.spaces.active.region_3d.view_location),
                             shading=a.spaces.active.shading.type)
                        for a in b.screens['Layout'].areas if a.type=='VIEW_3D'],
                render=s.render.engine,cameras=len(b.cameras),libraries=len(b.libraries))
    if source:
        assert s.camera is None and not b.cameras
    else:
        assert s.render.engine=='CYCLES' and s.camera.name=='DV.body_front'
        assert (s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage)==(1408,1408,100)
        assert (s.cycles.samples,s.cycles.seed)==(48,421)
        cams=json.loads((folder/'cameras.json').read_text())
        assert set(o.name for o in s.objects if o.type=='CAMERA')=={'DV.'+k for k in cams}
        assert len(cams)==80
        keys=set()
        hidden=0
        for k,rec in cams.items():
            o=s.objects['DV.'+k]
            assert o.data.type==rec['projection'] and o['dv_pixels']==rec['n']
            assert o['dv_frame']==str(rec['frames'])
            hidden+=int(o.hide_get())
            s.camera=o
            assert s.camera==o
            keys.update((k,frame) for frame in rec['frames'])
        with (folder/'renders.csv').open() as f:
            index=list(csv.DictReader(f))
        assert len(keys)==len(index)==90
        assert {(r['view'],int(r['frame'])) for r in index}==keys
        s.camera=s.objects['DV.body_front']
        report.update(hidden_camera_objects=hidden,camera_frame_pairs=len(keys),
                      lamps=sorted(o.name for o in s.objects if o.type=='LIGHT'),
                      samples=s.cycles.samples,seed=s.cycles.seed)
    for frame in (2,1):
        s.frame_set(frame)
        bpy.context.view_layer.update()
        assert body()==report['meshes'] and (source or s.camera.name=='DV.body_front')
    assert sha(p)==report['sha256']
    dump(out,report)


def main(out,reuse):
    import numpy as np
    from PIL import Image
    out.mkdir(exist_ok=True,parents=True)
    base=['blender','-b','--factory-startup','--disable-autoexec','-t','2']
    packet={'entry':'Direct .blend open with factory startup and auto-execution disabled, one process per file. Default frame 1 rendered separately without a Python script. No GUI events tested.',
            'opened':[],'rendered':[]}
    for pid in ('M01','F01'):
        for rel in ('source.blend','r09/study.blend'):
            p=ROOT/pid/rel
            dest=out/(pid+'-'+p.stem+'.json')
            subprocess.run([*base,str(p),'--python-exit-code','1','-P',str(Path(__file__).resolve()),'--',str(dest)],check=True)
            packet['opened'].append(json.loads(dest.read_text()))
        image=out/(pid+'-0001.png')
        if not reuse:
            assert not image.exists(),image
            subprocess.run([*base,str(p),'-o',str(out/(pid+'-####')),'-f','1'],check=True)
        fixed=p.parent/'renders/1-body_front.png'
        with (p.parent/'renders.csv').open() as f:
            r,=[d for d in csv.DictReader(f) if d['file']==fixed.name]
            assert r['png_sha256']==sha(fixed) and r['study_sha256']==sha(p)
        with Image.open(image) as a,Image.open(fixed) as b:
            assert a.size==b.size==(1408,1408) and a.mode==b.mode=='RGBA'
            raw=[np.array(im) for im in (a,b)]
            d=abs(raw[0].astype(np.int16)-raw[1].astype(np.int16))
            changed_info=sorted(k for k in a.info.keys()|b.info.keys() if a.info.get(k)!=b.info.get(k))
            record=dict(person=pid,file=str(fixed.relative_to(ROOT)),width=a.width,
                        different_metadata=changed_info,
                        stored_sha256=sha(fixed),direct_sha256=sha(image),
                        rgba_sha256=[hashlib.sha256(im.tobytes()).hexdigest() for im in raw],
                        changed_pixels=int(np.count_nonzero(d.max(axis=2))),
                        max_channel_delta=int(d.max()),max_alpha_delta=int(d[:,:,3].max()))
        packet['rendered'].append(record)
        print(pid,record['changed_pixels'],record['max_channel_delta'])
    dump(out/'open-files.json',packet)


if __name__=='__main__':
    if '--' in sys.argv:
        inspect_loaded(Path(sys.argv[-1]))
    else:
        import argparse
        cli=argparse.ArgumentParser(description=__doc__)
        cli.add_argument('folder',type=Path)
        cli.add_argument('--reuse',action='store_true',help='Read existing direct renders in folder')
        args=cli.parse_args()
        main(args.folder.resolve(),args.reuse)
