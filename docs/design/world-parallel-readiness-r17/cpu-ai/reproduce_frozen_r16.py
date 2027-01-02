"""Frozen R16 comparator: half-open strict window (no civil occurrence policy yet)."""
import pathlib,sys,json
H=pathlib.Path(__file__).resolve().parent;P=H/'../../parallel-r16/cpu-ai'
sys.path.insert(0,str(P.resolve()))
from verify_frontier_r16 import API,sha,jwrite
from verify_scheduler import add,sched,effect
from verify_clock import act,sync,window,clock
a=API((P/'liblivs_route_r16.so').resolve());s=a.state();close=5832828000;origin=close-925
assert a.clock_bind(s.p,0,origin)==0;add(s,4,0,0,20,effect_required=1)
assert a.set_window(s.p,4,close-120*185,close,120,71)==0
assert a.set_effect_permission(s.p,4,1,1)==0;act(s,0,0,[0,0]);sync(s,33);assert a.begin_effect(s.p,4,33)==0
for t in range(33,37):sync(s,t);assert a.effect_step(s.p,4,t,1)==0
sync(s,39);assert window(s,4)[4]==0 and a.effect_step(s.p,4,39,1)!=0 and a.commit_effect(s.p,4,39,404)!=0
r={'archive_sha256':sha((P/'liblivs_route_r16.a').read_bytes()),'clock':clock(s),'window':window(s,4),'effect':effect(s,4),'schedule':sched(s),'scope':'R16 strict window preserved; civil occurrence policy absent by design'}
fn=H/'FROZEN-R16-STRICT.json'
if fn.exists():assert json.loads(fn.read_text())==r
else:jwrite(fn,r)
print('R16 frozen strict comparator exact')
