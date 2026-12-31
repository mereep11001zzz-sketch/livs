"""Exploratory diagnosis after the locked geometric score missed a localized deformation.
This diagnostic never changes the locked score or threshold.
"""
from pathlib import Path as P
import sys
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import uniform_filter1d
from geometry import BASE,load_mesh,table,cut,differential
from ambiguity import alter
from test_geometry import negatives

def moving_distance(ref,test):
    records=[]
    for which,(source,dest) in enumerate(((ref,test),(test,ref))):
        xy=differential(source)[0]
        other=differential(dest)[0]
        ds=np.linalg.norm(xy-np.roll(xy,1,axis=0),axis=1).mean()
        width=max(3,2*int(round(2.5/ds))+1)
        if width>len(xy):
            raise ValueError('insufficient perimeter')
        distance=cKDTree(other).query(xy)[0]
        rms=np.sqrt(np.maximum(0,uniform_filter1d(distance**2,width,mode='wrap')))
        i=int(np.argmax(rms))
        records.append({'surface':['reference','test'][which],
             'x_mm':float(xy[i,0]),'y_mm':float(xy[i,1]),'span_mm':float(width*ds),
             'peak_rms_mm':float(rms[i]),'nearest_max_mm':float(distance.max())})
    return max(records,key=lambda r:r['peak_rms_mm'])

def profile(ref,mesh):
    lines=[]
    for z in np.arange(4.37,139,3):
        try:
            a,_=cut(*ref,z)
            b,_=cut(*mesh,z)
            lines.append({'z_mm':round(float(z),3),**moving_distance(a,b)})
        except ValueError:
            continue
    if not lines:
        raise ValueError('no comparable sections')
    return lines

def check(dest):
    dest.mkdir(parents=True,exist_ok=False)
    truth=load_mesh(BASE/'judge/form/truth/mesh.json')
    v,f=truth
    cases=[('same_surface',v,f),('diagonal',alter(v),f),('interior',alter(v,True),f)]
    cases.extend(negatives(*truth))
    result=[]
    for name,v1,f1 in cases:
        detail=profile(truth,(v1,f1))
        peak=max(detail,key=lambda row:row['peak_rms_mm'])
        table(dest/f'{name}.csv',detail)
        result.append({'condition':name,'tested_levels':len(detail),'omitted_levels':45-len(detail),**peak})
        print(name,len(detail),round(peak['peak_rms_mm'],4),'mm at',peak['z_mm'],flush=True)
    table(dest/'peak.csv',result)

if __name__=='__main__':
    check(P(sys.argv[1]))
