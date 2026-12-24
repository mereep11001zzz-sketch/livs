"""明度差を見る補助指標。位置の読取だけを用途とし、画像から形状を推定しない。"""
from hashlib import sha256
import json
from pathlib import Path
import sys

from PIL import Image
import numpy as np


CROP='ac5ea22f6439dd2f577015bf0ca0df8fc33fc7d878573e1e1379d4d8941e92ec'


def scan(file,source=False,offset=0.):
    # sRGB から相対輝度を得て L* に変換。画像と同じく左上原点。
    raw=np.asarray(Image.open(file).convert('RGB'),dtype=float)/255.
    d=6./29.
    linear=np.where(raw<.04045,raw/12.92,((raw+.055)/1.055)**2.4)
    y=linear@np.array([.2126,.7152,.0722])
    L=116.*np.where(y>d**3,np.cbrt(y),y/(3*d*d)+4./29.)-16.
    h,w=L.shape
    u,v=np.arange(w)+.5,np.arange(h)+.5
    if not source:
        if w!=h or w not in (624,1000):
            raise ValueError('Unexpected art camera')
        u=(u/w-.5)*400.+147.
        v=(v/h-.5)*400.+159.
    rows=np.arange(165,188)
    result={}
    for x in (93.,106.,118.,176.,188.,201.):
        # 画素中央が幅 7 px の窓に入る列の平均。右端は含めない。
        column=(u>=x+offset-3.5)&(u<x+offset+3.5)
        trace=np.interp(rows,v,L[:,column].mean(axis=1))
        k=(rows>=169)&(rows<=177)
        def mean(a,b):
            return np.mean(trace[(rows>=a)&(rows<=b)])
        result[str(int(x))]={
            'columns':int(column.sum()),'min_row_169_177':int(rows[k][np.argmin(trace[k])]),
            'early_minus_late_Lstar':round(float(mean(169,171)-mean(174,176)),3),
            'cheek_minus_late_Lstar':round(float(mean(180,184)-mean(174,176)),3),
            'Lstar_165_to_187':trace.round(3).tolist()}
    return result


def main(crop,folder,*versions):
    crop=Path(crop).resolve()
    root=Path(folder).resolve()
    if sha256(crop.read_bytes()).hexdigest()!=CROP:
        raise ValueError('Unexpected face crop')
    for name in ['adopted',*versions]:
        f=crop if name=='adopted' else root/name/'art.png'
        report={'sha256':sha256(f.read_bytes()).hexdigest()}
        for dx in (0,-1,1):
            report['offset_'+str(dx)]=scan(f,name=='adopted',dx)
        out=root/'adopted.json' if name=='adopted' else root/name/'lightness.json'
        out.write_text(json.dumps(report,indent=2)+'\n')
        print(name,[(x,r['min_row_169_177'],r['early_minus_late_Lstar'],r['cheek_minus_late_Lstar']) for x,r in report['offset_0'].items()])


if __name__=='__main__':
    main(*sys.argv[1:])
