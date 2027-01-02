import pathlib,json,hashlib,importlib.util,numpy as np
O24=pathlib.Path(__file__).resolve().parent;P23=O24.parents[1]/'parallel-r23/body';LOCK24=[]
def lock23(name):
 f=P23/name;sha=hashlib.sha256(f.read_bytes()).hexdigest();r=next(x for x in json.load(open(P23.parent/'PUBLICATION-MANIFEST.json'))['files'] if x['path']=='body/'+name)
 assert sha==r['sha256']==hashlib.sha256((P23.parent/'readback/restored/body'/name).read_bytes()).hexdigest()
 LOCK24.append(dict(path=str(f.relative_to(O24.parents[1])),bytes=f.stat().st_size,sha256=sha));return f
for x in ('model.py','solver.py','audit.py','R23-CHAIN-CHECK.json','TRACK-SUMMARY.json'):lock23(x)
spec=importlib.util.spec_from_file_location('locked_r23_model',P23/'model.py');M23=importlib.util.module_from_spec(spec);spec.loader.exec_module(M23)
for k in dir(M23):
 if not k.startswith('_') and k not in ('O24','P23','LOCK24','lock23','M23'):globals()[k]=getattr(M23,k)
END23={n:json.load(open(lock23(f'R23-raised-{n}.json'))) for n in (120,240,480)}
assert all(x['completed'] and x['hold_pass'] and x['terminal_pass'] for x in END23.values())
END23={n:{k:r[k] for k in ('endpoint','velocity','completed','hold_pass','terminal_pass')} for n,r in END23.items()}
gc.collect()
def fixture24(dx=0.,nextdx=None,case='move'):
 f=fixture23('raised')
 f['obstacles']=[[(name,a+np.array([dx,0,0]),b+np.array([dx,0,0])) if name.startswith('table/') else (name,a,b) for name,a,b in o] for o in f['obstacles']]
 f['x_bounds']=[x+dx for x in f['x_bounds']]
 f['dx']=dx;f['nextdx']=dx if nextdx is None else nextdx;f['delta']=f['nextdx']-dx
 return f
