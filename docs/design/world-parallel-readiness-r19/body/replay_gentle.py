from run_v2 import *
n=120;case='gentle';p=O19/f'R19-{case}-{n}.json';expected=hashlib.sha256(p.read_bytes()).hexdigest();r=trial(n,case);actual=hashlib.sha256((json.dumps(r,indent=2,default=lambda x:x.item())+'\n').encode()).hexdigest();a=dict(case=case,expected=expected,actual=actual,match=expected==actual)
(O19/'R19-REPLAY-GENTLE.json').write_text(json.dumps(a,indent=2)+'\n');print(a,flush=True);assert a['match']
