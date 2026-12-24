"""Audit a fresh run against the versioned evidence and a locked visual vote."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

from run import ROOT, Shape, capture, cli, read, save_json, oracle
from geometry import LIMIT, require, canon
from sculpt import replay


def inventory(path):
    """Use only the project's existing, fixed, read-only Blender inventory step."""
    with tempfile.TemporaryDirectory() as td:
        target=Path(td)/'sample'
        target.mkdir()
        shutil.copyfile(path,target/'approved.blend')
        messages=[dict(jsonrpc='2.0',id=i+1,method=name,params=args) for i,(name,args) in enumerate([
            ('initialize',{}), ('tools/list',{}),
            ('tools/call',dict(name='inspect_approved',arguments=dict(asset_id='sample')))])]
        run=subprocess.run([sys.executable,str(ROOT.parent/'mcp/server.py')],
                           input=''.join(canon(x)+'\n' for x in messages),
                           env=dict(os.environ,LIVS_MCP_ROOT=td),text=True,capture_output=True,check=True)
        a,b,c=[json.loads(x)['result'] for x in run.stdout.splitlines()]
        require(not c['isError'],str(c))
        q=json.loads(c['content'][0]['text'])['report']
        require(q['mesh_objects']=={'Surface':10242},'Blender inventory')
        return dict(server=a['serverInfo'],tools=len(b['tools']),meshes=q['mesh_objects'])


def pixels(p):
    with Image.open(p) as im:
        return np.asarray(im.convert('RGBA'),dtype=np.int16)


def compare_outputs(old,fresh):
    rows=[]
    error=0
    count=0
    for p in sorted(old.rglob('*.png')):
        other=fresh/p.relative_to(old)
        x,y = pixels(p),pixels(other)
        error=max(error,int(abs(x-y).max()))
        rows.append([str(p.relative_to(old)),sha256(x.astype('u1').tobytes()).hexdigest()])
    for name in ('reserve.npz','observe.npz'):
        for p in sorted(old.rglob(name)):
            with np.load(p,allow_pickle=False) as x, np.load(fresh/p.relative_to(old),allow_pickle=False) as y:
                assert sorted(x.files)==sorted(y.files)
                for k in x.files:
                    assert np.array_equal(x[k],y[k]),(p,k)
                count+=1
    assert len(rows)==len(list(fresh.rglob('*.png'))) and error<=LIMIT['repeat_rgb_max']
    return dict(rgba_count=len(rows),max_error=error,exact_sensor_sets=count,
                pixels_sha=sha256(canon(rows).encode()).hexdigest())


def approvals(folder):
    # These are transcribed choices from the two signed-off blind reviews,
    # never inferred from the solver's output or the numeric audit.
    votes={}
    for stem,table,checksum in [('initial',dict(zip('ABCDEFGHIJ','R?RLRRL?LR')),
                                 '96ee096e825c068ebd8c98ea11284b4ed3d1c814bf2d0c0d256f92cb4577045c'),
                                ('recheck',{'P':'L','Q':'L'},
                                 '74b00c3bd8310609aae99ee8a3e8265ba38639bedbb6edbaf9efcb9cef5f95a4')]:
        review=folder/(stem+'.md')
        assert sha256(review.read_bytes()).hexdigest()==checksum
        order=read(folder/(stem+'-order.json'))
        for tag,entry in order.items():
            target=table[tag]
            if entry['code']=='spill':
                assert target not in ('?',entry['trial'])
                continue
            votes[entry['index'],entry['code']]=(target,entry['trial'],stem+'.md#'+tag)
    return votes


def verify(pack,fresh,out,first):
    out.mkdir(exist_ok=False,parents=True)
    votes=approvals(pack/'review')
    pairs={}
    jobs=[]
    checks={}
    for index in (0,1):
        key=str(index)
        root=pack/'data'/key
        run=fresh/key
        for filename in ['controls.json','adversarial.json','measured.json']:
            assert read(root/filename)==read(run/filename),filename
        assert read(root/'controls.json')['transfer']==read(run/'controls.json')['transfer']
        def queue(obj,src,blend):
            tag=key+'-'+obj
            checks[tag]=inventory(blend)
            jobs.append(dict(input=src,reload=blend,out=out/tag,rgb=['front']))
        base=root/'controls/base.npz'
        original=Shape.load(base)
        queue('base',base,root/'controls/original.blend')
        assert original.sha==Shape.load(run/'controls/base.npz').sha
        assert Shape.load(root/'controls/combined.npz').sha==Shape.load(run/'controls/combined.npz').sha
        for op in ['pull','push','smooth','volume']:
            m=original if op!='smooth' else Shape.load(run/'controls/push.npz')
            assert replay(m,root/'controls'/(op+'-layer.npz')).sha==Shape.load(run/'controls'/(op+'.npz')).sha
        ref=Shape.load(root/'reference.npz')
        assert ref.sha==Shape.load(run/'reference.npz').sha
        for code in oracle.cases(index):
            d=run/code
            stored=root/code
            vote,side,note=votes[index,code]
            summary=read(root/'measured.json')[code]
            plan=read(d/'trial/result.json')
            assert plan==read(stored/'result.json')
            assert summary['diagnosis'] and summary['technical']
            if plan['action']=='unchanged':
                assert vote=='?' and Shape.load(d/'trial/after.npz').sha==ref.sha
                pairs[code]=dict(status='unchanged',vote=note,sha=ref.sha)
                continue
            old,new=(Shape.load(stored/(name+'.npz')) for name in ('before','after'))
            assert replay(old,stored/'layer.npz').sha==new.sha==summary['candidate']
            assert Shape.load(d/'replay.npz').sha==new.sha
            if (stored/'original.blend').exists():
                queue(code,stored/'after.npz',stored/'original.blend')
            verdict=dict(source=old.sha,candidate=new.sha,reason=note,
                         improved=vote==side,regression=False)
            path=out/(code+'-vote.json')
            save_json(path,verdict)
            answer=cli('review',root/'reference.npz',d/'trial',run/'reference',
                       d/'raw',d/'corrected',out/code,'--visual',path)
            assert answer['status']=='keep_for_test' and answer['selected']==new.sha
            assert Shape.load(out/code/'selected.npz').sha==new.sha
            pairs[code]=dict(status=answer['status'],vote=note,sha=new.sha)
    capture(jobs)
    for job in jobs:
        name=job['out'].name
        index,code=name.split('-')
        source=fresh/index
        rgb=source/'controls'/'base' if code=='base' else source/code/'corrected'
        top=int(abs(pixels(job['out']/'front.png')-pixels(rgb/'front.png')).max())
        assert top<=LIMIT['repeat_rgb_max']
        checks[name].update(read(job['out']/'inspection.json'))
        checks[name]['rgb_delta']=top
    report=dict(cases=pairs,reloaded=checks,repeat_measures='equal')
    if first:
        report['pixel_test']=compare_outputs(first,fresh)
    save_json(out/'verified.json',report)
    print('Verified',len(pairs),'cases,',len(checks),'Blender files',report.get('pixel_test',''))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for name in ('pack','fresh','out'):
        parser.add_argument(name,type=Path)
    parser.add_argument('--first',type=Path)
    args=parser.parse_args()
    verify(args.pack,args.fresh,args.out,args.first)
