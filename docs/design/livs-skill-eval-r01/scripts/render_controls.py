"""Generate actual manual-test controls from prescribed geometrical corruptions only."""
import json
import sys
from pathlib import Path as P
import subprocess as sp

ROOT=P(__file__).resolve().parents[1]
if '--' in sys.argv:
    sys.path.insert(0,str(ROOT/'inputs/form'))
    from capture import render,SETTINGS
    src,dest=sys.argv[sys.argv.index('--')+1:]
    v,f=json.loads(P(src).read_text())
    camera=json.loads((ROOT/'judge/form/hidden.json').read_text())
    cfg=dict(SETTINGS)
    cfg['views']={'front':cfg['views']['front'],'right':cfg['views']['right'],'dawn':camera['dawn']}
    render(v,f,cfg,P(dest))
else:
    from geometry import load_mesh
    from test_geometry import negatives
    import tempfile
    parent=P(sys.argv[1]).resolve()
    parent.mkdir(parents=True,exist_ok=False)
    for name,v,f in negatives(*load_mesh(ROOT/'judge/form/truth/mesh.json')):
        if name=='flipped_face':
            continue
        with tempfile.TemporaryDirectory() as tmp:
            path=P(tmp)/'shape.json'
            path.write_text(json.dumps((v.tolist(),f.tolist()),allow_nan=False))
            run=sp.run(['blender','-b','--factory-startup','--threads','4','--disable-autoexec',
                         '--python-exit-code','1','--python',str(P(__file__).resolve()),'--',str(path),str(parent/name)],
                        stdout=sp.PIPE,stderr=sp.STDOUT,text=True,timeout=180)
            if run.returncode:
                raise RuntimeError(run.stdout[-1000:])
            print(name,flush=True)
            for line in run.stdout.splitlines():
                if line.startswith(('VIEW','Time:','Blender 4.','Blender quit')):
                    print(line,flush=True)
