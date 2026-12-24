"""Read-only tool inventory. No runtime models or games."""
import json
from pathlib import Path as P
import os
import subprocess as sp
import platform
import sys
import PIL
import numpy
import scipy
from packs import REPO

def run(*args):
    return sp.check_output(args,text=True,stderr=sp.DEVNULL).splitlines()[0]
tools=REPO/'tools/cloud/mcp/server.py'
requests=[dict(jsonrpc='2.0',method='initialize',params={'protocolVersion':'2025-06-18'},id=1),
          dict(jsonrpc='2.0',method='tools/list',id=2)]
out=sp.check_output([sys.executable,tools],input=''.join(json.dumps(x)+'\n' for x in requests),text=True)
init,response=(json.loads(line)['result'] for line in out.splitlines())
print(json.dumps(dict(os=platform.freedesktop_os_release()['PRETTY_NAME'],kernel=platform.release(),
    cpu=next(x.split(':',1)[1].strip() for x in P('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name')),
    affinity_cpus=len(os.sched_getaffinity(0)),cpu_max=P('/sys/fs/cgroup/cpu.max').read_text().strip(),
    memory_limit_bytes=int(P('/sys/fs/cgroup/memory.max').read_text()),
    gpu_device_nodes=sorted(str(p) for m in ('nvidia*','dri/renderD*') for p in P('/dev').glob(m)),
    git=run('git','--version'),blender=run('blender','--version'),codex=run('codex','--version'),
    bubblewrap=run('bwrap','--version'),compiler=run('c++','--version'),python=platform.python_version(),
    numpy=numpy.__version__,scipy=scipy.__version__,pillow=PIL.__version__,
    mcp=init,tools=[t['name'] for t in response['tools']]),indent=2))
