"""Run one version using the same Blender file for each job. No external services."""
import argparse, sys, os, subprocess, shutil, json, hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
DV=HERE.parent
INITIAL=['art_head','art_body','body_front','head_front','head_q35','head_right','body_right',
         'body_left','body_back','head_left','head_back','eyes','nose_q','ear_rear_R','feet_q','hand_R_front',
         'shoulder_R','pelvis','body_top','body_bottom']
def proc(args):
    print(' '.join(str(i) for i in args),flush=True)
    subprocess.run([str(i) for i in args],cwd=DV,check=True,env=dict(os.environ,
        OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1'))
def run(a):
    root=a.study.resolve()
    work=a.work.resolve()
    mesh=work/'meshes';raw=work/'renders'
    for p in (root,work):p.mkdir(exist_ok=True,parents=True)
    source=(a.source or DV/a.person).resolve()
    B=['blender','-b','--factory-startup','--disable-autoexec','-t',str(a.threads),'--python-exit-code','1','-P']
    def blender(file,*args):proc(B+[file,'--',*args])
    def studio(what,*args):blender(HERE/'studio.py',what,a.person,root,*args)
    def py(file,*args):proc([sys.executable,'-B',HERE/file,*args])
    for mode in a.actions:
        print('DV01',a.person,a.revision,mode,flush=True)
        if mode=='prepare':
            fixed=['--fixed',a.fixed.resolve()] if a.fixed else []
            if (root/'study.blend').exists():raise FileExistsError('Choose an empty version directory')
            studio('prepare','--source',source,'--rev',a.revision,*fixed)
        elif mode=='collect':studio('collect','--cache',mesh)
        elif mode=='markers':blender(HERE/'markers.py',root)
        elif mode=='inventory':py('inventory.py',root)
        elif mode=='audit':
            audit=DV/'qa/audit.py'
            extra=[]
            if (source/'source.blend').exists():
                blender(audit,source/'source.blend',root/'source-audit.json','--person',a.person)
                extra=['--source-report',root/'source-audit.json']
            blender(audit,root/'study.blend',root/'audit.json','--person',a.person,'--revision',a.revision,
                    '--readback',root/'readback.json',*extra)
        elif mode=='measure':py('measure.py',root,mesh)
        elif mode=='limits':py('limits.py',root,mesh)
        elif mode=='preview':
            studio('render','--cache',work/'draft','--views','head_q35','head_right','art_head','body_front',
                   'body_right','eyes','ear_rear_R','nose_q','feet_q','hand_R_front','--pixels',640,'--samples',9,'--resume')
        elif mode=='initial':
            studio('render','--cache',raw,'--views',*INITIAL,'--samples',16,'--resume')
        elif mode=='final':
            studio('render','--cache',raw,'--resume')
        elif mode=='priority':
            studio('render','--cache',raw,'--views',*INITIAL,'--resume')
        elif mode=='identity':
            opt=['--read',root/'render-points.json'] if (root/'render-points.json').exists() else []
            py('identity.py',root,raw,'--grid',work/'grid.png',*opt)
        else:raise ValueError(mode)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('person',choices=['M01','F01'])
    parser.add_argument('revision')
    parser.add_argument('study',type=Path)
    parser.add_argument('work',type=Path)
    parser.add_argument('actions',nargs='+',choices=['prepare','collect','markers','inventory','audit','measure',
                        'preview','initial','priority','final','identity','limits'])
    parser.add_argument('--threads',type=int,default=2)
    parser.add_argument('--fixed',type=Path)
    parser.add_argument('--source',type=Path)
    run(parser.parse_args())
