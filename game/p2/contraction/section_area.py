"""BF11. Compare closed muscle sections against the supporting envelope in the same arm."""
import csv,json,sys
from pathlib import Path
import numpy as np
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import contraction as c
def area(mesh,org,normal):
    # Integrate oriented edges, no convexification and no raster estimate.
    p=mesh-org
    h=p@normal
    use=(h.min(1)<=0)&(h.max(1)>0)
    h,p=h[use],p[use]
    ends=np.zeros((len(h),2,3))
    for i,j in [(0,1),(1,2),(2,0)]:
        mask=(h[:,i]>0)!=(h[:,j]>0)
        x,y=h[mask,i],h[mask,j]
        a,b=p[mask,i],p[mask,j]
        ends[mask,(x>0).astype(int)]=a+(b-a)*(x/(x-y))[:,None]
    return abs(np.cross(ends[:,0],ends[:,1]).sum(0)@normal)*.5

def sample(w,version,sex):
    arm=bpy.data.objects['Drive.'+sex]
    fields=json.loads(arm['arm_paths'])
    a,axis,unit,front,_=c.frame(sex)
    parts={}
    for key in ['Structure','Muscle','Support']:
        o=bpy.data.objects[key+sex]
        o.data.calc_loop_triangles()
        bed=o.data.shape_keys.key_blocks.get('FlexorBed')
        x=c.points(bed.data if bed else o.data.vertices)
        t=np.array([p.vertices[:] for p in o.data.loop_triangles])
        for name,side,zone,start,stop in fields[key]:
            if side!='L' or zone!=0:continue
            mesh=t[(t.min(1)>=start)&(t.max(1)<stop)]
            parts[name if key!='Support' else 'Support']=x[mesh]
    for step in range(30,91,2):
        vals={k:area(p,a+axis*step/100,unit) for k,p in parts.items()}
        bra=vals['Brachialis']+vals['BrachialisDeep']
        bic=vals['BicepsLong']+vals['BicepsShort']
        w.writerow([version,sex,step,*[round(x,4) for x in (bra,bic,vals['Humerus'],vals['Support'],sum(x for k,x in vals.items() if k not in ['Support','Humerus']))]])
if __name__=='__main__':
    new,dst=map(Path,sys.argv[-2:])
    with dst.open('w',newline='') as fp:
        w=csv.writer(fp)
        w.writerow('build rig percent brachialis_mm2 biceps_mm2 humerus_mm2 support_mm2 muscle_sum_mm2'.split())
        for s in 'MF':sample(w,'56c' if '--allocation' in sys.argv else '55d',s)
        bpy.ops.wm.open_mainfile(filepath=str(new.resolve()),load_ui=False,use_scripts=False)
        for s in 'MF':sample(w,'57b' if '--allocation' in sys.argv else '56c',s)
