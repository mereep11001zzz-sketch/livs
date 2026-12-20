"""Reproduce all or selected archived thumb regressions without a window."""
import argparse,hashlib,json,os,subprocess,tempfile
from pathlib import Path

here=Path(__file__).resolve().parent
root=here.parent
read=lambda p:json.loads(p.read_bytes())
def main():
    manifest=read(root/'dist/LIVS-P2.42-Win64.json')
    trials={'all':'','var':'','grid':'','blind':read(here/'held-out.json')['seed'],
            'prev0':read(root/'thumb/held-out.json')['seed'],
            'prev1':read(root/'thumb/post-source.json')['seed'],
            'next':manifest['source'],'nextX':manifest['source']}
    parser=argparse.ArgumentParser()
    parser.add_argument('stage',type=Path)
    parser.add_argument('--godot',required=True)
    parser.add_argument('--blender',default='blender')
    parser.add_argument('--case',choices=trials,action='append')
    args=parser.parse_args()
    for name,entry in manifest['baked'].items():
        assert hashlib.sha256((args.stage/name).read_bytes()).hexdigest()==entry['sha256']
    for f in (root/'app').iterdir():
        if f.is_file() and f.suffix in ('.gd','.tscn','.godot'):
            assert f.read_text(encoding='utf8')==(args.stage/f.name).read_text(encoding='utf8'),f
    for label in (args.case or trials):
        env=os.environ.copy()
        for key in ['LIVS_FAST','FAST_CHECK','QUICK','LIVS_P2_CAPTURE','LIVS_P2_SUITE']:
            env.pop(key,None)
        variant=label in ['var','nextX']
        with tempfile.TemporaryDirectory() as temp:
            env.update(LIVS_DISTAL=temp,LIVS_VARIANT=str(int(variant)),
                       LIVS_DISTAL_HOLDOUT=trials[label],LIVS_THUMB_GRID=str(int(label=='grid')))
            subprocess.run([args.godot,'--headless','--path',args.stage,'-s',root/'digits/fold.gd','--quit-after','100'],env=env,check=True)
            blender=[args.blender,'--factory-startup','-b','-Y','--python-exit-code','1','--python']
            subprocess.run(blender+[root/'extremities/inspect_mesh.py','--',temp],check=True)
            if not variant:
                subprocess.run(blender+[root/'digits/enclosure.py','--',args.stage,temp],check=True)
            for name in ['samples','intersections']+([] if variant else ['enclosure']):
                ref=here/f'{label}-{name}.csv'
                assert ref.read_text()==(Path(temp)/(name+'.csv')).read_text(),ref
                print('MATCH',ref.name,flush=True)

if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    main()
