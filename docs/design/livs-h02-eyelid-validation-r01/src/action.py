"""Re-light neither model: apply the same pigment and optical settings to the checked moving bases."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from tone import revised,fixed,SURFACES,token,rgb,bpy,manifest,landmarks,writecsv,writejson
from recheck import motion_fingerprint,readcsv,load_source,aim_report,extract,dec
from sections import mesh_data
from motion import path as trajectory
from eye import *

def anchor(sc,p,expected):
    """Recompute the same world-space geometry keys used for the original support and grooming checks."""
    ids=sorted(set([f for f,*_ in trajectory(p)]+[i/2 for i in range(2,193)]))
    ledger=readcsv(ROOT/f'data/scene/{p}-base-times.csv')
    assert len(ids)==len(ledger)==215
    bpy.data.collections['H02.L2 | reveal for dissection'].hide_viewport=False
    for t,line in zip(ids,ledger):
        assert abs(float(line['frame'])-t)<1.e-6
        sc.frame_set(int(t),subframe=t-int(t))
        dg=bpy.context.evaluated_depsgraph_get()
        def ob(k):
            return sc.objects[k].evaluated_get(dg)
        skin=digest(extract(ob('H02.Surface')))
        assert skin==line['mesh'] and line['valid_contact']=='1'
        for s in SIDES:
            names=('Brow','Lashes','Orbit','Lift','Pad','UpperPlate','LowerPlate')
            sha=token([s,skin,*[digest(mesh_data(ob(k+'.'+s))[0]) for k in names]])
            ref=expected[p+'-base',dec(t),s]
            assert sha==ref['geometry'] and not ref['alerts'],(p,t,s)
            yaw,pitch=aim_report(sc,s)
            err=max(abs(yaw-float(line['yaw_deg'])),abs(pitch-float(line['pitch_deg'])))
            assert err<=.001 and float(line['rotation_error_deg'])<=.001
            yield dict(subject=p,frame=dec(t),side=s,mesh=skin,seven_supports=sha,
                       closure=line['closure'],yaw_deg=dec(yaw),pitch_deg=dec(pitch),err_deg=dec(err))

def compare(root,out,saved=None):
    out.mkdir(parents=True,exist_ok=True)
    expected={(r['check'],float(r['time']),r['side']):r for r in readcsv(ROOT/'data/focus/focus-times.csv')}
    report=[]
    links=[]
    marks=[]
    for p in SUBJECTS:
        name=p+'-base'
        sc=load_source(root/'focus'/(name+'.blend'))
        before=manifest(sc)
        assert token(before)==token(json.loads((ROOT/f'data/focus/{name}-manifest.json').read_text()))
        clips,anim,topo=motion_fingerprint(sc)
        base=rgb(sc.objects['H02.Surface'])
        path=(saved or out)/(name+'.blend')
        if saved is None:
            assert not path.exists()
            revised(sc,p)
            sc['look_trial']='Material transfer to animated focus. Original medial aperture. No added canthus patch.'
            bpy.ops.wm.save_as_mainfile(filepath=str(path.resolve()),compress=True)
        sc=load_source(path)
        assert sc.frame_current==1 and sc.camera.name=='H02.front'
        assert sc['motion'] and sc['look_trial'].startswith('Material transfer')
        assert sc.render.engine=='CYCLES' and sc.cycles.device=='CPU' and sc.cycles.seed==34791
        assert not sc.cycles.use_denoising and not sc.cycles.use_adaptive_sampling
        assert not bpy.data.libraries and not any(t.use_module for t in bpy.data.texts)
        assert not any(im.filepath for im in bpy.data.images)
        assert motion_fingerprint(sc)==(clips,anim,topo)
        after=manifest(sc)
        assert fixed(after)==fixed(before)
        names={k for k,v in before['objects'].items() if v!=after['objects'][k]}
        assert names==SURFACES
        static=json.loads((ROOT/f'data/tone/{p}-tone-manifest.json').read_text())
        # The open-only medial patch is not part of the moving geometry.
        static_graphs=static['graphs'].copy()
        static_graphs.pop('Medial tint')
        assert token(after['graphs'])==token(static_graphs)
        assert set(after['graphs'])==set(before['graphs'])
        for k in names-{'H02.Surface'}:
            assert after['objects'][k]['H02.Color']==static['objects'][k]['H02.Color']
        delta=abs(base-rgb(sc.objects['H02.Surface'])).max(axis=1)
        hold=np.unique(pair(p)[1][:,-9:])
        assert not np.any(delta[hold]) and delta.max()>0
        writejson(out/(name+'-manifest.json'),after)
        marks.extend(landmarks(sc))
        changes=list(anchor(sc,p,expected))
        links+=changes
        assert changes[0]['mesh']==changes[-1]['mesh']
        report.append(dict(subject=p,held=fixed(after),geometry_and_mat=token(after),topology=topo,
            fcurves=clips,animation=anim,material_graph=token(after['graphs']),
            changed=' '.join(sorted(names)),fixed_colors=len(hold),fixed_max=float(delta[hold].max()),
            changed_colors=int(np.count_nonzero(delta)),eye_states=len(changes),
            gaze_error=max(x['err_deg'] for x in changes)))
        print('ACTION',p,'links',len(changes),'held',fixed(after),'graphs',token(after['graphs']),flush=True)
    writecsv(out/'registration.csv',marks)
    writecsv(out/'links.csv',links)
    writecsv(out/'fixed.csv',report)
    assert (out/'registration.csv').read_bytes()==(ROOT/'data/focus/registration.csv').read_bytes()
    if saved is not None:
        for f in ['registration.csv','links.csv','fixed.csv']+[p+'-base-manifest.json' for p in SUBJECTS]:
            assert (out/f).read_bytes()==(saved/f).read_bytes(),f
        print('MATCH two separate moving originals, static palette, 860 support links, 36 registration rows')

if __name__=='__main__':
    compare(*map(Path,sys.argv[sys.argv.index('--')+1:]))
