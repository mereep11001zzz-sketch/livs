"""D10. Analytic quick mesh versus full angular density through the same render pipeline."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from studio import *
from examine import extract,aim_report
from sweep import lod_error
from edit import token

def compare(folder,source):
    folder.mkdir(exist_ok=True,parents=True)
    stats=[]
    for p in SUBJECTS:
        for tag in ('base','mono','mix'):
            name=p+'-'+tag
            seq=(1,14,37)
            high=load_source(source/(name+'.blend'))
            ids=pair(p,tag)[1]
            frozen={}
            def key(sc):
                items={nm:np.asarray(sc.objects[nm].matrix_world).tolist() for nm in
                       ('H02.front','H02.oblique','Key','Bounce','Crown','Catch','Globe.L','Globe.R')}
                return token([items,sc.cycles.seed,sc.view_settings.view_transform,sc.view_settings.look])
            for k in seq:
                high.frame_set(k)
                dg=bpy.context.evaluated_depsgraph_get()
                points=extract(high.objects['H02.Surface'].evaluated_get(dg))
                frozen[k]=(points[ids].astype(float),key(high))
            if tag=='mix':
                capture(high,folder/(name+'-fine-oblique.png'),'oblique',(560,264),12)
            start=time.perf_counter()
            sc,actors=rig(p,tag,moving=True,n=QUICK)
            gen=dec(time.perf_counter()-start)
            _,ii,ee=pair(p,tag,n=QUICK)
            for k in seq:
                start=time.perf_counter()
                sc.frame_set(k)
                dg=bpy.context.evaluated_depsgraph_get()
                v=extract(actors['H02.Surface'].evaluated_get(dg))
                tick=dec(1000*(time.perf_counter()-start))
                large,dig=frozen[k]
                assert key(sc)==dig,(p,tag,k)
                a=contact(v,ii,ee,k==14)
                deviations=np.max([lod_error(q,r) for q,r in zip(v[ii].astype(float),large)],axis=0)
                stats.append(dict(subject=p,case=tag,frame=k,quick_animated_build_s=gen,step_and_extract_ms=tick,
                                  quick_vertices=len(v),identical_rig=dig,min_globe_mm=a['min_globe_mm'],
                                  contact=a['valid_contact'],shared_mm=deviations[0],rim_mm=deviations[1],
                                  region_mm=deviations[2],all_params_mm=deviations[3]))
                print('QUICK',p,tag,k,a['valid_contact'],*deviations,flush=True)
                capture(sc,folder/f'{name}-quick-{k:03d}.png','front',(640,304),12)
            if tag=='mix':
                capture(sc,folder/(name+'-quick-oblique.png'),'oblique',(560,264),12)
            writecsv(folder/'preview.csv',stats)
    print('PEAK_RSS_KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)

if __name__=='__main__':
    compare(*[Path(s).resolve() for s in sys.argv[sys.argv.index('--')+1:]])
