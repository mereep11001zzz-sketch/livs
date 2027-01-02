import csv,json,pathlib,hashlib,subprocess,shutil,sys,statistics
P=pathlib.Path(__file__).resolve().parent;I=P/'input';E=P/'evidence';T=E/'r11-audit';T.mkdir(exist_ok=True);B=P/'build/livs_w142_r11';A='A-alt78';Z='B-full-test-room'
checks=[]
def ck(n,x,d=None):checks.append({'name':n,'pass':bool(x),'detail':d})
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def tr(p):return [json.loads(x) for x in (p/'trace.jsonl').read_text().splitlines()]
def led(p):return list(csv.DictReader((p/'render-ledger.tsv').open(),delimiter='\t'))
def run(n,cmd,layout=A,state='-',validate=1,cadence=1,detail=1,camera=0,renderer=1,expected=0):
 out=T/n
 if out.exists():shutil.rmtree(out)
 c=T/(n+'.cmd');c.write_text(cmd)
 r=subprocess.run([str(B),'--r11',str(P/'w142-r11/FX01-original.glb'),str(I/(layout+'.glb')),str(I/(layout+'-fixture.tsv')),str(c),str(state),str(out),str(validate),str(cadence),str(detail),str(camera),str(renderer)],capture_output=True,text=True)
 (T/(n+'.log')).write_text(r.stdout+r.stderr)
 ck(n+' exit',r.returncode==expected,r.stderr.strip())
 return out
def oracle(p):return {(int(x['tick']),int(x['body'])):[float(x[c]) for c in ('x_mm','y_mm','z_mm','qx','qy','qz','qw')] for x in csv.DictReader(p.open()) if x['phase']=='continuous' and x['mode']=='0'}
e3old=oracle(I/'R10-E3-pose.csv');e3new=oracle(I/'R11-E3-pose.csv')
raw=(I/(A+'-r11.txt')).read_text()
base=E/A;r=tr(base);l=led(base);end=r[-1]
for case in (A,Z):
 p=E/case;rows=tr(p);ll=led(p);f=rows[-1]
 ck(case+' one committed tick sequence',[x['tick'] for x in rows if x['action']!='route-request']==list(range(1,f['tick']+1)))
 ck(case+' both physical systems actual same tick',all(x['physics_tick']==x['tick'] for x in rows))
 ck(case+' all four direct native pose match independent E3',all(x['bodies'][i]['pose']==(e3old if i<2 else e3new)[x['tick'],i%2] for x in rows for i in range(4)))
 ck(case+' render ledger four-body pose exact',all([float(x[f'body{i}_'+k]) for k in ('x_mm','y_mm','z_mm','qx','qy','qz','qw')]==(e3old if i<2 else e3new)[int(x['tick']),i%2] for x in ll for i in range(4)))
 ck(case+' native proxy moved separate reciprocal household box',float(ll[-1]['body3_x_mm'])-float(ll[0]['body3_x_mm'])>50.)
 ck(case+' peer arrival same clock',any(x['tick']==223 and x['peer']==[4200,1800] and x['arrivals']==1 for x in rows))
 rr=json.loads((p/'render-stats.json').read_text());ck(case+' selected E2 exact full/native color/depth',rr['validation'] and rr['frames']==f['tick']+1 and not any(rr[x] for x in ('color_diff','depth_diff','native_diff')))
 ck(case+' same authoritative renderer ledger contains each tick',[int(x['tick']) for x in ll]==list(range(f['tick']+1)))
ck('wrong authority and stale reject without timer advance',[x['result'] for x in r[3:5]]==['denied_authority','denied_stale_tick'] and r[3]['tick']==r[4]['tick']==3)
ck('B wrong-world route no action',tr(E/Z)[0]['result']=='denied_authority' and tr(E/Z)[0]['tick']==0 and tr(E/Z)[-1]['decisions']==0)
route=[x for x in r if x['route']]
ck('one destination not waypoints',len(route)==260 and {tuple(x['route']['target']) for x in route}=={(8800,700)})
ck('actual 210 moves 50 waits, zero contact detour',end['decisions']==end['feedbacks']==260 and end['moved']==210 and end['blocked']==0 and end['waited']==50 and end['arrival_tick']==213 and end['player_world_mm']==[29600,700,114150])
ck('actual path only cardinal no teleport',all(abs(x['route']['direction'][0])+abs(x['route']['direction'][1])<=1 for x in route))
prev=[-1000,1100];bad=[]
for x in r:
 if x['route']:
  a=x['route'];dx=x['player'][0]-prev[0];dz=x['player'][1]-prev[1];dist=lambda p:abs(p[0]-a['target'][0])+abs(p[1]-a['target'][1])
  if (dx,dz)!=(a['direction'][0]*50,a['direction'][1]*50) or a['progress_mm']!=dist(prev)-dist(x['player']):bad.append(x['tick'])
 prev=x['player']
ck('actual feedback outcome correct every route tick',not bad,bad)
ck('actual grid evidence each route digest exact',all(sha(base/'grids'/(x['route']['grid_hash']+'.bin'))==x['route']['grid_hash'] for x in route))
keys={x['route']['grid_hash'] for x in route};ck('dynamic overlay observed grid changed',len(keys)==8,len(keys))
ck('route checkpoint model hash chain exact',all(x['route']['model_after']==y['route']['model_before'] for x,y in zip(route,route[1:])) and route[-1]['route']['model_after']==sha(base/'route.bin'))
ck('selected render swap did not change actual route',sha(base/'trace.jsonl')==sha(E/'A-provisional'/'trace.jsonl') and sha(base/'route.bin')==sha(E/'A-provisional'/'route.bin'))
# Diagnostic chosen target inside table must remain no-route WAIT, no silent teleport.
no=run('blocked-goal','route liv:w131-aya r11-A-alt78 candidate lease-r11-aya 0 4 8800 1300\n')
nr=tr(no);ck('known blocked target safe WAIT',len(nr)==4 and all(x['route']['direction']==[0,0] and x['player']==[-1000,1100] and x['result']=='waited' for x in nr))
# Timing profiles must not mutate physical/route/scene; timing is raw measurement not exact replay.
profiles=['perf-one','perf-two','perf-low','perf-switch','perf-continuous','perf-full','perf-full-switch','perf-full-continuous','validate-low-switch']
metrics={}
for name in profiles:
 p=E/name
 for fn in ('state.txt','physics10.bin','physics11.bin','route.bin','trace.jsonl','render-ledger.tsv','registry.tsv'):
  ck(name+' same canonical '+fn,sha(p/fn)==sha(base/fn))
 d=json.loads((p/'render-stats.json').read_text());rr=list(csv.DictReader((p/'timing.csv').open()))
 ck(name+' actual timing rows',[int(x['tick']) for x in rr]==list(range(1,274)) and all(float(x['total_wall_ms'])>=0 for x in rr))
 ck(name+' render cadence exact',d['frames']==1+273*d['cadence'])
 wall=[float(x['total_wall_ms']) for x in rr];render=[float(x['render_wall_ms']) for x in rr];cpu=[float(x['total_cpu_ms']) for x in rr]
 metrics[name]={'frames':d['frames'],'ticks':len(rr),'wall_mean_ms':statistics.mean(wall),'wall_p95_ms':sorted(wall)[int(.95*(len(wall)-1))],'cpu_mean_ms':statistics.mean(cpu),'render_mean_ms':statistics.mean(render),'miss_8_33ms':sum(x>8.333 for x in wall),'mean_stages_wall_ms':{k:statistics.mean(float(x[k]) for x in rr) for k in ('occupancy_wall_ms','route_wall_ms','authority_wall_ms','physics_wall_ms','feedback_wall_ms','render_wall_ms','commit_wall_ms')}}
ck('full/candidate fixed exact endpoints',sha(E/'perf-one'/'render-first.ppm')==sha(E/'perf-full'/'render-first.ppm') and sha(E/'perf-one'/'render-last.ppm')==sha(E/'perf-full'/'render-last.ppm'))
ck('full/candidate switch exact endpoints',sha(E/'perf-switch'/'render-first.ppm')==sha(E/'perf-full-switch'/'render-first.ppm') and sha(E/'perf-switch'/'render-last.ppm')==sha(E/'perf-full-switch'/'render-last.ppm'))
ck('full/candidate continuous exact endpoints',sha(E/'perf-continuous'/'render-first.ppm')==sha(E/'perf-full-continuous'/'render-first.ppm') and sha(E/'perf-continuous'/'render-last.ppm')==sha(E/'perf-full-continuous'/'render-last.ppm'))
(E/'timing-summary.json').write_text(json.dumps(metrics,indent=2)+'\n')
# Reopen during E3 collision and planner path execution.
lines=raw.splitlines()
for cut in (4,140,213):
 count=cut-3;left='\n'.join(lines[:5]+[lines[5].replace(' 3 260 ',' 3 '+str(count)+' ')])+'\n';right='\n'.join([lines[5].replace(' 3 260 ',' '+str(cut)+' '+str(260-count)+' ')]+lines[6:])+'\n'
 p=run('cut'+str(cut)+'-first',left,validate=0);q=run('cut'+str(cut)+'-resume',right,state=p/'state.txt',validate=0)
 ck('cut'+str(cut)+' exact trace',tr(p)+tr(q)==r)
 ck('cut'+str(cut)+' exact ledger',led(p)+led(q)[1:]==l)
 for fn in ('state.txt','physics10.bin','physics11.bin','route.bin','render-last.ppm','geometry.json','registry.tsv'):
  ck('cut'+str(cut)+' exact '+fn,sha(q/fn)==sha(base/fn))
 ck('cut'+str(cut)+' image continuity',sha(p/'render-last.ppm')==sha(q/'render-first.ppm'))
run('cross-layout','wait 1\n',layout=Z,state=base/'state.txt',expected=1)
for fn in ('route.bin','physics11.bin','physics10.bin'):
 p=T/('tamper-'+fn);p.mkdir(exist_ok=True)
 for x in ('route.bin','physics11.bin','physics10.bin'):shutil.copyfile(base/x,p/x)
 b=bytearray((p/fn).read_bytes());b[-1]^=1;(p/fn).write_bytes(b)
 state=(base/'state.txt').read_text().replace(sha(base/fn),sha(p/fn));(p/'state.txt').write_text(state);(p/'state.txt.sha256').write_text(sha(p/'state.txt')+'\n')
 run('reject-'+fn,'wait 1\n',state=p/'state.txt',expected=1)
p=T/'tamper-history';p.mkdir(exist_ok=True)
for x in ('route.bin','physics11.bin','physics10.bin'):shutil.copyfile(base/x,p/x)
state=(base/'state.txt').read_text().replace('ROUTE 8800 700','ROUTE 8750 700',1);(p/'state.txt').write_text(state);(p/'state.txt.sha256').write_text(sha(p/'state.txt')+'\n')
run('reject-history','wait 1\n',state=p/'state.txt',expected=1)
res={'scope':'R11 actual native one destination route + shared tick physical proxy diagnostic and actual render budgets CPU','PASS':sum(x['pass'] for x in checks),'FAIL':sum(not x['pass'] for x in checks),'checks':checks}
(E/'r11-results.json').write_text(json.dumps(res,indent=2)+'\n');print(res['PASS'],res['FAIL'])
for x in checks:
 if not x['pass']:print('FAIL',x)
sys.exit(bool(res['FAIL']))
