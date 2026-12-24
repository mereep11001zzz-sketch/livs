"""鼻尖・唇・顎の実断面で1 mm進むごとの前進量を比較する。"""
import csv
from pathlib import Path
import sys
import numpy as np


def series(shapes,out):
    out.mkdir(parents=True,exist_ok=True)
    rows=[]
    for key in ('HD','HG','HH'):
        folder=Path(__file__).resolve().parent/key if key=='HD' else shapes/key
        with np.load(folder/'face-cuts.npz') as data:
            for side in ('R','L'):
                for x in (0,6,9,12,16,19,23,29,36):
                    points=data[side+'_face'+str(x)]
                    for i,(z,y,polygon) in enumerate(points[:-2]):
                        if not (1570.<=z<=1616. or 1636.<=z<=1668.):
                            continue
                        dz=points[i+2,0]-z
                        shift=points[i+2,1]-y
                        assert abs(dz-1.)<1.e-5
                        rows.append(dict(trial=key,side=side,abs_x_mm=x,z_mm=round(z,3),
                                         front_y_mm=round(y,6),dy_next_mm=round(shift,6),
                                         section_slope_deg=round(np.degrees(np.arctan2(shift,dz)),6),
                                         polygon=int(polygon)))
    with (out/'profile.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


if __name__=='__main__':
    series(*map(Path,sys.argv[1:3]))
