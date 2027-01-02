"""Cross-lane audit on actual native state, frozen independent backend and epistemic/task traces."""
from pathlib import Path
import json,csv,hashlib,math,statistics,sys
P=Path(__file__).resolve().parent;B=P.parent;older=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else P.parents[1]/'parallel-r10'
def load(p):return json.loads(p.read_text())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
checks=[]
def ck(n,x,d=None):checks.append({'name':n,'passed':bool(x),'detail':d});assert x,n
def poses(p,selector,key):
 return {tuple(r[x] if x=='case' else int(r[x]) for x in key):r for r in csv.DictReader(p.open()) if selector(r)}
phys10=poses(older/'cpu-physics/results/pose.csv',lambda r:r['mode']=='0' and r['phase']=='continuous',('tick','body'))
phys14=poses(B/'cpu-physics/results/pose.csv',lambda r:r['phase']=='continuous',('case','tick','body'))
cols=('x_mm','y_mm','z_mm','qx','qy','qz','qw')
profiles={};routes={};summary={};scenes=[]
for l in sorted((B/'contract/evidence').glob('*/render-ledger.tsv')):
 d=l.parent;tr=d/'trace.jsonl';st=d/'render-stats.json'
 if not tr.exists() or not st.exists():continue
 stats=load(st);ledger=list(csv.DictReader(l.open(),delimiter='\t'));trace=[json.loads(x) for x in tr.read_text().splitlines() if x.strip()]
 if not ledger or int(ledger[0]['tick'])!=0 or 'body3_id' not in ledger[0] or not trace or 'task' not in trace[-1]:continue
 n=d.name;scenes.append(n)
 pushes=[(x['tick'],x['held_control']) for x in trace if x['action']=='proxy' and x['held_control'][2]>0]
 # Independent inputs are specified in profiles.tsv, never inferred from observed pose.
 cases={(): 'D-noinput',((1,119),):'D-paused',((1,119),(241,169)):'D-resumed',((1,259),):'D-single260',((1,269),):'D-single270'}
 key=tuple((t,c[2]) for t,c in pushes)
 ck(n+' specified independent control timeline',key in cases,key);case=cases[key]
 ck(n+' committed tick sequence', [int(r['tick']) for r in ledger]==list(range(int(ledger[-1]['tick'])+1)),len(ledger))
 ck(n+' stable physical IDs',all(len({r[f'body{b}_id'] for r in ledger})==1 for b in range(4)))
 def exp(t,b):return phys10[t,b] if b<2 else phys14[case,t,b-2]
 def maxref(b):return 600 if b<2 else 1000
 ck(n+' independent pose comparison ledger',all(all(float(r[f'body{b}_{k}'])==float(exp(int(r['tick']),b)[k]) for b in range(4) if int(r['tick'])<=maxref(b) for k in cols) for r in ledger),sum(sum(int(r['tick'])<=maxref(b) for b in range(4)) for r in ledger))
 ck(n+' independent pose comparison trace',all(all(float(v)==float(exp(r['tick'],b)[k]) for b,o in enumerate(r['bodies']) if r['tick']<=maxref(b) for v,k in zip(o['pose'],cols)) for r in trace),sum(sum(r['tick']<=maxref(b) for b in range(4)) for r in trace))
 ck(n+' shared physical tick',all(r['tick']==r['physics_tick'] for r in trace))
 ck(n+' decisions = feedback',all(r['decisions']==r['feedbacks'] for r in trace))
 if stats.get('validation'):
  ck(n+' exact RGB and depth',all(stats[k]==0 for k in ('color_diff','depth_diff','native_diff')),stats.get('frames'))
 rts=[r for r in trace if r.get('route')]
 if rts:
  ck(n+' single immutable primary objective',len({tuple(r['route']['primary_target']) for r in rts})==1)
  ck(n+' same Liv/task id',len({r['task'][0] for r in rts})==1 and rts[0]['task'][0]>0)
  ck(n+' one or zero primary resumption',all(0<=r['task'][5]<=1 for r in rts))
  ck(n+' no route action without 50mm actual adjudication',all(tuple(r['player'])==(tuple(a+b*50 for a,b in zip(r['route']['observer'],r['route']['direction'])) if r['route']['committed'] else tuple(r['route']['observer'])) for r in rts))
  ck(n+' raw visible-only hashes and classes',all((lambda g,a:digest(d/'grids'/f"{a['grid_hash']}.bin")==a['grid_hash'] and g.count(2)==a['unknown']>0 and len(g)-g.count(2)==a['known'] and not(set(g)-{0,1,2}))((d/'grids'/f"{r['route']['grid_hash']}.bin").read_bytes(),r['route']) for r in rts))
  ck(n+' observation tick',all(r['route']['tick']+1==r['tick'] for r in rts))
  ck(n+' final model checkpoint hash',rts[-1]['route']['model_after']==digest(d/'route.bin'))
  # No claim of task completion merely for reaching alternate location.
  ck(n+' completed requires original goal reached',all(r['task'][1]!=4 or tuple(r['player'])==tuple(r['route']['primary_target']) for r in rts))
  routes[n]=rts;summary[n]={'decisions':len(rts),'arrival':trace[-1]['arrival_tick'],'moves':trace[-1]['moved'],'blocked':trace[-1]['blocked'],'waits':trace[-1]['waited'],'final':trace[-1]['player'],'task':trace[-1]['task'],'case':case,'modes':sorted(set(r['task'][1] for r in rts)),'fallback_first':next((r['tick'] for r in rts if r['task'][6]),None),'fallback_arrived':next((r['tick'] for r in rts if r['task'][7]),None),'resume_first':next((r['tick'] for r in rts if r['task'][5]),None)}
 tf=d/'timing.csv'
 if tf.exists():
  t=list(csv.DictReader(tf.open()));ck(n+' timed commits',len(t)==int(ledger[-1]['tick']),len(t))
  def met(v):return dict(mean_ms=statistics.mean(v),median_ms=statistics.median(v),p95_ms=sorted(v)[math.ceil(.95*len(v))-1],max_ms=max(v),count=len(v))
  profiles[n]={'wall':met([float(r['total_wall_ms']) for r in t]),'cpu':met([float(r['total_cpu_ms']) for r in t]),'render_cpu':met([float(r['render_cpu_ms']) for r in t]),'validation':stats.get('validation'),'cadence':stats.get('cadence'),'detail':stats.get('detail'),'camera':stats.get('camera'),'renderer':stats.get('renderer')}
ck('actual R14 scenes found',bool(scenes),scenes)
for target,title in [(B/'cpu-ai/liblivs_route_r14.a','AI archive'),(B/'cpu-physics/build/liblivs_physics_bridge.a','Jolt bridge archive')]:
 candidates=[p for p in (B/'contract').rglob(target.name) if p.is_file()]
 ck('native exact '+title,bool(candidates) and any(digest(f)==digest(target) for f in candidates))
h=B/'contract/w142-r14/src/r14_render.hpp';candidates=list((B/'cpu-render/src').glob('*.hpp'));ck('native exact E2 header',any(digest(h)==digest(f) for f in candidates))
# Matched hidden observations before explicit look; physical truth is allowed to differ.
for n in ('A-alt78','A-blocked','A-hidden'):
 ck('exists '+n,n in routes)
d=summary['A-alt78'];ck('actual continuity pause/fallback/restart/arrival',d['final']==[7150,1400] and d['arrival']==450 and d['fallback_first']==166 and d['fallback_arrived']==183 and d['resume_first']==422 and d['task'][0]==14001 and d['task'][5]==1 and d['task'][8]==1,d)
ck('blocked remains unfinished',summary['A-blocked']['task'][1]==2 and summary['A-blocked']['task'][5]==0 and summary['A-blocked']['final']==[6100,1800])
ck('hidden clear remains unfinished',summary['A-hidden']['task'][1]==2 and summary['A-hidden']['task'][5]==0 and summary['A-hidden']['final']==[6100,1800])
hidden1={r['route']['tick']:r for r in routes['A-blocked']};hidden2={r['route']['tick']:r for r in routes['A-hidden']}
matched=[t for t in hidden1 if t in hidden2 and t<420]
ck('413 matched raw/action/model/task records until differing look',len(matched)==413 and all(hidden1[t]['route']==hidden2[t]['route'] and hidden1[t]['task']==hidden2[t]['task'] and hidden1[t]['player']==hidden2[t]['player'] for t in matched))
ck('actual hidden physical truth diverges',hidden1[419]['bodies'][3]['pose']!=hidden2[419]['bodies'][3]['pose'])
for n in ('A-expired','A-no-progress','A-permission'):ck('exists '+n,n in routes)
ck('expired direct observation does not reopen',summary['A-expired']['task'][1]==5 and summary['A-expired']['task'][2]==7 and summary['A-expired']['task'][5]==0 and summary['A-expired']['final']==[6100,1800])
ck('actual blocked movement then no-progress budget stops',summary['A-no-progress']['blocked']==1 and summary['A-no-progress']['moves']==0 and summary['A-no-progress']['task'][1]==2 and summary['A-no-progress']['task'][4]==3)
ck('permission revision authorizes fallback only after granted',summary['A-permission']['fallback_first']==207 and summary['A-permission']['fallback_arrived']==224 and all(r['task'][6]==0 for r in routes['A-permission'] if r['tick']<207))
ai_pairs={'main':'A-alt78','blocked':'A-blocked','hidden':'A-hidden','expired':'A-expired','no-progress':'A-no-progress','permission':'A-permission'}
ais=[]
for a,n in ai_pairs.items():
 q=load(B/'cpu-ai'/('NATIVE-'+a+'.json'));ais.append(q)
 ck(n+' independent E1 raw geometry / trace / checkpoint exact',q['geometry_cell_mismatches']==0 and not q['failures'] and q['trace_sha256']==digest(B/'contract/evidence'/n/'trace.jsonl') and q['route_sha256']==digest(B/'contract/evidence'/n/'route.bin'),q['checks'])
ck('E1 native all six independent counts',sum(q['checks'] for q in ais)==41886 and sum(q['decisions'] for q in ais)==2324 and sum(q['geometry_cells_compared'] for q in ais)==58076760)
los=[load(p) for p in sorted((B/'contract/evidence').glob('los-*.json'))]
ck('D independent LOS 2324 observations zero truth leakage',sum(x['PASS'] for x in los)==2324 and all(x['FAIL']==0 and x['unknown_truth_leak_cells']==0 and x['observer_heading_mismatch']==0 for x in los))
e2=load(B/'cpu-render/TRACK-SUMMARY.json')
ck('E2 AVX2 actual 3880 frames, 238 independent and 87 cuts',e2['actual_validated_frames']==3880 and e2['actual_rgb_depth_difference']==0 and e2['native_independent_exact_outputs']==238 and e2['native_independent_cut_checks']==87)
# R14 additional controls are appended when native runs finalize.
out=dict(checks=checks,pass_count=len(checks),scenes=scenes,profile=profiles,route=summary,production_authorization=False,note='Independent physical time-history comparison. Task primary vs active alternate distinguished. No physical proxy=player assertion.')
(P/'CROSS-VERIFY.json').write_text(json.dumps(out,indent=2)+'\n');print('cross checks',len(checks),summary)
