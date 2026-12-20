"""BF7. Terminal cap geometry and sampled clearances, in posed millimetres."""
import csv,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from extended import frames,tree

def measure(src,out):
    with out.open('w',newline='') as fp:
        w=csv.writer(fp)
        w.writerow('rig profile frame cap_area_mm2 diameter_mm vertex_min_mm vertex_max_mm center_min_mm center_max_mm close_mm2'.split())
        for s in 'MF':
            for k,i,b,t,q,f,_ in frames(src/(s+'.sample')):
                ulna=tree(b,t[(t.min(1)>=208)&(t.max(1)<368)])
                tip=q[704:]
                cap=f[f.min(1)>=704]
                assert len(cap)==14 and len(tip)==16
                v=q[cap].astype('d')
                area=np.linalg.norm(np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]),axis=1)*5e5
                diameter=np.linalg.norm(tip[:,None]-tip,axis=2).max()*1000.
                def gaps(p):return np.array([ulna.find_nearest(x)[3]*1000. for x in p.tolist()])
                g=gaps(tip)
                h=gaps(v.mean(1))
                w.writerow([s,k,i,*[round(float(x),6) for x in (area.sum(),diameter,g.min(),g.max(),h.min(),h.max(),area[h<.1].sum())]])
if __name__=='__main__':measure(*map(Path,sys.argv[-2:]))
