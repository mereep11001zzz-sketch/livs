"""TM5. Distances of the same changed guide ends on two captured Win64 runs."""
from pathlib import Path
import csv,hashlib,sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'drape'))
from live import read,groom,tree

before,after,csv_path=map(Path,sys.argv[sys.argv.index('--')+1:])
def ribbons(folder,tag):
    v,_,ds,*_=groom(folder/(tag+'2.hair'))
    count=720 if tag[1]=='0' else 416
    def tips(p):
        return p.reshape(count,-1,2,3)[:,-1,:,:].mean(axis=1)
    return np.stack([tips(p) for p in [v]+ds])
with csv_path.open('w',newline='') as fp:
    out=csv.writer(fp)
    out.writerow('rig profile step video_frame count old_min old_p10 old_median old_p90 new_min new_p10 new_median new_p90 skin_sha256'.split())
    for tag in ('M0','F0','M1','F1'):
        old,new=[ribbons(d,tag) for d in [before,after]]
        selected=np.any(old[0]!=new[0],axis=1)
        assert selected.sum()==(104 if tag[1]=='0' else 52)
        for profile in range(8):
            name=f'{tag}_{profile}.skin'
            # Identical skin and pose bytes allow one tree for both versions.
            assert (before/name).read_bytes()==(after/name).read_bytes()
            with (after/name).open('rb') as f:
                tri=read(f,'i').tolist()
                for step in range(72):
                    m=read(f,n=1).ravel()
                    b=read(f)
                    assert m[0]==step
                    surface=tree(b,tri)
                    frame=(int(tag[1])*8+profile)*72+step
                    row=[tag,profile,step,frame,int(selected.sum())]
                    for curves in (old,new):
                        tips=curves[0,selected].copy()
                        for delta,w in zip(curves[1:],m[17:],strict=True):
                            tips+=w*delta[selected]
                        world=tips@m[5:14].reshape(3,3)+m[14:17]
                        mm=[surface.find_nearest(q)[3]*1000. for q in world.tolist()]
                        row.extend(np.percentile(mm,[0,10,50,90]).round(4))
                    out.writerow(row+[hashlib.sha256(b.tobytes()).hexdigest()])
                assert not f.read(1)
            fp.flush()
        print(tag,'OK',flush=True)
