"""第8稿そのものの眉の濃度の有無、および独立した中間支持面1案を比較する。"""
from pathlib import Path
import json
import sys
import numpy as np
import bpy

sys.dont_write_bytecode=True
base08,base07,out,rays,design=sys.argv[sys.argv.index('--')+1:]
base08=Path(base08).resolve()
base07=Path(base07).resolve()
root=Path(out).resolve()/design
root.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(base08),str(base08/'support-study-r08'),str(base07.parent/'shared'),
              str(base07/'brow-study-r06'),str(base07/'orbit-study-r07')]
import probe_taper
import support_views as views
import surface_check as audit
from forms import ease,B
from brow_release import read
from brow_control import digest
from head_planes import surface
import portrait

def no_brow(s,meta):
    materials={n:[m.name for m in s.objects[n].data.materials] for n in ('Body','Eye.R','Eye.L')}
    assert materials['Body']==['Neutral clay']
    assert materials['Eye.R']==materials['Eye.L'] and len(set(materials['Eye.R']))>1
    meta['tone_materials']=materials
    # 測定用対照。上まぶた等の濃度は保ち、眉の属性成分だけ無効にする。
    b=s.objects['Body'].data
    a=b.attributes['Clay'].data
    old=read(a,'value',1).reshape(-1)
    x,y,z=read(b.vertices).astype('f8').T*1000.
    idx=np.flatnonzero((z>1697.999)&(z<1721.)&(y>95.)&(abs(x)<71.))
    sx,h=x[idx],z[idx]
    dist=portrait.eyebrow(sx,h,np.sign(sx))
    shade=.368*ease(dist,.36,-.55)
    aperture=portrait.orbital(sx,h,np.sign(sx))[2]
    rim=.12*ease(aperture,.87,.1)*ease(h,1685.,1695.)*((h<1701.)&(abs(sx)<58.)&(y[idx]>122.))
    base=.44-rim
    modeled=base-shade
    # 原本の FLOAT 値に実際に反映されている頂点のみ採る。
    take=(np.abs(modeled-old[idx])<.0002)&(shade>1.e-7)
    touched=idx[take]
    temp=old.copy()
    temp[touched]=base[take]
    summary=dict(touched=int(len(touched)),original=digest(old),adjusted=digest(temp),
                 highest_reconstruction_error=float(abs(modeled[take]-old[touched]).max()),
                 unassigned_dark=int(np.sum((~take)&(old[idx]<.309))),
                 min_absx=float(abs(x[touched]).min()),min_z=float(z[touched].min()))
    print('BROW UNDER TEST',summary,flush=True)
    assert summary['unassigned_dark']==0
    a.foreach_set('value',temp)
    b.update()
    s.objects['Body'].update_tag(refresh={'DATA'})
    bpy.context.view_layer.update()
    meta['without_eyebrow_tone']=summary
    views.STUDY.update(noTone=views.STUDY['art'],noTone35=views.STUDY['right'])
    views.photograph(base07,s,root,['noTone','noTone35'],meta)
    a.foreach_set('value',old)
    b.update()
    assert digest(read(a,'value',1))==summary['original']

def main():
    check=base08/'source.blend'
    original=json.loads((base08/'support-study-r08'/'joined.json').read_text())['current_sha256']
    views.check(check,original)
    views.check(base07/'r07'/'cameras.json',views.CAMERA)
    views.check(base07.parent/'shared'/'lighting.py',views.LAMP)
    if (root/'diagnostic.json').exists() and (root/'views.json').exists() and design=='HI':
        # 同一試案の眉の対照だけを再計算する場合
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        from support_mid import apply
        bpy.ops.wm.open_mainfile(filepath=str(check),load_ui=False,use_scripts=False)
        s=bpy.context.scene
        s.frame_set(1)
        m=s.objects['Body'].data
        logs=json.loads((root/'diagnostic.json').read_text())
        for key in m.shape_keys.key_blocks:
            expected=logs['keys'][key.name]
            tmp=read(key.data,expected=expected['before'])
            shape=apply(None,tmp)
            assert digest(shape)==expected['after']
            key.data.foreach_set('co',shape.ravel())
            if key.name=='Standing':
                m.vertices.foreach_set('co',shape.ravel())
        m.update()
        m.shape_keys.update_tag()
        s.objects['Body'].update_tag(refresh={'DATA'})
        frame=audit.frame(s,1)
        assert digest(read(frame['Body'].data.vertices))==logs['geometry']['Standing']['evaluated']
        meta=json.loads((root/'views.json').read_text())
        no_brow(s,meta)
    elif design=='R08':
        bpy.ops.wm.open_mainfile(filepath=str(check),load_ui=False,use_scripts=False)
        s=bpy.context.scene
        assert s['revision']=='DV01-M01-08'
        s.frame_set(1)
        meta=dict(design=design,input_sha256=original,views={})
        no_brow(s,meta)
        views.photograph(base07,s,root,['art','right','front','mirror','left','under','side','orbit','jaw','clay'],meta)
    elif design=='HI':
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        from support_mid import apply
        probe_taper.probe(base07,out,rays,design,apply,
                     ['art','front','mirror','left','under','side','orbit','jaw','clay','right'])
        s=bpy.context.scene
        meta=json.loads((root/'views.json').read_text())
        meta['input_sha256']=original
        no_brow(s,meta)
    else:
        raise ValueError(design)
    views.check(check,original)

main()
