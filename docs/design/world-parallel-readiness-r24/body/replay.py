from run import *
out=[]
for c in ('move','overload','withdrawal','unreachable'):
 f=O24/f'R24-{c}-120.json';expected=hashlib.sha256(f.read_bytes()).hexdigest();z=trial(120,c);actual=hashlib.sha256((json.dumps(z,separators=(',',':'),default=lambda x:x.item())+'\n').encode()).hexdigest();out.append(dict(case=c,expected=expected,actual=actual,match=expected==actual));(O24/f'R24-{c}-120-partial.json').unlink(missing_ok=True)
(O24/'R24-REPLAY.json').write_text(json.dumps(out,indent=2)+'\n');print(out,flush=True);assert all(x['match'] for x in out)
