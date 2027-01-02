from run_event import *
p=O20/'R20-event-120.json';r=trial(120,'event');a=hashlib.sha256((json.dumps(r,indent=2,default=lambda x:x.item())+'\n').encode()).hexdigest();b=hashlib.sha256(p.read_bytes()).hexdigest();x=dict(case='event',expected=b,actual=a,match=a==b);(O20/'R20-REPLAY-EVENT.json').write_text(json.dumps(x,indent=2)+'\n');print(x,flush=True);assert x['match']
