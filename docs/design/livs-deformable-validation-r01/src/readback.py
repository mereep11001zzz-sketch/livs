"""Validate the published bundle, fresh .blend extraction and native replay against stored values."""
import csv, gzip, json, hashlib, os, re, math, sys
import subprocess as sp
from pathlib import Path as P
from PIL import Image
from gateway import CASES
from study import sha, FLAGS

ROOT=P(__file__).resolve().parents[1]
def rows(name):
    with (ROOT/name).open() as f:return list(csv.DictReader(f))

def inspect():
    if not __debug__:raise RuntimeError('Use Python with assertions enabled')
    files={}
    for line in (ROOT/'SHA256SUMS').read_text().splitlines():
        digest,name=line.split('  ',1)
        path=ROOT/name
        assert path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(ROOT)
        assert sha(path)==digest and name not in files and len(digest)==64,name
        files[name]=digest
        if path.suffix=='.gz':
            with gzip.open(path,'rb') as f:assert f.read(1) and f.read()
        if path.suffix=='.png':
            with Image.open(path) as im:
                im.load()
                assert im.size[0]==1600 and im.size[1]>=1000
        if path.suffix=='.json':json.loads(path.read_text())
        if path.suffix=='.jsonl':
            for s in path.read_text().splitlines():json.loads(s)
        if path.suffix=='.md':
            for dst in re.findall(r'\]\(([^)]+)\)',path.read_text()):
                if dst.startswith(('https://','#')):continue
                link=(path.parent/dst.split('#')[0]).resolve()
                assert link.is_file() or link.is_dir(),(name,dst)
    inventory={str(q.relative_to(ROOT)) for q in ROOT.rglob('*') if q.is_file() and
               '__pycache__' not in q.parts and q.name!='SHA256SUMS'}
    assert set(files)==inventory,inventory.symmetric_difference(files)
    print('MANIFEST',len(files),'files',sum((ROOT/q).stat().st_size for q in files),'bytes')
    frames=rows('evidence/frame_hashes.csv')
    assert len(frames)==671 and all(r['build']==r['repeat']==r['reopen'] for r in frames)
    assert len(rows('evidence/blender.csv'))==671 and len(rows('evidence/guides.csv'))==732
    assert len(rows('evidence/derived/fine_overlap.csv'))==11
    assert len(rows('evidence/authoring.csv'))==len(CASES)
    assert all(r['reopened_identical']==r['regenerated_identical']=='True' for r in rows('evidence/authoring.csv'))
    assert all(r['usable_initial_geometry']==('True' if r['input']=='corrected' else 'False')
               for r in rows('evidence/initial_clearance.csv'))
    assert len(rows('native/trials.csv'))==39 and len(rows('native/restart.csv'))==4
    assert len(rows('native/branches.csv'))==10 and all(float(q['initial_error_m'])==0 and
            float(q['max_free_delta_mm'])>0 for q in rows('native/branches.csv'))
    samples=0
    for trial in rows('native/trials.csv'):
        name=trial['kind']+'_'+trial['trial']
        with gzip.open(ROOT/'native/traces'/(name+'.csv.gz'),'rt') as src:
            start=int(float(trial['start_s'])*int(trial['hz']))
            n=0
            for r in csv.DictReader(src):
                assert all(math.isfinite(float(x)) for x in r.values()),name
                if int(r['step'])==0:continue
                n+=1
                assert int(r['step'])==start+n
            assert n==int(trial['samples'])
            samples+=n
    print('LEDGERS 671 Blender frames, 732 guide samples, 39 native conditions,',samples,'substeps')
    movie=ROOT/'media/motion.mp4'
    s=json.loads(sp.check_output(['ffprobe','-v','error','-show_entries',
                'stream=codec_type,codec_name,width,height,nb_frames,duration','-of','json',movie]))['streams']
    assert len(s)==1 and s[0]['codec_type']=='video' and s[0]['codec_name']=='h264'
    assert s[0]['nb_frames']=='366' and float(s[0]['duration'])==24.4 and (s[0]['width'],s[0]['height'])==(1280,720)
    sp.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',movie,'-f','null','-'],check=True)
    count=sum(1 for p in (ROOT/'evidence/shots').glob('*.gz') for _ in gzip.open(p,'rt'))
    assert count==779,count
    matrix=rows('results-17.csv')
    assert len(matrix)==17 and [r['ID'] for r in matrix]==[r['ID'] for r in rows('../livs-deformable-physics-skills-r01/simulation-evals.csv')]
    for r in matrix:
        for loc in r['証拠'].split('|'):
            if loc:assert (ROOT/loc).is_file(),loc
    pulse=rows('pulse/comparison.csv')
    assert len(pulse)==130 and len(rows('pulse/batches.csv'))==910
    assert not any(int(q['hits']) for q in pulse if q['A_mm']=='25')
    assert len(list((ROOT/'media').glob('*.png')))==13
    assert len(list((ROOT/'assets').glob('*.blend')))==11
    print('INDEX 17 scoped evaluations, 130 contact configurations, 910 measured batches')
    print('MEDIA',len(list((ROOT/'media').glob('*.png'))),'PNG plates,',count,'render records, 366 decoded H.264 frames, no audio')

def compare_blends(folder,stage='extract'):
    bl={r['case']:r for r in rows('evidence/authoring.csv')}
    hashes={(r['case'],int(r['frame'])):r['reopen'] for r in rows('evidence/frame_hashes.csv')}
    for k in CASES:
        asset=folder/'assets'/(k+'.blend')
        contract=folder/'contract'/(k+'.json')
        raw=folder/'raw'/(k+'.f32')
        info=json.loads((folder/'raw'/(k+'.'+stage+'.json')).read_text())
        assert info['stage']==stage and info['is_baked'] and info['order']=='descending'
        assert info['points']==int(bl[k]['points']) and info['frames']==61
        if stage=='extract':assert sha(asset)==bl[k]['asset_sha256']
        assert sha(contract)==bl[k]['contract_sha256'],(k,'contract')
        assert sha(raw)==info['sha256']==bl[k]['trajectory_f32_sha256'],k
        assert len(info['details'])==61 and not any(info['details'][0]['hits'])
        for i,d in enumerate(info['details'],1):assert d['frame']==i and d['hash']==hashes[k,i]
        print('BAKED',k,'61..1',info['sha256'])
    print('MATCH 11 contracts, 11 embedded bakes, 671 positional digests')

def native(folder):
    folder.mkdir()
    deck=ROOT/'native/input'
    exe=folder/'xpbd'
    sp.run(['g++',*FLAGS,ROOT/'src/xpbd.cpp','-o',exe],check=True)
    for kind in ['cloth','hair']:
        src=deck/(kind+'_base.shape')
        params=deck/(kind+'_base.cfg')
        def replay(tag,input_name='drive',snapshot=None,invalid=False):
            dst=folder/(kind+'_'+tag)
            args=[exe,src,params,deck/(kind+'_'+input_name+'.keys'),dst]
            if snapshot:args.append(ROOT/'native/states'/(kind+'_'+snapshot+'.txt'))
            res=sp.run(args,capture_output=True,text=True)
            if invalid:
                assert res.returncode==2 and 'initial contact' in res.stderr and not dst.exists()
                print('REJECT',kind,'initial overlap')
                return
            assert res.returncode==0,res.stderr
            expected=next(r['trajectory_sha'] for r in rows('native/trials.csv')
                          if r['kind']==kind and r['trial']==('no_wind' if tag=='no_wind' else 'base'))
            if tag=='resume':
                expected=next(r['sha_interval'] for r in rows('native/restart.csv') if r['kind']==kind and r['test']=='resume')
            assert sha(dst/'frames.f64')==expected,(kind,tag,'trajectory')
            if tag!='no_wind':assert sha(dst/'end.txt')==sha(ROOT/'native/states'/(kind+'_end.txt'))
            print('CPU',kind,tag,res.stdout.strip(),'sha256',expected)
        replay('base')
        replay('resume',snapshot='moving')
        replay('no_wind','no_wind','fork')
        replay('reject','overlap',invalid=True)
    print('MATCH 6 runs, including separate-process resume and changed input, 2 overlap rejections')

def full(folder):
    refs={(r['kind'],r['trial']):r for r in rows('native/trials.csv')}
    new=rows(folder/'native/trials.csv')
    assert len(new)==len(refs)
    for item in new:
        ref=refs[item['kind'],item['trial']]
        for k in ref:
            if not k.startswith(('cpu_','wall_')):assert item[k]==ref[k],(item['kind'],item['trial'],k)
    for label in ('restart','branches','sensitivity'):
        assert rows(folder/'native'/(label+'.csv'))==rows('native/'+label+'.csv')
    print('MATCH 39 trial trajectories and metrics, excluding timings')

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Use Python with assertions enabled')
    mode=sys.argv[1]
    if mode=='inspect':inspect()
    elif mode=='saved':compare_blends(P(sys.argv[2]))
    elif mode=='rebuilt':compare_blends(P(sys.argv[2]),'reopen')
    elif mode=='native':native(P(sys.argv[2]))
    elif mode=='full':full(P(sys.argv[2]))
    else:raise ValueError(mode)
