"""双方の実測点・実レンダーを照合。シーン変更と画像加工は行わない。"""
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

sys.dont_write_bytecode=True
BASE=Path(sys.argv[1]).resolve()
OUT=Path(sys.argv[2]).resolve()
sys.path.insert(0,str(BASE.parent/'shared'))
from optic import project

TAGS=('prior','fan')
FRONT=('regular-eyes','regular-art_head','saved-art_head','mirror-art_head')
ABS_X=(0.,4.,6.,8.,9.,10.4,12.,13.3,16.,19.,23.,29.,36.)


def writer(file,head,rows):
    with (OUT/file).open('w',encoding='utf-8',newline='') as f:
        c=csv.writer(f,lineterminator='\n')
        c.writerow(head)
        for row in rows:
            c.writerow(['' if v is None else (round(float(v),5) if isinstance(v,(float,np.floating)) else v)
                        for v in row])


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def verify():
    checks=load(OUT/'checks.json')
    assert checks['source_sha256']==digest(BASE/'source.blend')
    assert checks['camera_sha256']==digest(BASE/'r09/cameras.json')
    # cast_art は初出の第6稿のカメラ定義を読む。ファイル全体が第9稿と同一であること。
    assert checks['camera_sha256']==digest(BASE/'r06/cameras.json')
    assert checks['lamp_sha256']==digest(BASE.parent/'shared/lighting.py')
    assert checks['openings']['reference_sha256']==digest(BASE.parent/'parts/h02/r09/M01-sweep.csv')
    assert checks['identical_after_restore']
    assert checks['openings']['changed']==0
    assert all(c['changed']==0 and c['invalid_delta']==0 for c in checks['rays'].values())
    for case in TAGS:
        q=load(OUT/case/'dict.json')
        assert q['source_sha256']==checks['source_sha256']
        assert q['camera_sha256']==checks['camera_sha256']
        assert q['lamp_sha256']==checks['lamp_sha256']
        assert q['clay_sha256']==checks['neutral']['Clay']
        assert q['body_sha256']==checks['evaluated']['Standing']['prior' if case=='prior' else 'trial']
        if case=='prior':
            assert {'regular-art_head','saved-art_head'}.issubset(q['views'])
        for shot,v in q['views'].items():
            assert digest(OUT/case/v['target'])==v['sha256']
            assert digest(BASE/v['reference'])==v['reference_sha256']
            if case=='prior':
                with Image.open(OUT/case/v['target']) as a, Image.open(BASE/v['reference']) as b:
                    assert np.array_equal(np.asarray(a),np.asarray(b))
    assert len(q['views'])==11
    return q['views']


def geometry():
    with np.load(OUT/'prior/sections.npz') as a,np.load(OUT/'fan/sections.npz') as b:
        for k in ('x','z'):
            assert np.array_equal(a[k],b[k])
        xx,zz=a['x'],a['z']
        values=np.stack((a['values'],b['values']))
    assert np.all(np.diff(zz)==.5)
    rows=[]
    for i,x in enumerate(xx):
        if abs(x) not in ABS_X:
            continue
        for j in range(6,len(zz)-6):
            z=zz[j]
            p=values[:,i,j-6:j+7]
            # 眼窩の奥の面を通る可能性のある断面を除く。正面からの Body の第一交点。
            if (p[:,:,0]<125.).any() or (p[:,:,2]<=0.).any():
                continue
            y=p[:,6,0]
            up=np.degrees(np.arctan2(p[:,12,0]-y,3.))
            down=np.degrees(np.arctan2(y-p[:,0,0],3.))
            rows.append((x,z,y[0],y[1],y[1]-y[0],*((up+down)*.5),*(up-down)))
    writer('sections.csv',('x_mm','z_mm','Y09_mm','Yfan_mm','delta_mm','slope09_deg','slopeFan_deg',
                           'turn09_deg','turnFan_deg'),rows)
    return rows


def tone(images,rows):
    cams=load(BASE/'r09/cameras.json')
    # 第9稿／試作の双方で同じ X,Z 位置の最前面を各々投影する。上からの見通しは含まない。
    pts=np.asarray([r[:4] for r in rows if abs(r[0])<=13.3 and r[1]<=1707.])
    offsets=np.mgrid[-3:4,-3:4]
    results=[]
    for name in FRONT:
        record=images[name]
        inputs=(BASE/record['reference'],OUT/'fan'/record['target'])
        fields=[]
        for k,path in enumerate(inputs):
            with Image.open(path) as picture:
                L=np.asarray(picture.convert('L'))
            cam=cams[record['camera']]
            assert L.shape==(record['n'],)*2
            pos=project(cam,pts[:,[0,k+2,1]],record['n'])
            cx,cy=np.rint(pos).astype(int).T
            patches=L[cy[:,None,None]+offsets[0],cx[:,None,None]+offsets[1]]
            windows=np.lib.stride_tricks.sliding_window_view(patches,(5,5),axis=(1,2))
            med=np.median(windows,axis=(-2,-1)).astype(int)
            fields.extend((cx,cy,med[:,1,1],med.min((1,2)),med.max((1,2))))
        results.extend([(name,p[0],p[1],*v) for p,v in zip(pts,zip(*fields))])
    writer('tone.csv',('view','x_mm','z_mm','u09','v09','L09','min09','max09',
                       'uFan','vFan','Lfan','minFan','maxFan'),results)
    return results


def minima(samples):
    # 窓内の明度最小の位置。最上端・最下端と等値の複数候補も記録する。
    rows=[]
    for name in FRONT:
        for x in sorted({r[1] for r in samples}):
            domain=[r for r in samples if name==r[0] and r[1]==x and 1691.<=r[2]<=1699.]
            if not domain:
                continue
            for k,case in ((5,'prior'),(10,'fan')):
                low=min(r[k] for r in domain)
                zs=[r[2] for r in domain if r[k]==low]
                rows.append([name,case,x,min(zs),max(zs),low,len(zs),int(1691. in zs or 1699. in zs)])
    writer('minima.csv',('view','case','x_mm','zmin_mm','zmax_mm','L','ties','at_limit'),rows)


def shell():
    result={}
    with np.load(OUT/'prior/orbit-rays.npz') as a,np.load(OUT/'fan/orbit-rays.npz') as b:
        for side,sign in [('R',1.),('L',-1.)]:
            u,v=a[side],b[side]
            delta=(v[:,:,1]-v[:,:,5])-(u[:,:,1]-u[:,:,5])
            i,j=np.unravel_index(np.nanargmax(np.abs(delta)),delta.shape)
            result[side]=dict(x_mm=float(a['x'][j]*sign),z_mm=float(1691.+sign*.16-a['d'][i]),
                              cover09_mm=float(u[i,j,1]-u[i,j,5]),coverFan_mm=float(v[i,j,1]-v[i,j,5]),
                              difference_mm=float(delta[i,j]))
    (OUT/'cover.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')


if __name__=='__main__':
    images=verify()
    rows=geometry()
    measurements=tone(images,rows)
    minima(measurements)
    shell()
    print('reference hashes and controls passed, sections',len(rows),'projected L samples',len(measurements))
