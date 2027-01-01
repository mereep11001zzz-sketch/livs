"""Cross-track actual reader and authority refusal. Two engine routes, not gameplay."""
import json,hashlib,sqlite3,math
from pathlib import Path
P=Path(__file__).resolve().parent;W=P.parent;R=P.parents[1]/'parallel-r05'
J=lambda p:json.loads(p.read_text());H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
tests=[]
def ck(n,g,e):tests.append(dict(name=n,observed=g,expected=e,passed=g==e));assert g==e,n
A=J(W/'climate/TRACK-SUMMARY.json');B=J(W/'supply/TRACK-SUMMARY.json');C=J(W/'representative/TRACK-SUMMARY.json');D=J(W/'contract/TRACK-SUMMARY.json')
ck('prior originals',J(P/'PRIOR-LOCK.json')['originals'],1302)
ck('global atmosphere qualification',A['global_qualified'],False);ck('F06 qualified',A['f06_qualified_rows_produced'],0)
ck('long moving height gate remains failed',A['best_moving_height']['height_relative']>.025,True)
ck('no actual water',B['actual_eligible_m3'],0);ck('no actual source',B['qualified_sources'],0);ck('no F06 supply',B['F06_qualified'],False)
ck('no actual body',C['actual_body_actions'],0);ck('no actual body timing',C['actual_action_time_measured'],False);ck('child actual step',C['child_step_off_pass'],0);ck('grip actual',C['utensil_grip_verified'],False)
ck('no body measured',C['measured_LIVS_input_count'],0)
ck('actual local native cli witness',D['actual_native_W142'],True);ck('actual production auth',D['production_authorization'],False);ck('actual native gameplay',D['actual_gameplay'],False)
water=J(W/'supply/SOURCE-TO-SUPPLY.json');ck('60 source packets',len(water),60)
ks=set()
for r in water:
 k=(r['source_id'],r['month']);ck(str(k)+' unique',k not in ks,True);ks.add(k)
 ck(str(k)+' no source',[r['qualified_source'],r['actual_eligible_m3'],r['actual_supply']],[False,0,False]);ck(str(k)+' calendar',r['calendar'],'365-day')
 ck(str(k)+' actual forcing missing','actual atmospheric forcing' in r['missing_evidence'],True)
 ck(str(k)+' candidate nonnegative',r['candidate_m3']>=0 and math.isfinite(r['candidate_m3']),True)
scene=J(R/'root/SCENE-INPUT.json');native=J(P/'NATIVE-FIXTURE-RESULTS.json');body=J(W/'representative/R06-CANDIDATES.json')
ck('two separate actual engine adapter variants',sorted(x['variant'] for x in native['rows']),sorted(x['variant_id'] for x in scene['variants']))
old={q['seat_id']:q for v in scene['variants'] for q in v['seat_groups']}
paths={q['seat_id']:q for v in native['rows'] for q in v['routes']}
ck('all six route bindings',sorted(paths),sorted(old))
ck('3 robust, 3 unresolved',[sum(q['classification']=='ROBUST_CLEAR' for q in paths.values()),sum(q['classification']=='BOUNDARY_UNRESOLVED' for q in paths.values())],[3,3])
for q in body['adult']+body['child']:
 ck('same prior R05 profile '+q['seat'],q['profile'],old[q['seat']]['profile'])
 ck('route not physical '+q['seat'],paths[q['seat']]['actual_path_executed'],False)
for r in body['utensil']:ck('utensil ideal not grasp',r['actual_grasp'],False)
# W142 witness is a distinct FX01 asset: it can reserve synthetic seat, cannot prove seat geometry/meal.
Wit=J(W/'contract/evidence/witness.json');wdir=W/'contract/evidence/first'
for name,sha in Wit['files'].items():ck('W142 witness file '+name,H(wdir/name),sha)
ck('native witness actor',Wit['actor'],'liv:w131-aya');ck('native FX01 is not furniture',Wit['native_kind'],'FX01-door-and-move')
ck('witness cannot complete',Wit['physical_meal_evidence'],False)
ck('witness tick two',Wit['native_tick'],2)
ck('witness reopened exact',H(wdir/'state.txt'),H(W/'contract/evidence/reopen/state.txt'))
joined=[]
for v in scene['variants']:
 name=v['variant_id'];seat={x['actor']:x['entity_id'] for x in v['seat_groups']}
 q=next(x for x in native['rows'] if x['variant']==name);ck(name+' native part count',q['parts'],33)
 f=W/'contract/evidence'/(name+'.sqlite');c=sqlite3.connect('file:'+str(f.resolve())+'?mode=ro&immutable=1',uri=True)
 ck(name+' DB integrity',c.execute('pragma integrity_check').fetchone()[0],'ok')
 ck(name+' prior fixture authority seat ID',dict(c.execute('select actor,seat from authority')),seat)
 ck(name+' synthetic reserve no consumption',c.execute('select remaining from stock').fetchone()[0],3)
 nr=c.execute('select seq,cmd_id,command,result from event').fetchall();ck(name+' one synthetic event',len(nr),1)
 seq,cid,cmd,result=nr[0];cmd=json.loads(cmd);result=json.loads(result)
 ck(name+' actor binding',cmd['seat'],seat[Wit['actor']])
 ck(name+' fixture reservation only',result['code'],'RESERVED_FIXTURE')
 ck(name+' no actual effects',result['actual_gameplay'] is False and result['production_authorization'] is False,True)
 w=c.execute('select * from native_witness').fetchone()
 ck(name+' stored witness equals observed',json.loads(w[3]),Wit);ck(name+' event witness hash',cmd['native_witness_sha'],w[2])
 ck(name+' synthetic stock state',c.execute('select status from state').fetchone()[0],'RESERVED')
 c.close();joined.append({'variant':name,'furniture_engine_loader':True,'fixture_actor':Wit['actor'],'seat_id':cmd['seat'],'w142_native_asset_is_fx01':True,'native_fixture_witness_only':True,'synthetic_reserve_event':1,'actual_meal_consumed':0})
out=dict(scope='cross check two separate native entry points and actual synthetic authority database; no actual gameplay or meal proof',joined=joined,checks=tests,passed=len(tests),failed=0,actual_body_actions=0,actual_supply=False,production_authorization=False)
(P/'JOIN-R06.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print('R06 cross',len(tests),'pass')
