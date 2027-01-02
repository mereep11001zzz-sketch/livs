import pathlib,json,hashlib,importlib.util,numpy as np
O26=pathlib.Path(__file__).resolve().parent;P25=O26.parents[1]/'parallel-r25/body';LOCK26=[]
def lock25(name):
 f=P25/name;sha=hashlib.sha256(f.read_bytes()).hexdigest();r=next(x for x in json.load(open(P25.parent/'PUBLICATION-MANIFEST.json'))['files'] if x['path']=='body/'+name)
 assert sha==r['sha256']==hashlib.sha256((P25.parent/'readback/restored/body'/name).read_bytes()).hexdigest()
 LOCK26.append(dict(path=str(f.relative_to(O26.parents[1])),bytes=f.stat().st_size,sha256=sha));return f
for x in ('model.py','solver.py','audit.py','TRACK-SUMMARY.json'):lock25(x)
spec=importlib.util.spec_from_file_location('locked_r25_model',P25/'model.py');M25=importlib.util.module_from_spec(spec);spec.loader.exec_module(M25)
for k in dir(M25):
 if not k.startswith('_') and k not in ('O26','P25','LOCK26','lock25','M25'):globals()[k]=getattr(M25,k)
END25={n:json.load(open(lock25(f'R25-move-{n}.json'))) for n in (120,240,480)}
assert all(x['completed'] and x['hold_pass'] and x['terminal_pass'] for x in END25.values())
START26={}
for n,r in END25.items():
 ph=next(x for x in r['phases'] if x['name']=='lowerRecontact');k=next(e['k'] for e in r['events'] if e['type']=='activation')
 assert k>0 and not ph['history'][k-1]['active']
 h=ph['history'][k-1];a=ph['history'][k]
 START26[n]=dict(q=h['q'],v=h['v'],k=k,prior_gap=h['actual_gap_min_m'],dx=h['table_next_dx_m'],target=r['target_point_m'],edge=r['edge_target'][0],prior_sha256=next(x['sha256'] for x in LOCK26 if x['path'].endswith(f'R25-move-{n}.json')),base=START25[n]['terminal_q'],old_impact_q=a['q'],old_impact_v=a['v'],previous_hold_q=next(x for x in r['phases'] if x['name']=='hover')['endpoint'])
END25={n:{k:r[k] for k in ('endpoint','velocity','completed','hold_pass','terminal_pass')} for n,r in END25.items()}
gc.collect()
