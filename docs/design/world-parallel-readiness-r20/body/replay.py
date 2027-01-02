import pathlib,sys,json,hashlib,importlib
D=pathlib.Path(__file__).parent;out=[]
for mod,case in (('run','wrong-edge'),('run','inclined'),('run_unload','unload')):
 p=D/f'R20-{case}-120.json'
 if not p.exists():continue
 m=importlib.import_module(mod);expected=hashlib.sha256(p.read_bytes()).hexdigest();r=m.trial(120,case);actual=hashlib.sha256((json.dumps(r,indent=2,default=lambda x:x.item())+'\n').encode()).hexdigest();out.append(dict(case=case,expected=expected,actual=actual,match=actual==expected))
(D/'R20-REPLAY.json').write_text(json.dumps(out,indent=2)+'\n');print(out,flush=True);assert all(x['match'] for x in out)
