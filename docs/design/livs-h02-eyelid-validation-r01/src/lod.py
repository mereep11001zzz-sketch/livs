"""Distinguish correspondence error from distance to the coarser triangle surface."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit import *
from motion import state
from finish import attr_skin

def calculate():
    rows=[]
    for p in SUBJECTS:
        for rec in ('base','mix','mono'):
            for frame in (1,12,14,37,63):
                b,_,pitch=state(p,frame)
                q,iq,eq=pair(p,rec,QUICK,b,pitch)
                h,ih,eh=pair(p,rec,FINE,b,pitch)
                tq,f=build_tree(q,iq)
                report=contact(q,iq,eq,b==1,tq,f)
                paint=attr_skin(h,ih,eh)[ih][:,:,::2]-attr_skin(q,iq,eq)[iq]
                a=q[iq].astype(float)
                high=h[ih].astype(float)
                d=norm(high[:,:,1::2]-(a+np.roll(a,-1,2))*.5)
                k,j,l=np.unravel_index(d.argmax(),d.shape)
                sample=high[:,:,1::2].reshape(-1,3)
                distance=np.fromiter((tq.find_nearest(pt)[-1] for pt in sample),dtype=float).reshape(d.shape)
                key=high[k,j,l*2+1]
                rows.append(dict(subject=p,case=rec,frame=frame,blink=dec(b),pitch=dec(pitch),
                    surface_high=len(h),surface_quick=len(q),min_globe_mm=report['min_globe_mm'],
                    preview_contact=report['valid_contact'],max_RGB_linear_same_id=dec(np.max(abs(paint))),
                    same_vertex_mm=dec(norm(high[:,:,::2]-a).max()),
                    margin_chord_err_mm=dec(d[:,0].max()),param_max_mm=dec(d.max()),param_p99_mm=dec(np.percentile(d,99)),
                    worst_chord_ring=j,worst_x=dec(key[0]),worst_y=dec(key[1]),worst_z=dec(key[2]),
                    nearest_max_mm=dec(distance.max()),nearest_p99_mm=dec(np.percentile(distance,99)),
                    orbital_nearest_mm=dec(distance[:,:band(45)].max())))
        print('LOD',p,'cases',len(rows),'max distance',max(x['nearest_max_mm'] for x in rows),flush=True)
    return rows

if __name__=='__main__':
    writecsv(Path(sys.argv[sys.argv.index('--')+1]),calculate())
