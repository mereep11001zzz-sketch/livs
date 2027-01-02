from run import *
results=[]
for case in ('selected','tilted-negative'):
 p=O19/f'R19-{case}-120.json';expected=hashlib.sha256(p.read_bytes()).hexdigest();r=trial(120,case);actual=hashlib.sha256((json.dumps(r,indent=2,default=lambda x:x.item())+'\n').encode()).hexdigest();results.append(dict(case=case,expected=expected,actual=actual,match=expected==actual))
(O19/'R19-REPLAY.json').write_text(json.dumps(results,indent=2)+'\n');print(results,flush=True);assert all(x['match'] for x in results)
