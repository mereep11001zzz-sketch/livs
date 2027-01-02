from run import *
out=[]
for c in ('move','overload','withdrawal'):
 f=O25/f'R25-{c}-120.json';expected=hashlib.sha256(f.read_bytes()).hexdigest();z=trial(120,c);actual=hashlib.sha256((json.dumps(z,separators=(',',':'),default=lambda x:x.item())+'\n').encode()).hexdigest();out.append(dict(case=c,expected=expected,actual=actual,match=expected==actual));(pathlib.Path('/tmp')/f'livs-R25-{c}-120-partial.json').unlink(missing_ok=True)
(O25/'R25-REPLAY.json').write_text(json.dumps(out,indent=2)+'\n');print(out,flush=True);assert all(x['match'] for x in out)
