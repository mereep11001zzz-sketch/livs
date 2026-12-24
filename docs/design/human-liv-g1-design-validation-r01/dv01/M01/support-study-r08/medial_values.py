"""試写の生画素の中央値と投影点。保存画像は読み取りだけ。"""
import csv
import json
from pathlib import Path
import sys

from PIL import Image
import numpy as np


def sample(frame,a,b,w,h):
    x,y=round(a),round(b)
    if x<w or y<h or x>=frame.shape[1]-w or y>=frame.shape[0]-h:
        return None
    return int(np.median(frame[y-h:y+h+1,x-w:x+w+1]))


def shade(folder,key):
    with Image.open(folder/(key+'.png')) as png:
        return np.asarray(png.convert('L'))


def save(path,rows):
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def measure(root,out):
    out.mkdir(exist_ok=True,parents=True)
    visible=[]
    profile=[]
    signed=[]
    for key in ('R07','HD','HE','HF'):
        d=root/key
        rows=json.loads((d/'visibility.json').read_text())
        local=('frontal','reflectedL','turnedL','turnedR','art','left','orbit','mirror')
        for camera in local:
            img=d if (d/(camera+'.png')).exists() else Path(__file__).parent/key
            frame=shade(img,camera)
            for side,points in rows.items():
                for j,r in enumerate(points):
                    hit=r['condition'][camera]
                    u,v=hit['pixel']
                    lum=sample(frame,u,v,2,1) if hit['same_surface'] else None
                    x,y,z=r['xyz_mm']
                    offset=hit['hit_diff_mm']
                    visible.append(dict(design=key,camera=camera,side=side,relative_z=(j-16)*.25,
                        x=round(x,5),y=round(y,5),z=round(z,5),target_polygon=r['polygon'],
                        pixel_x=round(u,4),pixel_y=round(v,4),visible=int(hit['same_surface']),
                        first_polygon=hit['polygon'],distance_mm=round(offset,6) if offset is not None else None,
                        median5x3=lum))
        # 寄りで見えた短い横の陰を定点観測。正面の下部も同時に検査。
        for camera,x,y in [('turnedR',294,299),('reflectedL',277,301),('frontal',403,396)]:
            frame=shade(d,camera)
            for delta in range(-20,21):
                profile.append(dict(design=key,camera=camera,x=x,y=y+delta,row_offset=delta,
                                    median13x5=sample(frame,x,y+delta,6,2)))
        face=d/'face-cuts.npz'
        if not face.exists():
            face=Path(__file__).parent/key/'face-cuts.npz'
        with np.load(face) as rec:
            for side in ('R','L'):
                t,y=rec[side+'_face12'][:,:2].T
                slope=np.degrees(np.arctan2(y[6:]-y[:-6],t[6:]-t[:-6]))
                for z,a,b in zip(t[6:-6],slope[:-6],slope[6:]):
                    if 1674.<=z<=1696.:
                        signed.append(dict(design=key,side=side,z=z,earlier_deg=round(a,6),
                                           later_deg=round(b,6),signed_turn_deg=round(b-a,6)))
    save(out/'visibility.csv',visible)
    save(out/'shadow.csv',profile)
    save(out/'turn.csv',signed)


if __name__=='__main__':
    measure(*map(Path,sys.argv[1:3]))
