"""Extract the dense profile and all interior fold candidates from one saved F01."""
from pathlib import Path
import hashlib
import sys

import bpy
import numpy as np

root=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(root))
from read_rows import extract
from occlusion import run

scene=bpy.context.scene
scene.frame_set(1)
if scene['person']!='F01' or scene['version'] not in ('DV01-06','DV01-07'):
    raise ValueError('F01 source')
rev=scene['version'][-2:]
camera,outdir=map(Path,sys.argv[sys.argv.index('--')+1:])
if not outdir.is_dir():raise FileNotFoundError(outdir)
dep=bpy.context.evaluated_depsgraph_get()
body=scene.objects['Body']
if not np.array_equal(np.asarray(body.matrix_world),np.eye(4)):raise ValueError('Body transform')
me=body.evaluated_get(dep).data
p=np.empty((len(me.vertices),3),np.float32)
me.vertices.foreach_get('co',p.ravel())
indices=np.empty(len(me.loops),np.int32)
me.loops.foreach_get('vertex_index',indices)
actual=dict(v=p.astype(float)*1000.,t=indices.reshape(-1,3))
dense=outdir/('r'+rev+'.npz')
events=outdir/('edges-'+rev+'.csv')
extract(actual,camera,rev,dense)
run(actual,camera,rev,dense,events)
print('F01 registered measurements read',rev,flush=True)
