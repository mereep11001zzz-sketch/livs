"""Frozen R15 comparator: effect receipt gated on position+permission, not duration (not implemented then)."""
import sys,pathlib,json
HERE=pathlib.Path(__file__).resolve().parent;P=HERE/'../../parallel-r15/cpu-ai';sys.path.insert(0,str(P.resolve()))
from verify_frontier_r15 import API,sha,jwrite
from verify_scheduler import add,act,effect,sched
lib=P/'liblivs_route_r15.so';a=API(lib.resolve());s=a.state();add(s,50,50,0,effect_required=1)
assert a.set_effect_permission(s.p,50,1,1)==0
pos,r=act(s,0,0,[0,0]);assert pos==50
assert a.can_effect(s.p,50,1)==0
before=sha(s.save());assert a.commit_effect(s.p,50,1,501)==0
result={'prior_archive_sha256':sha((P/'liblivs_route_r15.a').read_bytes()),'position':pos,'effect_status':effect(s,50),'schedule':sched(s),'before':before,'after':sha(s.save()),'clock_api_absent':not hasattr(a,'clock_sync'),'interpretation':'R15 receipt accepted without duration accounting; duration was not in R15 scope, not a false prior pass.'}
out=HERE/'FROZEN-R15-NO-DURATION.json'
if out.exists():assert json.loads(out.read_text())==result
else:jwrite(out,result)
print('Frozen R15 comparator exact.')
