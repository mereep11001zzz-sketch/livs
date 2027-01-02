import pathlib,json,hashlib,importlib.util,numpy as np
O25=pathlib.Path(__file__).resolve().parent;P24=O25.parents[1]/'parallel-r24/body';LOCK25=[]
def lock24(name):
 f=P24/name;sha=hashlib.sha256(f.read_bytes()).hexdigest();r=next(x for x in json.load(open(P24.parent/'PUBLICATION-MANIFEST.json'))['files'] if x['path']=='body/'+name)
 assert sha==r['sha256']==hashlib.sha256((P24.parent/'readback/restored/body'/name).read_bytes()).hexdigest()
 LOCK25.append(dict(path=str(f.relative_to(O25.parents[1])),bytes=f.stat().st_size,sha256=sha));return f
for x in ('model.py','solver.py','audit.py','TRACK-SUMMARY.json'):lock24(x)
spec=importlib.util.spec_from_file_location('locked_r24_model',P24/'model.py');M24=importlib.util.module_from_spec(spec);spec.loader.exec_module(M24)
for k in dir(M24):
 if not k.startswith('_') and k not in ('O25','P24','LOCK25','lock24','M24'):globals()[k]=getattr(M24,k)
END24={n:json.load(open(lock24(f'R24-move-{n}.json'))) for n in (120,240,480)}
assert all(x['completed'] and x['hold_pass'] and x['terminal_pass'] for x in END24.values())
START25={}
for n,r in END24.items():
 ph=next(x for x in r['phases'] if x['name']=='translate')
 h=ph['history'][n//2-1]
 START25[n]=dict(q=h['q'],v=h['v'],dx=h['table_next_dx_m'],prior_phase='translate',prior_k=h['k'],target_point=r['target_point_m'],prior_sha256=next(x['sha256'] for x in LOCK25 if x['path'].endswith(f'R24-move-{n}.json')),terminal_q=r['endpoint'])
END24={n:{k:r[k] for k in ('endpoint','velocity','completed','hold_pass','terminal_pass')} for n,r in END24.items()}
gc.collect()
