"""Produce one editable original in an empty destination, with its time receipt."""
import argparse, os, json, sys, subprocess, tempfile, time
from pathlib import Path
from hashlib import sha256

SRC=Path(__file__).resolve().parent
ENV=dict(os.environ,OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1",PYTHONDONTWRITEBYTECODE="1")
BLENDER=["blender","-b","--factory-startup","--disable-autoexec","-t","4","--python-exit-code","1","-P"]


def build(method,stage,target):
    target=Path(target).resolve()
    target.mkdir(parents=True,exist_ok=True)
    out=target/(method+'.blend')
    timings={}
    if out.exists() or out.with_suffix(".json").exists():
        raise FileExistsError(out)
    with tempfile.TemporaryDirectory(dir=target,prefix='.staging-') as scratch:
        inp=Path(scratch)/'generated.npz'
        for key,cmd in [('controls',[sys.executable,'-B',SRC/'prepare.py',method,stage,inp]),
                        ('blender',BLENDER+[SRC/'assemble.py','--',inp,out])]:
            start=time.monotonic()
            subprocess.run(cmd,env=ENV,check=True)
            timings[key]=round(time.monotonic()-start,3)
    metrics=dict(method=method,stage=stage,elapsed_s=timings,bytes=out.stat().st_size,
                 sha256=sha256(out.read_bytes()).hexdigest())
    out.with_suffix('.json').write_text(json.dumps(metrics,indent=2)+'\n')
    return out


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('method',choices=['A','B'])
    p.add_argument('stage',choices=['base','revised'])
    p.add_argument('out',type=Path)
    args=p.parse_args()
    build(args.method,args.stage,args.out)
