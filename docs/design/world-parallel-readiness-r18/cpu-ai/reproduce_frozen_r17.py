"""Compare immutable R17: occurrence/permission/duration/receipt yes, object/baseline binding absent."""
import pathlib,sys,json
H=pathlib.Path(__file__).resolve().parent;P=H/'../../parallel-r17/cpu-ai';sys.path.insert(0,str(P.resolve()))
from verify_frontier_r17 import API,sha,jwrite
from verify_scheduler import add,sched,effect
from verify_clock import act,sync,window,clock
from verify_occurrence import setocc,occ
a=API((P/'liblivs_route_r17.so').resolve());s=a.state();origin=5832827075
assert a.clock_bind(s.p,0,origin)==0;add(s,1,0,0,20,effect_required=1)
assert setocc(s,1,170001,[2301,12,31,23,58,0],[2302,1,1,0,0,0],policy=1,duration=48,grace=1200)==0
assert a.set_effect_permission(s.p,1,1,1)==0;act(s,0,0,[0,0]);sync(s,33);assert a.begin_effect(s.p,1,33)==0
assert a.effect_step(s.p,1,33,1)==0;sync(s,34);assert a.effect_step(s.p,1,34,1)==0;sync(s,35)
assert a.commit_effect(s.p,1,35,555)==0
r={'archive_sha256':sha((P/'liblivs_route_r17.a').read_bytes()),'occurrence':occ(s,1),'clock':clock(s),'window':window(s,1),'effect':effect(s,1),'schedule':sched(s),'object_binding_api_absent':not hasattr(a,'begin_bound'),'scope':'R17 actual native caller supplied physical evidence, C ABI itself did not bind object/grant/lease/baseline token; this was outside its scope'}
fn=H/'FROZEN-R17-NO-BINDING.json'
if fn.exists():assert json.loads(fn.read_text())==r
else:jwrite(fn,r)
print('R17 frozen comparator exact')
