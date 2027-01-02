import csv,json,pathlib,hashlib,subprocess,shutil,sys,statistics
P=pathlib.Path(__file__).resolve().parent;I=P/'input';E=P/'evidence';T=E/'r15-audit';T.mkdir(exist_ok=True);B=P/'build/livs_w142_r15';A='A-alt78';Z='B-full-test-room'
checks=[]
def ck(n,x,d=None):checks.append({'name':n,'pass':bool(x),'detail':d})
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def tr(p):return [json.loads(x) for x in (p/'trace.jsonl').read_text().splitlines()]
def run(n,cmd,layout=A,state='-',validate=0,cadence=0,detail=1,camera=0,renderer=1,mode=0,expected=0):
 out=T/n
 if out.exists():shutil.rmtree(out)
 c=T/(n+'.cmd');c.write_text(cmd)
 r=subprocess.run([str(B),'--r15',str(P/'w142-r15/FX01-original.glb'),str(I/(layout+'.glb')),str(I/(layout+'-fixture.tsv')),str(c),str(state),str(out),str(validate),str(cadence),str(detail),str(camera),str(renderer),str(mode)],capture_output=True,text=True)
 (T/(n+'.log')).write_text(r.stdout+r.stderr)
 ck(n+' exit',r.returncode==expected,r.stderr.strip());return out
def at(rows,t):return [x for x in rows if x['tick']==t][-1]
def task(x,id=15003):return next(t for t in x['tasks'] if t['id']==id)
cases=['A-main','A-static','A-stationary','A-approve','A-ordinary-yield','B-other']
rr={k:tr(E/k) for k in cases};r=rr['A-main'];base=E/'A-main'
def oracle(p,kind):
 return {(x.get('case','legacy'),int(x['tick']),int(x['body'])):([float(x[c]) for c in ('x_mm','y_mm','z_mm','qx','qy','qz','qw')],float(x.get('cmd_vz',0))) for x in csv.DictReader(p.open()) if x['phase']=='continuous' and (kind=='new' or x.get('mode')=='0')}
old=oracle(I/'R10-E3-pose.csv','old');new=oracle(I/'R15-E3-pose.csv','new')
for name,rows in rr.items():
 p=E/name; ll=list(csv.DictReader((p/'render-ledger.tsv').open(),delimiter='\t'))
 ck(name+' tick monotone every actual step', [int(x['tick']) for x in ll]==list(range(len(ll))))
 ck(name+' trace at same committed ledger tick',all(x['player']==[int(ll[x['tick']]['player_x_mm']),int(ll[x['tick']]['player_z_mm'])] and all([float(ll[x['tick']][f'body{i}_'+k]) for k in ('x_mm','y_mm','z_mm','qx','qy','qz','qw')]==x['bodies'][i]['pose'] for i in range(4)) for x in rows))
 case='A-approve' if name=='B-other' else name
 ck(name+' exact independent old/new physical pose',all(x['bodies'][i]['pose']==(old[('legacy',x['tick'],i)][0] if i<2 else new[(case,x['tick'],i-2)][0]) for x in rows for i in range(4)))
 ck(name+' exact independent actual physics force',all(x['applied_vz']==new[(case,x['tick'],0)][1] for x in rows if x['action']=='effect_step'))
 rt=[x for x in rows if x['route']]
 if rt:
  los=json.loads((E/f'los-{name}.json').read_text());ck(name+' all raw LOS cells',los['PASS']==len(rt) and not los['FAIL'] and not los['unknown_truth_leak_cells'])
  ck(name+' raw observation digests',all(sha(p/'grids'/(x['route']['grid_hash']+'.bin'))==x['route']['grid_hash'] for x in rt))
  ck(name+' decision and feedback count',rows[-1]['decisions']==rows[-1]['feedbacks']==len(rt))
  prev=[-1000,1100];bad=[]
  for x in rows:
   a=x['route']
   if a:
    d=lambda pos:abs(pos[0]-a['target'][0])+abs(pos[1]-a['target'][1]);delta=[50*v for v in a['direction']]
    if a['progress_mm']!=d(prev)-d(x['player']) or (a['committed'] and x['player']!=[prev[0]+delta[0],prev[1]+delta[1]]) or (not a['committed'] and x['player']!=prev):bad.append(x['tick'])
   prev=x['player']
  ck(name+' actual movement feedback',not bad,bad)
 ck(name+' final scheduler digest',rows[-1]['scheduler_after']==sha(p/'route.bin'))
 d=json.loads((p/'render-stats.json').read_text());ck(name+' rendered reference exact',d['validation'] and not any(d[k] for k in ('color_diff','depth_diff','native_diff')))
ck('auto ordinary switch no question',at(r,5)['schedule'][0]==15001 and at(r,7)['schedule'][0]==15002 and at(r,7)['schedule'][5]==0)
ck('important one distinct consultation',at(r,14)['schedule'][2:6]==[15003,15004,1,1] and all(at(r,t)['schedule'][2:6]==[15003,15004,1,1] for t in (14,15,16)))
ck('consult reject retains important goal',at(r,18)['selected']==15003 and at(r,18)['route']['primary_target']==[500,1100])
ck('important actual arrival at 41',at(r,40)['player']!=[500,1100] and at(r,41)['player']==[500,1100] and task(at(r,41))['navigation'][1]==4 and task(at(r,41))['effect'][3]==0)
ck('revocation after arrival distinct state',task(at(r,63))['effect']==[1,0,2,0,0,0] and task(at(r,63))['navigation'][1]==4)
ck('revocation denies force and no box movement',all(at(r,t)['applied_vz']==0 and at(r,t)['result']=='denied_permission_or_arrival' and at(r,t)['bodies'][3]['pose'][:3]==at(r,63)['bodies'][3]['pose'][:3] for t in range(64,69)))
ck('revoked receipt denial',at(r,69)['result']=='denied_permission_or_arrival' and task(at(r,69))['effect'][3]==0)
ck('regrant fresh revision',task(at(r,70))['effect']==[1,1,3,0,0,0])
ck('zero-input permission not physical proof',at(r,75)['force_steps']==0 and any(x['tick']==76 and x['action']=='effect_commit' and x['result']=='denied_physical_proof' for x in r) and task(at(r,76))['effect'][3]==0)
ck('authorized force only observed physical interval', [x['tick'] for x in r if x['applied_vz']]==list(range(77,197)))
ck('actual observed box moved >100 mm before effect',at(r,196)['bodies'][3]['pose'][2]-at(r,76)['bodies'][3]['pose'][2]>100 and task(at(r,196))['effect'][3]==0)
ck('single committed effect receipt',len([x for x in r if x['result']=='effect_committed'])==1 and task(at(r,197))['effect']==[1,1,3,1,150031,196])
ck('exact duplicate and conflict no additional tick',[(x['tick'],x['result']) for x in r if x['result'] in ('effect_committed','denied_receipt_conflict') or x['action']=='effect_commit' and x['result']=='duplicate']==[(197,'effect_committed'),(197,'duplicate'),(197,'denied_receipt_conflict')])
ck('only effect completion increments schedule count after arrival',at(r,196)['schedule'][6]==0 and at(r,197)['schedule'][6]==1 and r[-1]['schedule'][6]==4)
ck('duplicate no tick exact physical state',all(x['bodies']==r[j-1]['bodies'] and x['player']==r[j-1]['player'] for j,x in enumerate(r) if j and x['tick']==r[j-1]['tick']))
ck('stale/authority/task/permission/consult duplicate rejected',all(k in [x['result'] for x in r] for k in ('denied_authority','denied_stale_tick','denied_duplicate_id','denied_revision','denied_no_pending_or_duplicate')))
for n in ('A-static','A-stationary'):
 a=rr[n];ck(n+' no effect commit',not any(x['result']=='effect_committed' for x in a) and task(a[-1])['effect'][3]==0)
 ck(n+' actual box stationary under control',abs(at(a,196)['bodies'][3]['pose'][2]-at(a,76)['bodies'][3]['pose'][2])<1)
 ck(n+' proof gate denies despite permission',at(a,197)['result']=='denied_physical_proof')
a=rr['A-approve'];ck('approval explicit alternate selected',at(a,18)['selected']==15004 and at(a,18)['route']['primary_target']==[-850,1100] and task(at(a,18))['navigation'][1]==1)
ck('approval no silent original rewrite',any(x['selected']==15003 and x['route'] and x['route']['primary_target']==[500,1100] for x in a if x['tick']>18) and a[-1]['schedule'][5]==1)
a=rr['A-ordinary-yield'];ck('ordinary effect denied yields to another task',any(x['selected']==15006 for x in a) and a[-1]['schedule'][5]==0);ck('regrant re-evaluates original actual position',any(x['selected']==15005 and x['route'] and x['route']['primary_target']==[-900,1100] for x in a if x['tick']>=13) and a[-1]['player']==[-900,1100])
ck('B wrong world no task or movement',rr['B-other'][0]['result']=='denied_authority' and all(x['schedule'][1]==0 for x in rr['B-other']))
# replay checkpoint cuts on command boundaries around active consultation, arrival/revoke, and effect
cmd=(I/'A-main-r15.txt').read_text().splitlines(keepends=True)
for cut in (13,16,62,63,70,76,196,197):
 # partition by first external expected tick at cut, do not split no-tick requests
 i=next(j for j,l in enumerate(cmd) if l.startswith('auth ') and int(l.split()[5])==cut)
 p=run(f'cut{cut}-first',''.join(cmd[:i]));q=run(f'cut{cut}-resume',''.join(cmd[i:]),state=p/'state.txt')
 for fn in ('state.txt','physics10.bin','physics12.bin','route.bin','task-stats.json','render-last.ppm','registry.tsv'):
  ck(f'cut{cut} exact {fn}',sha(q/fn)==sha(base/fn))
 ck(f'cut{cut} joined trace exact',(p/'trace.jsonl').read_bytes()+(q/'trace.jsonl').read_bytes()==(base/'trace.jsonl').read_bytes())
 ck(f'cut{cut} joined ledger exact',(p/'render-ledger.tsv').read_text().splitlines()+(q/'render-ledger.tsv').read_text().splitlines()[2:]==(base/'render-ledger.tsv').read_text().splitlines())
# Tampered author state even with outer digest must fail causal replay
p=T/'tamper';p.mkdir(exist_ok=True)
for fn in ('physics10.bin','physics12.bin','route.bin','state.txt'):shutil.copy(base/fn,p/fn)
s=(p/'state.txt').read_text().replace('G 15003 2 0','G 15003 2 1',1);(p/'state.txt').write_text(s);(p/'state.txt.sha256').write_text(sha(p/'state.txt')+'\n')
run('tamper-reject','wait 1\n',state=p/'state.txt',expected=1)
profiles=['perf-auto-fixed','perf-full-fixed','perf-auto-switch','perf-full-switch','perf-auto-continuous','perf-direct-continuous','perf-full-continuous','validate-continuous-two','validate-style','validate-low-switch','perf-old-observation']
metrics={}
for name in profiles:
 p=E/name
 for fn in ('state.txt','physics10.bin','physics12.bin','route.bin','task-stats.json','trace.jsonl','render-ledger.tsv','registry.tsv'):ck(name+' canonical '+fn,sha(p/fn)==sha(base/fn))
 d=json.loads((p/'render-stats.json').read_text());ck(name+' render diff',not any(d[k] for k in ('color_diff','depth_diff','native_diff')))
 vals=list(csv.DictReader((p/'timing.csv').open()));w=[float(x['total_wall_ms']) for x in vals];metrics[name]={'mean_wall_ms':statistics.mean(w),'p95_wall_ms':sorted(w)[int(.95*(len(w)-1))],'over8_333':sum(x>8.333 for x in w),'render_mean_cpu_ms':statistics.mean(float(x['render_cpu_ms']) for x in vals),'frame_reuses':d['frame_reuses']}
(E/'r15-timing-summary.json').write_text(json.dumps(metrics,indent=2)+'\n')
out={'PASS':sum(c['pass'] for c in checks),'FAIL':sum(not c['pass'] for c in checks),'checks':checks}
(E/'r15-results.json').write_text(json.dumps(out,indent=2)+'\n');print('R15',out['PASS'],out['FAIL']);print([c for c in checks if not c['pass']]);sys.exit(bool(out['FAIL']))
