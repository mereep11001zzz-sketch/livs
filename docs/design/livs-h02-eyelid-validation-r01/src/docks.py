"""Which segments actually intersect skin, orbit or other supports in the saved files?"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from intersections import *
from recheck import PHASES

def run(root,output):
    rows=[]
    for folder,count in {**PHASES,'paired':4}.items():
        files=sorted((root/folder).glob('*.blend'))
        assert len(files)==count
        for filename in files:
            sc=load_source(filename.resolve())
            p=sc['subject']
            rec=json.loads(sc['input'])
            _,ids,eyes=pair(p,rec)
            bpy.data.collections['H02.L2 | reveal for dissection'].hide_viewport=False
            for t in ([1,12,14,37,63] if sc['motion'] else [1]):
                sc.frame_set(t)
                dg=bpy.context.evaluated_depsgraph_get()
                def geometry(name):
                    return mesh_data(sc.objects[name].evaluated_get(dg))
                surface=geometry('H02.Surface')
                face=bv(*surface)
                for side,ix in zip(SIDES,ids):
                    geo={tag:geometry(f'{tag}.{side}') for tag in [*SWATCH,'Globe']}
                    trees={tag:bv(*geom) for tag,geom in geo.items()}
                    for key,i,j in [('Medial',0,56),('Lateral',FINE//2,0)]:
                        pts,fs=geo[key]
                        tube=trees[key]
                        assert len(fs)==18*8 and len(pts)==19*8
                        rings=pts.reshape(19,8,3).mean(axis=1)
                        rim=dec(norm(rings[0]-surface[0][ix[2,i]]))
                        orbit=dec(norm(rings[-1]-geo['Orbit'][0][j]))
                        skin_ids=[a//8 for a,b in tube.overlap(face)]
                        bone_ids=[a//8 for a,b in tube.overlap(trees['Orbit'])]
                        wrong=sum(v!=0 for v in skin_ids)+sum(v!=17 for v in bone_ids)
                        others=sum(len(tube.overlap(tree)) for tag,tree in trees.items() if tag not in (key,'Orbit'))
                        self_count=sum(1 for a,b in tube.overlap(tube) if a<b and set(fs[a]).isdisjoint(fs[b]))
                        review=wrong or others or self_count or max(rim,orbit)>.001
                        rows.append(dict(group=folder,file=filename.name,frame=t,side=side,anchor=key,
                            rim_error_mm=rim,socket_error_mm=orbit,arc_mm=dec(norm(np.diff(rings,axis=0)).sum()),
                            rim_pairs=len(skin_ids),socket_pairs=len(bone_ids),
                            at_skin=' '.join(map(str,sorted(set(skin_ids)))),at_orbit=' '.join(map(str,sorted(set(bone_ids)))),
                            outside_root=wrong,other_pairs=others,self_pairs=self_count,review=int(bool(review))))
        print('DOCK',folder,len(rows),'to review',sum(r['review'] for r in rows),flush=True)
    writecsv(output,rows)
    print('DISTRIBUTION',*(sorted(set(r[k] for r in rows)) for k in ('at_skin','at_orbit')))
    print('TOTAL',len(rows),'review',sum(r['review'] for r in rows),'non-end pairs',sum(r['outside_root'] for r in rows))

if __name__=='__main__':
    run(*map(Path,sys.argv[sys.argv.index('--')+1:]))
