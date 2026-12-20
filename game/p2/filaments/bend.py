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

def capture(folder,sex,low,style,old):
    guides = list(ids(old,low))
    with (Path(folder)/f'{sex}{low}{style}.hair').open('rb') as f:
        f.seek(int.from_bytes(f.read(4),'little'),1)
        points = np.frombuffer(f.read(int.from_bytes(f.read(4),'little')),'<f').reshape(len(guides),-1,2,3)
    return dict(zip(guides,points.mean(axis=2)))

w = csv.writer(sys.stdout,lineterminator='\n')
w.writerow('style,lod,build,guides,sections,triangles,median_deg,p95_deg,max_deg'.split(','))
for style in (1,2,3):
    for low in (0,1):
        samples = [[],[]]
        for sex in 'MF':
            pair = [capture(d,sex,low,style,k==0) for k,d in enumerate(sys.argv[1:3])]
            common = sorted(set(pair[0])&set(pair[1])&set(range(184,720)))
            for k,lines in enumerate(pair):
                samples[k].extend(lines[i] for i in common)
        for k,group in enumerate(samples):
            diff = np.diff(np.array(group,dtype=np.float64),axis=1)
            norm = np.linalg.norm(diff,axis=2,keepdims=True)
            assert norm.min()>1e-9
            unit = diff/norm
            a = np.degrees(np.arccos(np.clip((unit[:,1:]*unit[:,:-1]).sum(axis=2),-1,1)))
            if '--locate' in sys.argv:
                q,j=np.unravel_index(a.argmax(),a.shape)
                print(style,42+k,low,'MF'[q//len(common)],common[q%len(common)],j+1,round(a.max(),3),
                      *np.round(norm[q,j:j+2,0]*1000,3),file=sys.stderr,sep=',')
            w.writerow([style,low,42+k,len(group),diff.shape[1],len(list(ids(k==0,low)))*2*diff.shape[1],
                        *np.percentile(a,[50,95,100]).round(3)])
