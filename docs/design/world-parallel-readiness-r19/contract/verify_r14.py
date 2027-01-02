import csv,json,pathlib,hashlib,subprocess,shutil,sys,statistics
P=pathlib.Path(__file__).resolve().parent;I=P/'input';E=P/'evidence';T=E/'r14-audit';T.mkdir(exist_ok=True);B=P/'build/livs_w142_r14';A='A-alt78';Z='B-full-test-room'
checks=[]
def ck(n,x,d=None):checks.append({'name':n,'pass':bool(x),'detail':d})
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def tr(p):return [json.loads(x) for x in (p/'trace.jsonl').read_text().splitlines()]
def led(p):return list(csv.DictReader((p/'render-ledger.tsv').open(),delimiter='\t'))
def run(n,cmd,layout=A,state='-',validate=0,cadence=1,detail=1,camera=0,renderer=1,expected=0):
 out=T/n
 if out.exists():shutil.rmtree(out)
 c=T/(n+'.cmd');c.write_text(cmd)
 r=subprocess.run([str(B),'--r14',str(P/'w142-r14/FX01-original.glb'),str(I/(layout+'.glb')),str(I/(layout+'-fixture.tsv')),str(c),str(state),str(out),str(validate),str(cadence),str(detail),str(camera),str(renderer)],capture_output=True,text=True)
 (T/(n+'.log')).write_text(r.stdout+r.stderr)
 ck(n+' exit',r.returncode==expected,r.stderr.strip());return out
def oracle(p,case=None):
 return {(int(x['tick']),int(x['body'])):[float(x[c]) for c in ('x_mm','y_mm','z_mm','qx','qy','qz','qw')] for x in csv.DictReader(p.open()) if x['phase']=='continuous' and (case is None and x.get('mode')=='0' or case is not None and x['case']==case)}
old=oracle(I/'R10-E3-pose.csv');ref={k:oracle(I/'R14-E3-pose.csv',k) for k in ('D-resumed','D-paused','D-noinput')}
raw=(I/(A+'-r14.txt')).read_text();base=E/A;r=tr(base);l=led(base);end=r[-1]
cases={A:'D-resumed','A-hidden':'D-resumed','A-blocked':'D-paused','A-expired':'D-resumed','A-permission':'D-paused','A-no-progress':'D-noinput',Z:'D-noinput'}
allrows={}
def at(rows,t):return [x for x in rows if x['tick']==t][-1]
def raw_goal(p,row,target):
 m=json.load(open(p/'grids/meta.json'));idx=(target[1]-m['origin_z'])//50*m['width']+(target[0]-m['origin_x'])//50
 return (p/'grids'/(row['route']['grid_hash']+'.bin')).read_bytes()[idx]
for name,case in cases.items():
 p=E/name;rows=allrows[name]=tr(p);ll=led(p);last=rows[-1];new=ref[case]
 ck(name+' one authoritative committed tick',[x['tick'] for x in rows if x['action'] not in ('route-request','proxy-request','task-request','permission-request')]==list(range(1,last['tick']+1)))
 ck(name+' both native old and task physical bodies exact independently',all(x['bodies'][i]['pose']==(old if i<2 else new)[x['tick'],i%2] for x in rows for i in range(4)))
 ck(name+' all actual ledger physical poses exact',all([float(x[f'body{i}_'+k]) for k in ('x_mm','y_mm','z_mm','qx','qy','qz','qw')]==(old if i<2 else new)[int(x['tick']),i%2] for x in ll for i in range(4)))
 if name in (A,'A-hidden','A-blocked',Z):
  d=json.loads((p/'render-stats.json').read_text());ck(name+' native render RGB/depth exact',d['validation'] and not any(d[k] for k in ('color_diff','depth_diff','native_diff')))
 rt=[x for x in rows if x['route']]
 if name!=Z:
  los=json.loads((E/f'los-{name}.json').read_text());ck(name+' independent F07 all raw cells no leak',los['PASS']==len(rt) and los['FAIL']==0 and los['unknown_truth_leak_cells']==0)
  ck(name+' all raw observation SHA exact',all(sha(p/'grids'/(x['route']['grid_hash']+'.bin'))==x['route']['grid_hash'] for x in rt))
  primary=[500,150] if name=='A-no-progress' else [7150,1400]
  ck(name+' immutable task primary across all active goals',all(x['route']['primary_target']==primary for x in rt))
  ck(name+' decision feedback count exact',last['decisions']==last['feedbacks']==len(rt))
  prev=[-1000,1100];bad=[]
  for x in rows:
   a=x['route']
   if a:
    dist=lambda pos:abs(pos[0]-a['target'][0])+abs(pos[1]-a['target'][1])
    delta=[a['direction'][0]*50,a['direction'][1]*50]
    if a['progress_mm']!=dist(prev)-dist(x['player']) or (a['committed'] and x['player']!=[prev[0]+delta[0],prev[1]+delta[1]]) or (not a['committed'] and x['player']!=prev):bad.append(x['tick'])
   prev=x['player']
  ck(name+' actual feedback progress to active target not original',not bad,bad)
  ck(name+' route checkpoint matches last model after',rt[-1]['route']['model_after']==sha(p/'route.bin'))
ck('direct task configured one ID14001',at(r,5)['task'][:3]==[14001,1,0] and all(x['task'][0]==14001 for x in r if x['tick']>=5))
ck('actual primary exploration cap exact',at(r,166)['task'][:6]==[14001,3,5,160,0,0] and at(r,166)['task'][11]==165)
ck('actual fallback goal different but same task unfinished',at(r,166)['route']['target']==[6100,1800] and at(r,166)['route']['primary_target']==[7150,1400])
ck('actual fallback arrival183 parked primary unfinished',at(r,183)['player']==[6100,1800] and at(r,183)['task'][1:9]==[2,8,160,0,0,1,1,0] and at(r,183)['arrival_tick']==-1)
ck('same actor remains at fallback through pause',all(x['player']==[6100,1800] and x['task'][1]==2 and x['task'][8]==0 for x in r if 183<=x['tick']<=421))
ck('actual primary resumption explicit observed clear only',raw_goal(base,at(r,422),[7150,1400])==0 and at(r,422)['task'][1]==1 and at(r,422)['task'][5]==1)
denied=[x for x in r if x['tick']==421 and x['action']=='route-request']
ck('wrong lease observed clear no tick/authorization resume',len(denied)==1 and denied[0]['result']=='denied_authority' and denied[0]['task'][1]==2 and denied[0]['task'][5]==0)
ck('actual arrival450 primary only',at(r,450)['player']==[7150,1400] and at(r,450)['task'][1]==4 and at(r,450)['task'][8]==1 and end['arrival_tick']==450)
ck('single reactivation no duplicate arrival',end['task'][5]==1 and end['task'][8]==1 and all(x['task'][5]<=1 for x in r) and end['moved']==207 and end['waited']==306)
ck('held control schedule actual same tick',all(x['held_control']==([0,1000,120-x['tick']] if x['tick']<120 else [0,1000,410-x['tick']] if 241<=x['tick']<410 else [0,0,0]) for x in r if x['tick']>=1))
hid=allrows['A-hidden'];blk=allrows['A-blocked'];exp=allrows['A-expired'];perm=allrows['A-permission'];nop=allrows['A-no-progress']
ck('direct/hidden exact full trace before differing evidence', [x for x in r if x['tick']<=420]==[x for x in hid if x['tick']<=420])
ck('hidden vs blocked physical divergence after t240',at(hid,420)['bodies'][3]['pose']!=at(blk,420)['bodies'][3]['pose'] and at(hid,240)['bodies']==at(blk,240)['bodies'])
ck('hidden vs blocked same all raw observations/model fields through420',[x['route'] for x in hid if x['route'] and x['tick']<=420]==[x['route'] for x in blk if x['route'] and x['tick']<=420])
ck('hidden actual goal cleared but no observed release',hid[-1]['task'][1]==2 and hid[-1]['task'][5]==hid[-1]['task'][8]==0 and hid[-1]['player']==[6100,1800] and all(raw_goal(E/'A-hidden',x,[7150,1400])==2 for x in hid if x['route'] and x['tick']>=422))
ck('blocked case no primary reactivation after look',blk[-1]['task'][1]==2 and blk[-1]['task'][5]==blk[-1]['task'][8]==0 and abs(blk[-1]['bodies'][3]['pose'][2]-1400)<400)
ck('deadline expired despite actual visible clear',raw_goal(E/'A-expired',at(exp,422),[7150,1400])==0 and at(exp,422)['task'][1:3]==[5,7] and exp[-1]['task'][5]==exp[-1]['task'][8]==0 and exp[-1]['player']==[6100,1800])
ck('no permission means actual primary paused no fallback before rev1',at(perm,166)['task'][1]==2 and at(perm,205)['task'][6]==0 and at(perm,205)['player']==[6650,1450])
ck('permission update authority wrong then accepted, duplicate revision denied',[x['result'] for x in perm if x['action'] in ('permission','permission-request')]==['denied_authority','permission_set','denied_task_revision'])
ck('only authorized rev1 enables fallback actual arrival224',at(perm,207)['task'][1]==3 and at(perm,224)['player']==[6100,1800] and perm[-1]['task'][9]==1 and perm[-1]['task'][7]==1 and perm[-1]['task'][8]==0)
bad=[x for x in nop if x['route'] and not x['route']['committed']]
ck('actual no-progress physical unknown edge blocked once',len(bad)==1 and bad[0]['hits']==['object:w141-fx01-A'] and bad[0]['player']==[500,200] and raw_goal(E/'A-no-progress',bad[0],[500,150])==2)
ck('actual bounded no-progress pauses with 3 consecutive no-progress',nop[-1]['task'][1]==2 and nop[-1]['task'][4]==3 and nop[-1]['task'][11]==52 and nop[-1]['blocked']==1 and nop[-1]['moved']==0 and nop[-1]['waited']==11)
ck('B other world task and route unauthorized',allrows[Z][0]['result']==allrows[Z][1]['result']=='denied_authority' and allrows[Z][-1]['task']==[0]*12)
profiles=['perf-auto-fixed','perf-full-fixed','perf-auto-switch','perf-full-switch','perf-auto-continuous','perf-direct-continuous','perf-full-continuous','validate-continuous-two','validate-style','validate-low-switch']
metrics={}
for name in profiles:
 p=E/name
 for fn in ('state.txt','physics10.bin','physics12.bin','route.bin','task-stats.json','trace.jsonl','render-ledger.tsv','registry.tsv'):
  ck(name+' same canonical '+fn,sha(p/fn)==sha(base/fn))
 d=json.loads((p/'render-stats.json').read_text());rr=list(csv.DictReader((p/'timing.csv').open()))
 ck(name+' actual timing tick rows',[int(x['tick']) for x in rr]==list(range(1,522)))
 ck(name+' frame cadence exact',d['frames']==1+521*d['cadence'])
 if d['validation']:ck(name+' exact independent same-style RGB/depth',not any(d[k] for k in ('color_diff','depth_diff','native_diff')))
 wall=[float(x['total_wall_ms']) for x in rr];render=[float(x['render_wall_ms']) for x in rr]
 metrics[name]={'wall_mean_ms':statistics.mean(wall),'wall_p95_ms':sorted(wall)[int(.95*(len(wall)-1))],'cpu_mean_ms':statistics.mean(float(x['total_cpu_ms']) for x in rr),'render_mean_ms':statistics.mean(render),'miss_8_33ms':sum(x>8.333 for x in wall),'router':{k:d[k] for k in ('router_candidate','router_full','router_transitions','key_changes','recoveries')}}
for cam in ('fixed','switch','continuous'):
 ck(cam+' adaptive/full endpoints exact',sha(E/f'perf-auto-{cam}'/'render-first.ppm')==sha(E/f'perf-full-{cam}'/'render-first.ppm') and sha(E/f'perf-auto-{cam}'/'render-last.ppm')==sha(E/f'perf-full-{cam}'/'render-last.ppm'))
(E/'timing-summary.json').write_text(json.dumps(metrics,indent=2)+'\n')
lines=raw.splitlines()
for cut in (165,183,421,422):
 if cut<=183:
  count=cut-5;left='\n'.join(lines[:6]+[lines[6].replace(' 5 234 ',' 5 '+str(count)+' ')])+'\n';right='\n'.join([lines[6].replace(' 5 234 ',' '+str(cut)+' '+str(234-count)+' ')]+lines[7:])+'\n'
 elif cut==421:left='\n'.join(lines[:12])+'\n';right='\n'.join(lines[12:])+'\n'
 else:left='\n'.join(lines[:12]+[lines[12].replace(' 421 100 ',' 421 1 ')])+'\n';right=lines[12].replace(' 421 100 ',' 422 99 ')+'\n'
 p=run('cut'+str(cut)+'-first',left);q=run('cut'+str(cut)+'-resume',right,state=p/'state.txt')
 ck('cut'+str(cut)+' exact trace',tr(p)+tr(q)==r)
 ck('cut'+str(cut)+' exact ledger',led(p)+led(q)[1:]==l)
 for fn in ('state.txt','physics10.bin','physics12.bin','route.bin','task-stats.json','render-last.ppm','geometry.json','registry.tsv'):
  ck('cut'+str(cut)+' exact '+fn,sha(q/fn)==sha(base/fn))
 ck('cut'+str(cut)+' image continuity',sha(p/'render-last.ppm')==sha(q/'render-first.ppm'))
run('cross-layout','wait 1\n',layout=Z,state=base/'state.txt',expected=1)
for fn in ('route.bin','physics12.bin','physics10.bin'):
 p=T/('tamper-'+fn);p.mkdir(exist_ok=True)
 for x in ('route.bin','physics12.bin','physics10.bin'):shutil.copyfile(base/x,p/x)
 b=bytearray((p/fn).read_bytes());b[-1]^=1;(p/fn).write_bytes(b)
 state=(base/'state.txt').read_text().replace(sha(base/fn),sha(p/fn));(p/'state.txt').write_text(state);(p/'state.txt.sha256').write_text(sha(p/'state.txt')+'\n')
 run('reject-'+fn,'wait 1\n',state=p/'state.txt',expected=1)
for i,(cmd,new) in enumerate([('T 14001 7150 1400 6100 1800 1 650 160 20','T 14001 7150 1400 6100 1800 0 650 160 20'),('T 14001 7150 1400 6100 1800 1 650 160 20','T 14001 7150 1400 6100 1800 1 420 160 20'),('ROUTE 7150 1400','ROUTE 7100 1400'),('P 0 1000 170','P 0 1000 169')]):
 p=T/('tamper-history-'+str(i));p.mkdir(exist_ok=True)
 for x in ('route.bin','physics12.bin','physics10.bin'):shutil.copyfile(base/x,p/x)
 state=(base/'state.txt').read_text().replace(cmd,new,1);(p/'state.txt').write_text(state);(p/'state.txt.sha256').write_text(sha(p/'state.txt')+'\n')
 run('reject-history-'+str(i),'wait 1\n',state=p/'state.txt',expected=1)
res={'scope':'R14 native bounded frontier/no-progress same task pause fallback checkpoint, matched hidden/blocked/direct-clear, deadline/permission and actual physical feedback','PASS':sum(x['pass'] for x in checks),'FAIL':sum(not x['pass'] for x in checks),'checks':checks}
(E/'r14-results.json').write_text(json.dumps(res,indent=2)+'\n');print(res['PASS'],res['FAIL'])
for x in checks:
 if not x['pass']:print('FAIL',x)
sys.exit(bool(res['FAIL']))
