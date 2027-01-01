"""Independent cross-lane links from immutable physics rows, actual scene ledger and observed-only route."""
from pathlib import Path
import csv,json,hashlib,statistics,sys,math
P=Path(__file__).resolve().parent;B=P.parent;older=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else P.parents[1]/'parallel-r10'
def load(p):return json.loads(p.read_text())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
checks=[]
def ck(n,x,d=None):checks.append({'name':n,'passed':bool(x),'detail':d});assert x,n
def poses(p,selector,key):
 return {tuple(int(r[x]) for x in key):r for r in csv.DictReader(p.open()) if selector(r)}
phys10=poses(older/'cpu-physics/results/pose.csv',lambda r:r['mode']=='0' and r['phase']=='continuous',('tick','body'))
phys13=poses(B/'cpu-physics/results/native-pose.csv',lambda r:r['phase']=='continuous',('duration','tick','body'))
cols=('x_mm','y_mm','z_mm','qx','qy','qz','qw')
scenes=[];profiles={};route_counts={};routes={};maxphys=600
for l in sorted((B/'contract/evidence').glob('*/render-ledger.tsv')):
 d=l.parent;tr=d/'trace.jsonl';st=d/'render-stats.json'
 if not tr.exists() or not st.exists():continue
 stats=load(st);ledger=list(csv.DictReader(l.open(),delimiter='\t'));trace=[json.loads(x) for x in tr.read_text().splitlines()]
 if not ledger or int(ledger[0]['tick'])!=0 or 'body3_id' not in ledger[0] or not trace:continue
 dur=max((r['held_control'][2]+1 for r in trace if r.get('held_control',[0,0,0])[2]>0),default=0)
 if dur not in (0,120,260,270):continue
 n=d.name;scenes.append(n);seq=[int(r['tick']) for r in ledger]
 def expected(t,b):return (phys10[t,b] if b<2 else phys13[dur,t,b-2])
 ck(n+' committed ticks sequential',seq==list(range(seq[-1]+1)),len(seq))
 ck(n+' physical body IDs stable',all(len({r[f'body{b}_id'] for r in ledger})==1 for b in range(4)))
 # Audit every tick up to independent reference horizon. No extrapolation or invented sample.
 ck(n+' independent exact four pose ledger',all(all(float(r[f'body{b}_{k}'])==float(expected(int(r['tick']),b)[k]) for b in range(4) for k in cols) for r in ledger if int(r['tick'])<=maxphys),min(len(seq),maxphys+1)*4)
 ck(n+' independent exact four trace poses',all(all(float(v)==float(expected(r['tick'],b)[k]) for b,o in enumerate(r['bodies']) for v,k in zip(o['pose'],cols)) for r in trace if r['tick']<=maxphys),sum(r['tick']<=maxphys for r in trace))
 ck(n+' same physics tick',all(r['tick']==r['physics_tick'] for r in trace))
 ck(n+' request feedback count equality',all(r['decisions']==r['feedbacks'] for r in trace))
 if stats.get('validation'):ck(n+' validation RGB/depth exact',all(stats[k]==0 for k in ('color_diff','depth_diff','native_diff')),stats['frames'])
 rts=[r for r in trace if r.get('route')]
 if rts:
  ck(n+' one target without waypoint injection',len({tuple(r['route']['target']) for r in rts})==1)
  ck(n+' observation cadence',all(r['route']['tick']+1==r['tick'] for r in rts))
  ck(n+' raw observation bytes',all(digest(d/'grids'/f"{r['route']['grid_hash']}.bin")==r['route']['grid_hash'] for r in rts))
  ck(n+' model hash chain',all(a['route']['model_after']==b['route']['model_before'] for a,b in zip(rts,rts[1:])))
  ck(n+' final route checkpoint',rts[-1]['route']['model_after']==digest(d/'route.bin'))
  ck(n+' observed class integrity and hidden retention',all((lambda g,a:g.count(2)==a['unknown']>0 and len(g)-g.count(2)==a['known'] and not (set(g)-{0,1,2}))((d/'grids'/f"{r['route']['grid_hash']}.bin").read_bytes(),r['route']) for r in rts))
  ck(n+' every committed movement equals requested grid step or stays upon rejection',all((tuple(r['player'])==(tuple(a+b*50 for a,b in zip(r['route']['observer'],r['route']['direction'])) if r['route']['committed'] else tuple(r['route']['observer']))) for r in rts))
  route_counts[n]=dict(decisions=len(rts),arrival_tick=trace[-1]['arrival_tick'],moved=trace[-1]['moved'],blocked=trace[-1]['blocked'],waited=trace[-1]['waited'],min_unknown=min(r['route']['unknown'] for r in rts),duration=dur,final=trace[-1]['player'])
  routes[n]=rts
 tf=d/'timing.csv'
 if tf.exists():
  t=list(csv.DictReader(tf.open()));ck(n+' timed commits',len(t)==seq[-1],len(t))
  def metrics(v):return dict(mean_ms=statistics.mean(v),median_ms=statistics.median(v),p95_ms=sorted(v)[math.ceil(.95*len(v))-1],max_ms=max(v),count=len(v))
  profiles[n]=dict(wall=metrics([float(r['total_wall_ms']) for r in t]),cpu=metrics([float(r['total_cpu_ms']) for r in t]),render_cpu=metrics([float(r['render_cpu_ms']) for r in t]),validation=stats.get('validation'),cadence=stats.get('cadence'),detail=stats.get('detail'),camera=stats.get('camera'),renderer=stats.get('renderer'),router_full=stats['router_full'],router_candidate=stats['router_candidate'])
for n in ('A-alt78','A-stationary','hidden-moving','hidden-stationary','initial-260-no-scan','unknown-block'):
 ck('exists '+n,n in route_counts)
ck('actual dynamic arrives at intended goal',route_counts['A-alt78']['arrival_tick']==288 and route_counts['A-alt78']['final']==[7150,1400])
ck('unchanged stationary case never arrives',route_counts['A-stationary']['arrival_tick']==-1)
ck('initial 260 negative preserved',route_counts['initial-260-no-scan']['arrival_tick']==-1)
h1,h2=routes['hidden-moving'],routes['hidden-stationary']
ck('actual occluded pose differs but route rows equal',len(h1)==len(h2)==300 and all(a['route']==b['route'] for a,b in zip(h1,h2)) and h1[-1]['bodies'][3]['pose']!=h2[-1]['bodies'][3]['pose'],len(h1))
u=routes['unknown-block'];ck('actual closed door produces physical rejection',route_counts['unknown-block']['blocked']==1 and route_counts['unknown-block']['moved']==0 and sum(not r['route']['committed'] for r in u)==1)
for target,title in [(B/'cpu-ai/liblivs_route_r13.a','AI archive'),(B/'cpu-physics/build/liblivs_physics_bridge.a','Jolt bridge archive')]:
 candidates=[p for p in (B/'contract').rglob(target.name) if p.is_file()]
 ck('native exact '+title,bool(candidates) and any(digest(f)==digest(target) for f in candidates))
h=B/'contract/w142-r13/src/r13_render.hpp';candidates=list((B/'cpu-render/src').glob('*.hpp'))
ck('native exact E2 header',any(digest(h)==digest(f) for f in candidates))
los=[load(p) for p in sorted((B/'contract/evidence').glob('los-*.json'))]
ck('independent D LOS 2112 raw observation grids, zero unknown truth leakage',sum(x['PASS'] for x in los)==2112 and all(x['FAIL']==0 and x['unknown_truth_leak_cells']==0 and x['observer_heading_mismatch']==0 for x in los),sum(x['PASS'] for x in los))
main=load(B/'cpu-ai/NATIVE-final-main.json')
ck('E1 native main trace byte SHA',main['trace_sha256']==digest(B/'contract/evidence/A-alt78/trace.jsonl'))
ck('E1 native main route byte SHA',main['route_sha256']==digest(B/'contract/evidence/A-alt78/route.bin'))
all_ai=load(B/'cpu-ai/TRACK-SUMMARY.json')
native_ai=all_ai['native_final']
ck('E1 independent five native cases all pass',sum(x['checks'] for x in native_ai.values())==24195 and all(not x['failures'] and x['geometry_cell_mismatches']==0 for x in native_ai.values()),sum(x['geometry_cells_compared'] for x in native_ai.values()))
ck('E1 actual same-class retry not yet qualified',all_ai['native_same_class_retry_success'] is False)
e2=load(B/'cpu-render/TRACK-SUMMARY.json')
ck('E2 actual 3316 validated frames exact, independent 156 outputs',e2['actual_validated_frames']==3316 and e2['actual_rgb_depth_difference']==0 and e2['native_independent_exact_outputs']==156)
out=dict(checks=checks,pass_count=len(checks),scenes=scenes,profile=profiles,route=route_counts,production_authorization=False,note='Independent physical pose comparisons to600 ticks, live visible/unknown evidence, native authority rejection, matched hidden controls. Synthetic temporal retry and native replan separate.')
(P/'CROSS-VERIFY.json').write_text(json.dumps(out,indent=2)+'\n');print('cross checks',len(checks),route_counts)
