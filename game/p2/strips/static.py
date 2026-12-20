"""Report angular changes of the same guide IDs, using actual exported ribbons."""
import sys
import csv
from pathlib import Path
import numpy as np

def ids(old,low):
    for i in range(720):
        if low and i>=112:
            if i<184:
                if (i-112)%(3 if old else 2)!=1: continue
            else:
                family,slot = divmod(i-184,8)
                if old and slot not in (1,6) and (slot!=4 or family%3==0): continue
                if not old and slot not in (1,3,4,6): continue
        yield i


def arrays(folder,sex,low,style):
    with (Path(folder)/f'{sex}{low}{style}.hair').open('rb') as f:
        t=np.frombuffer(f.read(int.from_bytes(f.read(4),'little')),'<i').reshape(-1,3)
        q=np.frombuffer(f.read(int.from_bytes(f.read(4),'little')),'<f').astype(np.float64).reshape(-1,3)
    v=q.reshape(416 if low else 720,-1,2,3)
    pos=q[t]
    n=np.cross(pos[:,1]-pos[:,0],pos[:,2]-pos[:,0])
    n/=np.linalg.norm(n,axis=1,keepdims=True)
    n=n.reshape(len(v),-1,3)
    return v,np.degrees(np.arccos(np.clip((n[:,1:]*n[:,:-1]).sum(axis=2),-1,1)))

w=csv.writer(sys.stdout,lineterminator='\n')
w.writerow("style,lod,sex,pass,max_angle,p95_angle,shortest_mm,max_shift_mm,folds_over_90,max_dihedral".split(','))
for style in (1,2,3):
 for low in (0,1):
    for sex in 'MF':
        for k,folder in enumerate(sys.argv[1:]):
            v,n=arrays(folder,sex,low,style)
            path=v.mean(axis=2)
            if k==0:base=path
            assert np.allclose(base[:,[0,1,-1]],path[:,[0,1,-1]],atol=1e-6)
            diff=np.diff(path,axis=1)
            norm=np.linalg.norm(diff,axis=2,keepdims=True)
            unit=diff/norm
            a=np.degrees(np.arccos(np.clip((unit[:,1:]*unit[:,:-1]).sum(axis=2),-1,1)))
            w.writerow([style,low,sex,k,*np.round([a.max(),np.percentile(a,95),norm.min()*1000,np.linalg.norm(path-base,axis=2).max()*1000],4),int((n>90).sum()),round(n.max(),3)])
