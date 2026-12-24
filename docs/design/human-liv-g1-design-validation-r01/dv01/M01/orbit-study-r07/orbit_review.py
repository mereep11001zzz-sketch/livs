"""実測の検算。比較用の画像、端点、差分、体表の判定を同じ版に結び付ける。"""
from hashlib import sha256
from pathlib import Path
import json
import sys
import numpy as np
from PIL import Image

from orbit_rays import BASE
from orbit_sections import band_summary,read
from orbit_lightness import scan


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def run(root):
    root=Path(root)
    zero=read(root/'R06')
    with np.load(root/'R06'/'art-hit.npz',allow_pickle=False) as ref:
        aperture={k:ref[k] for k in ('R','L')}
    manifest={'base_sha256':BASE,'scope':'local trial only','records':{}}
    camera=None
    for design in ('R06','A','B','C','D'):
        src=root/design
        item=json.loads((src/'images.json').read_text())
        views=item.pop('views')
        settings={}
        assert item['base']==BASE and item['version']==design
        shape=json.loads((src/'shape.json').read_text())
        assert all(item[key]==value for key,value in shape.items())
        assert digest(src/'orbit-rays.npz')==item['grid_sha256']
        assert item['standing']==shape['standing']
        if design!='R06':
            with np.load(src/'patch.npz',allow_pickle=False) as q:
                assert np.array_equal(q['old_m'][:,::2],q['new_m'][:,::2])
                assert len(q['id'])==item['change']['vertices']
                assert np.all(np.diff(q['id'])>0)
                assert np.all(q['old_m'][:,1]!=q['new_m'][:,1])
        for name,view in views.items():
            assert view['sha256']==digest(src/(name+'.png'))
            settings[name]={k:v for k,v in view.items() if k not in ('sha256','idat_sha256')}
        if camera is None:
            camera=settings
        assert all(camera[name]==v for name,v in settings.items())
        assert set(settings)==set(('art','front','cross','mirror') if design=='A' else camera)
        shades=json.loads((src/'lightness.json').read_text())
        assert shades['sha256']==digest(src/'art.png')
        assert all(scan(src/'art.png',False,i)==shades['offset_'+str(i)] for i in (0,-1,1))
        props=json.loads((src/'sections.json').read_text())
        checked=json.loads((src/'audit.json').read_text())
        assert checked['code']==design and checked['base']==BASE
        grid=read(src)
        if design!='R06':
            assert checked['local']['non_adjacent_BVH_pairs']==0
            assert checked['local']['reoriented_over90']==0
        with np.load(src/'art-hit.npz',allow_pickle=False) as data:
            for key in ('R','L'):
                assert props[key]==band_summary(grid['d'],grid['x'],grid[key],zero[key])
                g=data[key]
                assert np.array_equal(g[:,:,0],aperture[key][:,:,0])
                m=checked['aperture'][key]
                assert m['mask_sha256']==sha256(g[:,:,0].astype('i4').tobytes()).hexdigest()
                assert m['body_first_polygon_changed']==np.count_nonzero(g[:,:,1]!=aperture[key][:,:,1])
                assert m['changed_eye_body_or_material']==0
        # QA が指摘した帯の局所在否を、正面の同じ列の濃淡で再確認。
        with Image.open(src/'front.png') as img:
            L=np.asarray(img.convert('L'))
        record={'front_median_8bit_at_y140_145_150_155':[int(np.median(L[j-1:j+2,222:241])) for j in (140,145,150,155)],
                'views':list(views),'files':{p.name:digest(p) for p in sorted(src.iterdir()) if p.is_file()}}
        manifest['records'][design]=record
        print(design,record['front_median_8bit_at_y140_145_150_155'],len(views),'views')
    (root/'review.json').write_text(json.dumps(manifest,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':
    run(*sys.argv[1:])
