"""Run immutable R14 native ABI exact four-cell revoke/regrant negative."""
import sys,pathlib,json
HERE=pathlib.Path(__file__).resolve().parent;prior=HERE/'../../parallel-r14/cpu-ai'
sys.path.insert(0,str(prior.resolve()))
from verify_frontier_r14 import API,jwrite,sha
lib=prior/'liblivs_route_r14.so';a=API(lib.resolve());s=a.state()
assert s.set_task(20,(150,0),(100,0),1,100,10,1)==0
pos=0;rows=[]
for t in range(5):
 if t==2:assert s.permission(20,1,0)==0
 if t==3:assert s.permission(20,2,1)==0
 rc,d=s.decide(t,(pos,0),(150,0),4,1,[0,0,0,1]);assert rc==0;goal=s.active()[0];new=pos+d[0]*50
 assert s.feedback(t,d,1,abs(pos-goal)-abs(new-goal))==0
 pos=new;rows.append({'tick':t,'position':pos,'move':d,'task':s.task(),'state':sha(s.save())})
assert pos==50 and rows[3]['task'][1:3]==[2,9]
result={'lib_sha256':sha(lib.read_bytes()),'rows':rows,'final_position':pos,'regrant_still_paused':True}
assert json.dumps(result,sort_keys=True)==json.dumps(json.loads((HERE/'FROZEN-R14-REVOKE.json').read_text()),sort_keys=True)
print('Frozen R14 C ABI witness exact, regrant stuck at 50 mm.')
