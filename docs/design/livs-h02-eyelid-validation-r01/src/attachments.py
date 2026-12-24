"""Docking and revised hair checks on actual meshes. Contacts with the anchor rows are reported separately."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from intersections import *
from groom import SPEC
from finish import brow,lashes
from support import layers
from motion import state,path as trajectory
from examine import extract,manifest
from mathutils.bvhtree import BVHTree

def inside(topo,skin):
    selected=['Orbit','UpperPlate','Lift','Pad','LowerPlate']
    t={k:bv(*topo[k]) for k in selected}
    upper=topo['UpperPlate'][0]
    width=len(topo['Lift'][0])//26
    target=upper.reshape(2,-1,width,3)[:,-1].mean(0)
    anchor=topo['Lift'][0][:width]
    delta=norm(target-anchor).max()
    pairs=t['Lift'].overlap(t['UpperPlate'])
    root=sum(a<width-1 for a,b in pairs)
    bad=[(a,b) for a,b in pairs if a>=width-1]
    data=dict(dock_mm=dec(delta),lift_root_pairs=root,lift_loose_pairs=len(bad))
    for a,b in itertools.combinations(selected,2):
        if (a,b)!=('UpperPlate','Lift') and (a in ('Lift','Pad') or b in ('Lift','Pad')):
            data[a+'_'+b]=len(t[a].overlap(t[b]))
    for k in ('Lift','Pad'):
        faces=topo[k][1]
        data['self_'+k]=sum(1 for i,j in t[k].overlap(t[k]) if i<j and set(faces[i]).isdisjoint(faces[j]))
        data['skin_'+k]=len(skin.overlap(t[k]))
    return data

def summary(rows):
    for key in list(rows[0])[4:]:
        if key=='skin': continue
        vals=[r[key] for r in rows]
        print(key,min(vals),max(vals),flush=True)

def trial(dest):
    rows=[]
    for p in SUBJECTS:
        for rec in ('base','mono'):
            for frame in (1,12,14,37,63):
                b,y,theta=state(p,frame)
                v,ix,eyes=pair(p,rec,blink=b,pitch=theta)
                tree=bv(v,chart_faces(ix))
                for ring,(s,e) in zip(ix,eyes.items()):
                    supports=layers(e,v[ring],anterior=True)
                    h={'Brow':brow(e,tree,SPEC[p])[0],'Lashes':lashes(e,v[ring],SPEC[p])}
                    a=inside(supports,tree)
                    m=strands(h,tree,e)
                    rows.append(dict(subject=p,case=rec,frame=frame,side=s,**a,**m))
                writecsv(dest,rows)
                print('POSE',p,rec,frame,flush=True)
    summary(rows)

if __name__=='__main__':
    trial(Path(sys.argv[sys.argv.index('--')+1]))
