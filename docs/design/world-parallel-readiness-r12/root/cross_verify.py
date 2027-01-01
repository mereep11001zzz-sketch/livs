from pathlib import Path
import csv,json,hashlib,statistics,sys,math
P=Path(__file__).resolve().parent;B=P.parent;older=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else P.parents[1]/'parallel-r10'
def load(p):return json.loads(p.read_text())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
checks=[]
def req(name,cond,detail=None):
 checks.append(dict(name=name,passed=bool(cond),detail=detail));assert cond,name
def poses(p,profile=None):
 d={}
 for r in csv.DictReader(p.open()):
  if r['mode']=='0' and r['phase']=='continuous' and (profile is None or int(r['profile'])==profile):d[int(r['tick']),int(r['body'])]=r
 return d
phys10=poses(older/'cpu-physics/results/pose.csv');phys12=poses(B/'cpu-physics/results/pose.csv',2);no_command=poses(B/'cpu-physics/results/pose.csv',1)
cols=('x_mm','y_mm','z_mm','qx','qy','qz','qw')
def expected(t,b):return (phys10 if b<2 else physical_case)[t,b%2]
scenes=[];profiles={};route_counts={}
for l in sorted((B/'contract/evidence').glob('*/render-ledger.tsv')):
 d=l.parent;tr=d/'trace.jsonl';st=d/'render-stats.json'
 if not tr.exists() or not st.exists():continue
 stats=load(st)
 if 'router_candidate' not in stats:continue  # R12 only
 ledger=list(csv.DictReader(l.open(),delimiter='\t'));trace=[json.loads(x) for x in tr.read_text().splitlines()]
 if not ledger or int(ledger[0]['tick'])!=0 or 'body3_id' not in ledger[0]:continue
 n=d.name
 # A proxy-command test must use same input sequence for comparison. Other negative cases kept separate.
 if any(r.get('held_control',[0,0,0])==[1000,0,119] for r in trace):physical_case=phys12
 elif n=='B-full-test-room':physical_case=no_command
 else:continue
 scenes.append(n);seq=[int(r['tick']) for r in ledger]
 req(n+' shared committed tick sequence',seq==list(range(seq[-1]+1)),len(seq))
 req(n+' four Jolt IDs persist',all(len({r[f'body{b}_id'] for r in ledger})==1 for b in range(4)))
 req(n+' four independent pose rows match actual renderer ledger',all(all(float(r[f'body{b}_{k}'])==float(expected(int(r['tick']),b)[k]) for b in range(4) for k in cols) for r in ledger),len(seq)*4)
 req(n+' physics step exact tick',all(r['tick']==r['physics_tick'] for r in trace),len(trace))
 req(n+' four Jolt traces independent poses match',all(all(float(v)==float(expected(r['tick'],b)[k]) for b,o in enumerate(r['bodies']) for v,k in zip(o['pose'],cols)) for r in trace),len(trace))
 req(n+' decision/feedback count same',all(r['decisions']==r['feedbacks'] for r in trace))
 if stats.get('validation'):
  req(n+' validation RGB/depth exact',all(stats[k]==0 for k in ('color_diff','depth_diff','native_diff')),stats.get('frames'))
 route=[r for r in trace if r.get('route')]
 if route:
  req(n+' one final target without intermediate goals',len({tuple(r['route']['target']) for r in route})==1)
  req(n+' observation and feedback cadence',all(r['route']['tick']+1==r['tick'] for r in route))
  req(n+' each observation grid bytes hash exact',all(digest(d/'grids'/f"{r['route']['grid_hash']}.bin")==r['route']['grid_hash'] for r in route))
  req(n+' route model hashes chained',all(x['route']['model_after']==y['route']['model_before'] for x,y in zip(route,route[1:])))
  req(n+' final route state bytes',route[-1]['route']['model_after']==digest(d/'route.bin'))
  # An explicit negative assertion: not one observation ever contains the full truth map.
  req(n+' every observation retains unknown cells',all(r['route']['unknown']>0 for r in route))
  req(n+' observation class counts faithful',all((lambda g,a: g.count(2)==a['unknown'] and len(g)-g.count(2)==a['known'] and not (set(g)-{0,1,2}))((d/'grids'/f"{x['route']['grid_hash']}.bin").read_bytes(),x['route']) for x in route))
  route_counts[n]=dict(decisions=len(route),arrival_tick=trace[-1]['arrival_tick'],moved=trace[-1]['moved'],blocked=trace[-1]['blocked'],minimum_unknown=min(x['route']['unknown'] for x in route),max_occluded=max(x['route']['occluded'] for x in route))
 t=d/'timing.csv'
 if t.exists():
  timing=list(csv.DictReader(t.open()));allwall=[float(r['total_wall_ms']) for r in timing];cpu=[float(r['total_cpu_ms']) for r in timing]
  req(n+' every tick timed',len(timing)==seq[-1],len(timing))
  def metrics(v):return dict(mean_ms=statistics.mean(v),median_ms=statistics.median(v),p95_ms=sorted(v)[math.ceil(.95*len(v))-1],max_ms=max(v),count=len(v))
  profiles[n]=dict(wall=metrics(allwall),cpu=metrics(cpu),validation=stats.get('validation'),cadence=stats.get('cadence'),detail=stats.get('detail'),camera=stats.get('camera'),renderer=stats.get('renderer'),router_full=stats['router_full'],router_candidate=stats['router_candidate'])
req('actual R12 native scenes checked',bool(scenes),scenes)
for target,title in [(B/'cpu-ai/liblivs_route_r12.a','route archive'),(B/'cpu-physics/build/liblivs_physics_bridge.a','Jolt bridge archive')]:
 candidates=[p for p in (B/'contract').rglob(target.name) if p.is_file()]
 req('native exact '+title,bool(candidates) and any(digest(f)==digest(target) for f in candidates))
# Selected adaptive header must be byte-identical to E2 source delivered.
h=B/'contract/w142-r12/src/r12_render.hpp'
candidates=list((B/'cpu-render/src').glob('*.hpp'))
req('native selected E2 header exact',any(digest(h)==digest(f) for f in candidates))
native=load(B/'cpu-ai/TRACK-SUMMARY.json')['native']
native_d=B/'contract/evidence/A-alt78'
req('E1 exact actual native trace SHA',digest(native_d/'trace.jsonl')==native['trace_sha256'])
req('E1 exact actual native route state SHA',digest(native_d/'route.bin')==native['route_sha256'])
req('E1 independent geometry every raw cell',native['geometry_cell_mismatches']==0 and native['geometry_cells_compared']==9996000)
los=load(B/'contract/evidence/los-independent.json')
req('D independent LOS 400/400, no hidden truth',los['PASS']==400 and los['FAIL']==0 and los['unknown_truth_leak_cells']==0)
out=dict(checks=checks,pass_count=len(checks),scenes=scenes,profile=profiles,route=route_counts,production_authorization=False,note='R12 independent E3 and R10 body pose comparison keyed to exact input; F07 observed-only class counts and artifact linking. Separate D geometric oracle and E1 independent planner checks.')
(P/'CROSS-VERIFY.json').write_text(json.dumps(out,indent=2)+'\n');print('cross checks',len(checks),scenes,route_counts)
