import pathlib,json,hashlib
D=pathlib.Path(__file__).parent;a=json.load(open(D/'R26-AUGMENTED18.json'));b=json.load(open(D/'R26-AUGMENTED18-ALLSETS.json'));out=[]
for x,y in zip(a,b):
 r=y['result'];a0=x['result'];rows=r['all_active_sets'];names=[tuple(z['active_points']) for z in rows];ok=len(rows)==256 and len(set(names))==256 and sum(z['admissible'] for z in rows)==r['candidate_count']==1 and r['selected']==a0['selected'] and r['rejected_count']==255
 out.append(dict(n=x['n'],records=len(rows),unique=len(set(names)),admissible=sum(z['admissible'] for z in rows),selected_exact=r['selected']==a0['selected'],pass_=ok))
assert len(out)==3 and all(x['pass_'] for x in out)
(D/'R26-ALLSETS-CHECK.json').write_text(json.dumps(dict(rows=out,source_sha256=hashlib.sha256((D/'R26-AUGMENTED18-ALLSETS.json').read_bytes()).hexdigest()),indent=2)+'\n');print(out,flush=True)
