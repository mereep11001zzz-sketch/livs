import csv,json,pathlib,hashlib,subprocess,shutil,sys,statistics
P=pathlib.Path(__file__).resolve().parent;I=P/'input';E=P/'evidence';T=E/'r12-audit';T.mkdir(exist_ok=True);B=P/'build/livs_w142_r12';A='A-alt78';Z='B-full-test-room'
checks=[]
def ck(n,x,d=None):checks.append({'name':n,'pass':bool(x),'detail':d})
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def tr(p):return [json.loads(x) for x in (p/'trace.jsonl').read_text().splitlines()]
def led(p):return list(csv.DictReader((p/'render-ledger.tsv').open(),delimiter='\t'))
def run(n,cmd,layout=A,state='-',validate=0,cadence=1,detail=1,camera=0,renderer=1,expected=0):
 out=T/n
 if out.exists():shutil.rmtree(out)
 c=T/(n+'.cmd');c.write_text(cmd)
 r=subprocess.run([str(B),'--r12',str(P/'w142-r12/FX01-original.glb'),str(I/(layout+'.glb')),str(I/(layout+'-fixture.tsv')),str(c),str(state),str(out),str(validate),str(cadence),str(detail),str(camera),str(renderer)],capture_output=True,text=True)
 (T/(n+'.log')).write_text(r.stdout+r.stderr)
 ck(n+' exit',r.returncode==expected,r.stderr.strip())
 return out
def oracle(p,profile=None):return {(int(x['tick']),int(x['body'])):[float(x[c]) for c in ('x_mm','y_mm','z_mm','qx','qy','qz','qw')] for x in csv.DictReader(p.open()) if x['phase']=='continuous' and x['mode']=='0' and (profile is None or x['profile']==profile)}
old=oracle(I/'R10-E3-pose.csv');push=oracle(I/'R12-E3-pose.csv','2');rest=oracle(I/'R12-E3-pose.csv','1')
raw=(I/(A+'-r12.txt')).read_text()
base=E/A;r=tr(base);l=led(base);end=r[-1]
for case,new in ((A,push),(Z,rest)):
 p=E/case;rows=tr(p);ll=led(p);f=rows[-1]
 ck(case+' one authoritative committed tick sequence',[x['tick'] for x in rows if x['action'] not in ('route-request','proxy-request')]==list(range(1,f['tick']+1)))
 ck(case+' actual four-body positions independent direct Jolt exact',all(x['bodies'][i]['pose']==(old if i<2 else new)[x['tick'],i%2] for x in rows for i in range(4)))
 ck(case+' live render ledger exact all actual body poses',all([float(x[f'body{i}_'+k]) for k in ('x_mm','y_mm','z_mm','qx','qy','qz','qw')]==(old if i<2 else new)[int(x['tick']),i%2] for x in ll for i in range(4)))
 rr=json.loads((p/'render-stats.json').read_text());ck(case+' live exact RGB/depth/native',rr['validation'] and rr['frames']==f['tick']+1 and not any(rr[k] for k in ('color_diff','depth_diff','native_diff')))
 ck(case+' same peer arrival223',any(x['tick']==223 and x['peer']==[4200,1800] and x['arrivals']==1 for x in rows))
ck('actual authorized proxy hold and rejects',[x['result'] for x in r[:4]]==['denied_authority','denied_velocity','accepted_control','denied_stale_tick'] and [x['tick'] for x in r[:4]]==[0,0,1,1])
ck('proxy held expiry exactly120 ticks',all(x['held_control']==([1000,0,120-x['tick']] if x['tick']<120 else [0,0,0]) for x in r if x['tick']>=1))
ck('actual proxy box moved under bounded input',float(l[-1]['body3_x_mm'])-float(l[0]['body3_x_mm'])>500)
ck('wrong world rejected both proxy and route',[x['result'] for x in tr(E/Z)[:2]]==['denied_authority','denied_authority'] and all(x['tick']==0 for x in tr(E/Z)[:2]))
ck('wrong route authority and stale reject',[x['result'] for x in r[7:9]]==['denied_authority','denied_stale_tick'] and r[7]['tick']==r[8]['tick']==4)
route=[x for x in r if x['route']]
ck('actual one destination only no authored waypoints',len(route)==400 and {tuple(x['route']['target']) for x in route}=={(8800,700)})
ck('unknown route actual arrival214',end['arrival_tick']==214 and end['moved']==210 and end['blocked']==0 and end['waited']==190 and end['player_world_mm']==[29600,700,114150])
ck('all route decisions feedback actual same tick',end['decisions']==end['feedbacks']==400)
ck('all raw observation bytes SHA exact',all(sha(base/'grids'/(x['route']['grid_hash']+'.bin'))==x['route']['grid_hash'] for x in route))
ck('partial observation each grid no full truth',all(x['route']['unknown']>24000 and x['route']['known']<1000 for x in route))
ck('actual unique grid revisions',len({x['route']['grid_hash'] for x in route})==211)
ck('route state before-after chain exact',all(x['route']['model_after']==y['route']['model_before'] for x,y in zip(route,route[1:])) and route[-1]['route']['model_after']==sha(base/'route.bin'))
los=json.loads((E/'los-independent.json').read_text())
ck('independent actual LOS all raw cells no leak',los['PASS']==400 and los['FAIL']==0 and los['unknown_truth_leak_cells']==0 and los['observer_heading_mismatch']==0)
prev=[-1000,1100];bad=[]
for x in r:
 a=x['route']
 if a:
  dist=lambda p:abs(p[0]-a['target'][0])+abs(p[1]-a['target'][1])
  if x['player']!=[prev[0]+a['direction'][0]*50,prev[1]+a['direction'][1]*50] or a['progress_mm']!=dist(prev)-dist(x['player']):bad.append(x['tick'])
 prev=x['player']
ck('actual route feedback derived native physical moves',not bad,bad)
profiles=['perf-auto-fixed','perf-full-fixed','perf-auto-switch','perf-full-switch','perf-auto-continuous','perf-direct-continuous','perf-full-continuous','validate-continuous-two','validate-style','validate-low-switch']
metrics={}
for name in profiles:
 p=E/name
 for fn in ('state.txt','physics10.bin','physics12.bin','route.bin','trace.jsonl','render-ledger.tsv','registry.tsv'):
  ck(name+' same canonical '+fn,sha(p/fn)==sha(base/fn))
 d=json.loads((p/'render-stats.json').read_text());rr=list(csv.DictReader((p/'timing.csv').open()))
 ck(name+' timing per committed tick',[int(x['tick']) for x in rr]==list(range(1,415)) and all(float(x['total_wall_ms'])>=0 for x in rr))
 ck(name+' cadence exact',d['frames']==1+414*d['cadence'])
 if d['validation']:ck(name+' exact independently same-style RGB/depth',not any(d[k] for k in ('color_diff','depth_diff','native_diff')))
 wall=[float(x['total_wall_ms']) for x in rr];render=[float(x['render_wall_ms']) for x in rr];cpu=[float(x['total_cpu_ms']) for x in rr]
 metrics[name]={'frames':d['frames'],'ticks':len(rr),'wall_mean_ms':statistics.mean(wall),'wall_p95_ms':sorted(wall)[int(.95*(len(wall)-1))],'cpu_mean_ms':statistics.mean(cpu),'render_mean_ms':statistics.mean(render),'miss_8_33ms':sum(x>8.333 for x in wall),'router':{k:d[k] for k in ('router_candidate','router_full','router_transitions','key_changes','recoveries')},'mean_stages_wall_ms':{k:statistics.mean(float(x[k]) for x in rr) for k in ('occupancy_wall_ms','route_wall_ms','authority_wall_ms','physics_wall_ms','feedback_wall_ms','render_wall_ms','commit_wall_ms')}}
for cam in ('fixed','switch','continuous'):
 ck(cam+' adaptive vs full endpoints identical',sha(E/f'perf-auto-{cam}'/'render-first.ppm')==sha(E/f'perf-full-{cam}'/'render-first.ppm') and sha(E/f'perf-auto-{cam}'/'render-last.ppm')==sha(E/f'perf-full-{cam}'/'render-last.ppm'))
rr=json.loads((E/'perf-auto-continuous'/'render-stats.json').read_text());rr2=json.loads((E/'validate-continuous-two'/'render-stats.json').read_text())
ck('sustained changes switch full, fixed remains adaptive',rr['router_candidate']==6 and rr['router_full']==409 and rr['router_transitions']==1 and metrics['perf-auto-fixed']['router']['router_full']==0)
ck('cadence2 same camera changes not extra policy run',rr2['key_changes']==rr['key_changes']==414 and rr2['router_transitions']==rr['router_transitions']==1 and rr2['router_full']==818)
(E/'timing-summary.json').write_text(json.dumps(metrics,indent=2)+'\n')
# Reopen during held input/physical interaction and partial unknown planning,
# and after arrival; raw visibility is regenerated, not loaded as truth.
lines=raw.splitlines()
for cut in (5,100,214):
 count=cut-4;left='\n'.join(lines[:9]+[lines[9].replace(' 4 400 ',' 4 '+str(count)+' ')])+'\n';right='\n'.join([lines[9].replace(' 4 400 ',' '+str(cut)+' '+str(400-count)+' ')]+lines[10:])+'\n'
 p=run('cut'+str(cut)+'-first',left);q=run('cut'+str(cut)+'-resume',right,state=p/'state.txt')
 ck('cut'+str(cut)+' exact trace',tr(p)+tr(q)==r)
 ck('cut'+str(cut)+' exact ledger',led(p)+led(q)[1:]==l)
 for fn in ('state.txt','physics10.bin','physics12.bin','route.bin','render-last.ppm','geometry.json','registry.tsv'):
  ck('cut'+str(cut)+' exact '+fn,sha(q/fn)==sha(base/fn))
 ck('cut'+str(cut)+' image continuity',sha(p/'render-last.ppm')==sha(q/'render-first.ppm'))
run('cross-layout','wait 1\n',layout=Z,state=base/'state.txt',expected=1)
for fn in ('route.bin','physics12.bin','physics10.bin'):
 p=T/('tamper-'+fn);p.mkdir(exist_ok=True)
 for x in ('route.bin','physics12.bin','physics10.bin'):shutil.copyfile(base/x,p/x)
 b=bytearray((p/fn).read_bytes());b[-1]^=1;(p/fn).write_bytes(b)
 state=(base/'state.txt').read_text().replace(sha(base/fn),sha(p/fn));(p/'state.txt').write_text(state);(p/'state.txt.sha256').write_text(sha(p/'state.txt')+'\n')
 run('reject-'+fn,'wait 1\n',state=p/'state.txt',expected=1)
for cmd,new in [('P 1000 0 120','P 999 0 120'),('ROUTE 8800 700','ROUTE 8750 700')]:
 p=T/('tamper-history-'+cmd[0]);p.mkdir(exist_ok=True)
 for x in ('route.bin','physics12.bin','physics10.bin'):shutil.copyfile(base/x,p/x)
 state=(base/'state.txt').read_text().replace(cmd,new,1);(p/'state.txt').write_text(state);(p/'state.txt.sha256').write_text(sha(p/'state.txt')+'\n')
 run('reject-history-'+cmd[0],'wait 1\n',state=p/'state.txt',expected=1)
res={'scope':'R12 actual observed-only FOV/LOS route, held diagnostic proxy Jolt operation, adaptive render native','PASS':sum(x['pass'] for x in checks),'FAIL':sum(not x['pass'] for x in checks),'checks':checks}
(E/'r12-results.json').write_text(json.dumps(res,indent=2)+'\n');print(res['PASS'],res['FAIL'])
for x in checks:
 if not x['pass']:print('FAIL',x)
sys.exit(bool(res['FAIL']))
