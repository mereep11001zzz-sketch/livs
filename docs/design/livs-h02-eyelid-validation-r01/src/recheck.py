"""Compare actual, separately loaded Blender files to committed contracts and evaluated buffers."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from studio import *
from examine import manifest,extract,aim_report
from edit import token
from registration import landmarks
import csv

PHASES={'originals':16,'focus':4,'release':2,'partial':2,'glide':2}
SAMPLES=[1,11.5,12,13,14,17,21.5,37,52,63,82,96]

def motion_fingerprint(sc):
    clips=[]
    for a in sorted(bpy.data.actions,key=lambda a:a.name):
        for c in a.fcurves:
            keys=[(tuple(p.co),p.interpolation) for p in c.keyframe_points]
            clips.append([a.name,c.data_path,c.array_index,c.extrapolation,keys])
    topo={}
    for ob in sorted(sc.objects,key=lambda ob:ob.name):
        if ob.type!='MESH':
            continue
        m=ob.data
        ids=np.empty(len(m.loops),dtype=np.int32)
        starts=np.empty(len(m.polygons),dtype=np.int32)
        m.loops.foreach_get('vertex_index',ids)
        m.polygons.foreach_get('loop_start',starts)
        topo[ob.name]=hashlib.sha256(ids.astype('<i4').tobytes()+starts.astype('<i4').tobytes()).hexdigest()
    return len(clips),token(clips),token(topo)

def readcsv(path):
    with path.open(encoding='utf8') as f:
        return list(csv.DictReader(f))

def reference(phase,stem):
    folder=ROOT/'data'/('scene' if phase=='originals' else phase)
    if phase=='partial':
        return {1:next(r['geometry'] for r in readcsv(folder/'relief.csv') if r['case']=='taper' and r['person']==stem[:3])}
    if phase in ('glide','release'):
        path=folder/'times.csv'
        return {float(r['frame']):r['after'] for r in readcsv(path) if r['subject']==stem[:3]} if path.exists() else {}
    return {float(r['frame']):r['mesh'] for r in readcsv(ROOT/'data/scene'/(stem+'-times.csv'))}

def run(folder,out,record=False):
    expected_path=ROOT/'data/reopen.csv'
    expected={} if record else {(r['phase'],r['file']):r for r in readcsv(expected_path)}
    out.mkdir(exist_ok=True,parents=True)
    compare=[]
    coords=[]
    for phase,count in PHASES.items():
        files=sorted((folder/phase).glob('*.blend'))
        assert len(files)==count,(phase,len(files))
        for path in files:
            name=path.stem
            start=time.monotonic()
            scene=load_source(path)
            stamp=dec((time.monotonic()-start)*1000)
            begin=time.monotonic()
            contract=manifest(scene)
            p=contract['subject']
            src_name=p if phase=='partial' else name
            ledger=ROOT/'data'/('scene' if phase=='originals' else phase)/(src_name+'-manifest.json')
            anchor=json.loads(ledger.read_text())
            assert token(contract)==token(anchor),(phase,name,'contract')
            assert scene.frame_current==1 and scene.camera.name=='H02.front'
            assert scene.unit_settings.system=='METRIC' and abs(scene.unit_settings.scale_length-.001)<1e-9
            assert not bpy.data.libraries and not any(t.use_module for t in bpy.data.texts)
            assert not any(im.filepath for im in bpy.data.images)
            assert scene.render.engine=='CYCLES' and scene.cycles.device=='CPU'
            assert scene.cycles.seed==34791 and not scene.cycles.use_denoising
            assert sum(o.type=='MESH' for o in scene.objects)==23
            clips,anim,topo=motion_fingerprint(scene)
            assert bool(clips)==bool(scene['motion'])
            states=reference(phase,name)
            if not record:
                assert states
            at=[]
            sample_times=SAMPLES if scene['motion'] else [1]
            for t in sample_times:
                scene.frame_set(int(t),subframe=t-int(t))
                dg=bpy.context.evaluated_depsgraph_get()
                data=extract(scene.objects['H02.Surface'].evaluated_get(dg))
                assert np.isfinite(data).all() and len(data)==50111
                sha=digest(data)
                if states:
                    assert states[t]==sha,(phase,name,t,sha)
                if scene['motion']:
                    b,y,pt=state(p,t)
                    assert max(max(abs(yy-y),abs(pp-pt)) for yy,pp in (aim_report(scene,s) for s in SIDES))<.001
                at.append((t,sha))
            assert at[0][1]==at[-1][1]
            if name.endswith('-base') and phase in ('originals','focus'):
                scene.frame_set(1)
                coords.extend([dict(phase=phase,**r) for r in landmarks(scene)])
            res=dict(phase=phase,file=path.name,contract=token(contract),topology=topo,animation=anim,
                     fcurves=clips,samples=len(at),evaluated=token(at))
            if not record:
                prior=expected[phase,path.name]
                assert all(str(v)==prior[k] for k,v in res.items()),(phase,name,'changed digest')
            compare.append(dict(**res,load_ms=stamp,check_ms=dec(1000*(time.monotonic()-begin))))
            print('MATCH',phase,name,len(at),'fcurves',clips,'load_ms',stamp,flush=True)
    for phase,ref in [('originals','data/registration.csv'),('focus','data/focus/registration.csv')]:
        fixed=readcsv(ROOT/ref)
        curr=[r for r in coords if r['phase']==phase]
        assert len(fixed)==len(curr)==36
        by_name=lambda r:(r['subject'],r['side'],r['landmark'])
        for a,b in zip(sorted(fixed,key=by_name),sorted(curr,key=by_name)):
            assert all(('' if b[k] is None else str(b[k]))==v for k,v in a.items()),(a,b)
    writecsv(out/'reopen.csv',compare)
    writecsv(out/'coordinates.csv',coords)
    print('TOTAL',len(compare),'files',sum(r['samples'] for r in compare),'states',len(coords),'anchors',flush=True)

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    run(Path(args[0]).resolve(),Path(args[1]).resolve(),'record' in args)
