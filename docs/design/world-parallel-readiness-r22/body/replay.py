from run import *
out=[]
for case in ('far','unreachable','lateral-limit','low-cap'):
 p=O22/f'R22-{case}-120.json';expected=hashlib.sha256(p.read_bytes()).hexdigest();r=trial(120,case);actual=hashlib.sha256((json.dumps(r,separators=(',',':'),default=lambda x:x.item())+'\n').encode()).hexdigest();out.append(dict(case=case,expected=expected,actual=actual,match=expected==actual))
(O22/'R22-REPLAY.json').write_text(json.dumps(out,indent=2)+'\n');print(out,flush=True);assert all(x['match'] for x in out)
