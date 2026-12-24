"""Independent fixtures and locked checks. Never imported by the correction code."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from time import perf_counter

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from camera import capture, CAM, load_capture
from control_trials import controls, must_refuse
from geometry import Shape, save_json, save_arrays, topology, require, Refused
from judge import assess, decide
from sculpt import edit, replay
from correct import propose
import oracle

RGB = ['front','west','east','flip_front','right','left','back','zenith','nadir']
SPLITS = ['observe','reserve']
KEY = {'dent':'pull','loss':'restore_support','step':'push','clean':'unchanged'}


def read(path):
    return json.loads(path.read_text())


def cli(*args):
    r = subprocess.run([sys.executable,'-B',str(ROOT),*map(str,args)],text=True,capture_output=True)
    if r.returncode:
        raise RuntimeError(r.stderr.strip())
    return json.loads(r.stdout)


def record(phase,out,fn):
    start = perf_counter()
    fn()
    duration = round(perf_counter()-start,3)
    save_json(out/('clock-'+phase+'.json'),{'seconds':duration})
    print(phase,duration,flush=True)


def prepare(index,out):
    spec = oracle.spec(index)
    rays = topology(5)[0]
    target = Shape(spec,5,oracle.target(index,rays))
    target.save(out/'reference.npz')
    jobs = [dict(input=out/'reference.npz',out=out/'reference',sensors=SPLITS,rgb=RGB)]
    for code in sorted(oracle.cases(index)):
        d = out/code
        before = Shape(spec,5,oracle.damaged(index,code,rays))
        before.save(d/'original.npz')
        jobs.append(dict(input=d/'original.npz',out=d/'raw',sensors=SPLITS,rgb=RGB))
    for name in ['base','combined','push','smooth']:
        jobs.append(dict(input=out/'controls'/(name+'.npz'),out=out/'controls'/name,
                         rgb=['front','west','east'],save=name=='base'))
    capture(jobs)


def candidates(index,out):
    jobs = []
    for code in sorted(oracle.cases(index)):
        d = out/code
        # Separate interpreter, no reference mesh, code key or reserve files in the API.
        trial = d/'trial'
        result=cli('repair',d/'original.npz',out/'reference/observe.npz',d/'raw/observe.npz',trial)
        before = Shape.load(d/'original.npz')
        edited = Shape.load(trial/'after.npz')
        assert Shape.load(trial/'before.npz').sha == before.sha
        if result['action']=='unchanged':
            assert edited.sha==before.sha
            continue
        cli('replay',d/'original.npz',trial/'layer.npz',d/'replay.npz')
        assert Shape.load(d/'replay.npz').sha==edited.sha
        jobs.append(dict(input=trial/'after.npz',out=d/'corrected',sensors=SPLITS,rgb=RGB,
                         save=result['action']=='restore_support'))
    capture(jobs)


def adversarial(index,out):
    """Wrong treatment and collateral damage are measured, not prelabelled as rejected."""
    cases=oracle.cases(index)
    code=next(k for k,v in cases.items() if v['kind']=='dent')
    d=out/code
    orig=Shape.load(d/'original.npz')
    trial=Shape.load(d/'trial/after.npz')
    plan=read(d/'trial/result.json')
    region=plan['region']
    other=next(p['id'] for p in orig.spec['supports'] if p['id']!=region)
    jobs=[]
    for kind,m in [
        ('opposite',edit(orig,dict(op='push',region=region,mm=2.4,center=plan['center_uv'],radius=.35))),
        ('spill',edit(trial,dict(op='pull',region=other,mm=3.4,radius=.53)))]:
        o=out/kind
        m.save(o/'trial.npz')
        jobs.append(dict(input=o/'trial.npz',out=o,sensors=SPLITS,rgb=['front','west','east']))
    capture(jobs)
    target=Shape.load(out/'reference.npz')
    outcomes={}
    for kind in ('opposite','spill'):
        o=out/kind
        proposed=Shape.load(o/'trial.npz')
        ev=assess(target,orig,proposed,plan,out/'reference',d/'raw',o)
        final,state=decide(orig,proposed,ev,dict(source=orig.sha,candidate=proposed.sha,
                           reason='synthetic approval to test veto',improved=True,regression=False))
        assert state=='rollback' and final.sha==orig.sha
        if kind=='spill':
            assert 'protected movement' in ev['reasons']
        final.save(o/'selected.npz')
        assert Shape.load(o/'selected.npz').sha==orig.sha
        outcomes[kind]=dict(status=state,reasons=ev['reasons'],restored=orig.sha,
                            drift_mm=ev['drift_mm'],peak_mm=ev['peak_mm'])
    scan=out/'reference/observe.npz'
    before_scan=d/'raw/observe.npz'
    blocked=must_refuse(lambda:propose(orig,scan,before_scan,[region]))
    with np.load(scan,allow_pickle=False) as f:
        body=dict(f)
    for tag,kw in [('camera',dict(calibration='misregistered')),
                   ('missing',dict(confidence=np.zeros_like(body['confidence'])))]:
        test=out/(tag+'.npz')
        save_arrays(test,**{**body,**kw})
        outcomes[tag]=must_refuse(lambda:propose(orig,test,before_scan))
    outcomes['locked']=blocked
    save_json(out/'adversarial.json',outcomes)


def evaluate(index,out):
    target=Shape.load(out/'reference.npz')
    result={}
    for code,expected in oracle.cases(index).items():
        d=out/code
        plan=read(d/'trial/result.json')
        old,new=(Shape.load(d/'trial'/(name+'.npz')) for name in ('before','after'))
        row=dict(expected=expected,action=plan['action'],region=plan['region'])
        row['diagnosis']=bool(plan['region']==expected['region'] and KEY[expected['kind']]==plan['action'])
        if plan['action']=='unchanged':
            row['technical']=bool(old.sha==new.sha==target.sha)
        else:
            ev=assess(target,old,new,plan,out/'reference',d/'raw',d/'corrected')
            kept,state=decide(old,new,ev)
            assert kept.sha==old.sha and state in ('pending_visual','rollback')
            row.update(ev)
        result[code]=row
    save_json(out/'measured.json',result)
    print(index,[(k,v['expected']['kind'],v['action'],v['diagnosis'],v['technical'],
                  v.get('reasons',[])) for k,v in result.items()],flush=True)


def run(out,phases):
    require(sha256(Path(oracle.__file__).read_bytes()).hexdigest()==
            '5a3811cb63c20b8b676c90e49adb7fb3de5effaf5895cac73b008f4bc93ac67f',
            'control set differs from registration')
    for phase in phases:
        for index in (0,1):
            folder=out/str(index)
            if phase=='controls':
                def fn():
                    save_json(folder/'controls.json',controls(oracle.spec(index),folder/'controls'))
            else:
                require((folder/'controls.json').is_file(), 'run controls first')
                def fn():
                    globals()[phase](index,folder)
            record(phase,folder,fn)


if __name__=='__main__':
    phases=['controls','prepare','candidates','adversarial','evaluate']
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    p.add_argument('--phases',nargs='+',choices=phases,default=phases)
    args=p.parse_args()
    run(args.output.resolve(),args.phases)
