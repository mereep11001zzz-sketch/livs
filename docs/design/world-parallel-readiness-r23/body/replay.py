from run import *
out=[]
for case in ('raised','overload','withdrawal','unsupported'):
 p=O23/f'R23-{case}-120.json';expected=hashlib.sha256(p.read_bytes()).hexdigest();r=trial(120,case);actual=hashlib.sha256((json.dumps(r,separators=(',',':'),default=lambda x:x.item())+'\n').encode()).hexdigest();out.append(dict(case=case,expected=expected,actual=actual,match=expected==actual));(O23/f'R23-{case}-120-partial.json').unlink(missing_ok=True)
(O23/'R23-REPLAY.json').write_text(json.dumps(out,indent=2)+'\n');print(out,flush=True);assert all(x['match'] for x in out)
