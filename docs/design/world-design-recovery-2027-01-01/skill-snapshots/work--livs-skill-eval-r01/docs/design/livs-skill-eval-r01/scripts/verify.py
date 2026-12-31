"""Read-only release checks. With --deep, rebuild operator packets and recompute numerical tests."""
from pathlib import Path as P
import ast
import csv
import json
import math
import re
import sys
import tempfile
import subprocess as sp
from PIL import Image
import numpy as np
from packs import BASE, REPO, SKILLS, INPUTS, COMMON, TARGET, CODES, ARMS, sha
from geometry import load_mesh,topology,Assessor
from campaign import PLAN,request,aggregate
from check_exchange import glb
from check_views import evaluate

def read(p):
    return json.loads(p.read_text())

def verify_files():
    files=sp.check_output(['git','-C',BASE,'ls-files','-z','--','.']).decode().strip('\0').split('\0')
    if (BASE/'SHA256SUMS').exists():
        sums=dict((p,d) for d,p in (row.split('  ',1)for row in (BASE/'SHA256SUMS').read_text().splitlines()))
        assert set(sums)==set(files)-{'SHA256SUMS'}
        for f,d in sums.items():
            assert sha((BASE/f).read_bytes())==d,f
    images=0
    for f in files:
        p=BASE/f
        assert not p.is_symlink() and p.stat().st_size>0 and not f.endswith(('.pyc','.blend1'))
        assert not p.read_bytes()[:100].startswith(b'version https://git-lfs')
        if p.suffix=='.png':
            with Image.open(p) as im:
                im.load()
                images+=1
        elif p.suffix=='.json':
            read(p)
        elif p.suffix=='.jsonl':
            for line in p.read_text().splitlines():
                json.loads(line)
        elif p.suffix=='.py':
            ast.parse(p.read_text())
        elif p.suffix=='.sh':
            sp.run(['bash','-n',p],check=True)
        elif p.suffix=='.csv':
            with p.open() as file:
                body=csv.reader(file)
                count=len(next(body))
                assert all(len(row)==count for row in body),p
        elif p.suffix=='.md':
            for link in re.findall(r'\]\(([^)]+)\)',p.read_text()):
                if not link.startswith(('https://','#')):
                    assert (p.parent/link.split('#')[0]).is_file(),(p,link)
    print('PASS tracked files',len(files),'decodable PNG',images,'syntax, CSV widths, Markdown links')

def packets():
    static=read(BASE.parent/'livs-skill-architecture-r01/static-validation-12.json')
    assert {item['name']:item['blob'] for item in static['skills']}=={k:r['git_blob'] for k,r in SKILLS.items()}
    for name,meta in SKILLS.items():
        assert sha((REPO/'.agents/skills'/name/'SKILL.md').read_bytes())==meta['sha256']
    for case in TARGET:
        for name,digest in INPUTS[case].items():
            assert sha((BASE/'inputs'/case/name).read_bytes())==digest
        assert request(case)==(BASE/f'setup/{case}-request.txt').read_text()
        assert CODES[case]==PLAN['arm_map'][case]
    logs=BASE/'logs/inventory'
    for case in ('catalog','g1','form'):
        index=read(logs/(case+'.json'))
        for i,(tag,entry) in enumerate(index.items()):
            log=read(logs/(tag+'.probe.json'))
            expected=sorted(SKILLS) if case=='catalog' else sorted(COMMON[case]+([TARGET[case]] if ARMS[i]=='B' else []))
            assert log['head']==entry['head'] and log['history_commits']==1
            assert log['read_only'] and not log['remotes'] and not log['route_count'] and not log['host_workspace_visible']
            assert not log['turn_started'] and log['thread_start']['model']==PLAN['model']
            assert log['thread_start']['reasoningEffort']==PLAN['effort']
            assert expected==entry['skills']==sorted(item['name'] for item in log['repo_skills'] if item['enabled'])
            for item in log['repo_skills']:
                assert item['sha256']==SKILLS[item['name']]['sha256']==entry['files'][item['path']]
    for case,target in TARGET.items():
        for cond in ('explicit','implicit','negative'):
            r=read(BASE/'logs/discovery'/f'{case}-{cond}.json')
            assert (r['target'],r['target_sha256'])==(target,SKILLS[target]['sha256'])
            assert not r['assistant_message'] and r['turn_result']=='interrupted' and not r['network_routes']
            assert bool(r['matched_body_records'])==(cond=='explicit')
            if cond=='explicit':
                assert r['matched_body_records'][0]['wrapped_skill'] and r['matched_body_records'][0]['full_body_match']
        result=read(BASE/'logs/efficacy.json')[case]
        assert result['status']=='not_run' and result['records']==0 and result['comparison'] is None
    print('PASS inventory 12, working snapshots 8, input diagnostics 6, inference outputs 0')

def scientific():
    for row in csv.DictReader((BASE/'judge/g1/sources.csv').open()):
        f=BASE/row['archive']
        assert sha(f.read_bytes())==row['sha256'] and f.stat().st_size==int(row['bytes'])
    for src in (BASE/'inputs/g1/raw').glob('*.png'):
        assert src.read_bytes()==(BASE/'judge/g1/source'/src.name).read_bytes()
    origin=BASE/'judge/form/truth'
    mesh=load_mesh(origin/'mesh.json')
    assert topology(*mesh)['valid']
    assert glb(origin)==read(origin/'exchange.json')['glb']
    meta=read(origin/'readback.json')
    assert sha((origin/'mesh.json').read_bytes())==meta['mesh_sha256']
    assert sha((origin/'s01.blend').read_bytes())==meta['blend_sha256']
    assert sha((origin.parent/'recipe.json').read_bytes())==meta['recipe_sha256']
    for p in (BASE/'judge/form/controls').glob('*/images/projections.json'):
        for name,item in read(p).items():
            assert sha((p.parent/(name+'.png')).read_bytes())==item['sha256']
    assert len(evaluate()[0])==7
    repeated=read(BASE/'logs/form/repeat.json')
    for name,info in repeated.items():
        path=BASE/'inputs/form'/P(name).name if name.startswith('public/') else origin/name
        assert sha(path.read_bytes())==info['first_sha256']
        if name.endswith('.png'):
            assert info['pixel_mismatch_count']==0
            assert sha(np.asarray(Image.open(path).convert('RGBA')).tobytes())==info['rgba_sha256']
        elif name!='s01.blend':
            assert info['file_match']
    print('PASS source hashes, camera cross-check 7 views, GLB, topology and repeat evidence')

def deep():
    from roundtrip import run
    from test_geometry import negatives
    from ambiguity import alter
    from test_local import challenge
    from local_error import profile
    from prepare_g1 import rows
    with tempfile.TemporaryDirectory() as tmp:
        run(P(tmp))
    controls=BASE/'judge/form/controls'
    v,f=load_mesh(BASE/'judge/form/truth/mesh.json')
    app=Assessor(v,f)
    cases=[('independent_rebuild',v,f),*negatives(v,f),('diagonal',alter(v),f),('interior',alter(v,True),f)]
    for name,u,g in cases:
        result=app.measure(u,g)
        recorded=read(controls/name/'score.json')
        assert result['gates']==recorded['gates']
        assert result['geometry_pass']==(name in ('independent_rebuild','interior'))
        for k,val in recorded['summary'].items():
            assert math.isclose(result['summary'][k],val,abs_tol=1e-6),(name,k)
        key='same_surface' if name=='independent_rebuild' else name
        old=rows(BASE/f'judge/form/local/{key}.csv')
        fresh=profile((v,f),(u,g))
        assert len(fresh)==len(old)==45
        assert all(abs(float(x['peak_rms_mm'])-y['peak_rms_mm'])<1e-6 for x,y in zip(old,fresh))
    assert len(challenge())==3
    print('PASS controls recomputed, including one documented false acceptance and 45-section follow-up')

if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Assertions must remain enabled.')
    verify_files()
    packets()
    scientific()
    if '--deep' in sys.argv:
        deep()
