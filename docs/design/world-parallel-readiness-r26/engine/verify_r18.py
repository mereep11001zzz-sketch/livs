import csv,json,pathlib,hashlib,subprocess,shutil,sys,statistics,math
P=pathlib.Path(__file__).resolve().parent;I=P/'input';E=P/'evidence';T=E/'r18-audit';T.mkdir(exist_ok=True);B=P/'build/livs_w142_r18';A='A-alt78';Z='B-full-test-room'
checks=[];Q0=5832819600;CLOSE=5832828000
def ck(n,x,d=None):checks.append({'name':n,'pass':bool(x),'detail':d})
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def tr(p):return [json.loads(x) for x in (p/'trace.jsonl').read_text().splitlines()]
def at(rs,t,action=None):return [x for x in rs if x['tick']==t and (action is None or x['action']==action)][-1]
def actual(rows):
 out=[];prev=-1
 for x in rows:
  if x['tick']>prev and x['tick']>0:out.append(x)
  prev=x['tick']
 return out
def task(x,id):return next(y for y in x['tasks'] if y['id']==id)
def run(n,cmd,layout=A,state='-',expected=0,cadence=0):
 out=T/n
 if out.exists():shutil.rmtree(out)
 c=T/(n+'.cmd');c.write_text(cmd)
 p=subprocess.run([str(B),'--r18',str(P/'w142-r18/FX01-original.glb'),str(I/(layout+'.glb')),str(I/(layout+'-fixture.tsv')),str(c),str(state),str(out),'0',str(cadence),'1','0','1','0','2'],capture_output=True,text=True)
 (T/(n+'.log')).write_text(p.stdout+p.stderr);ck(n+' exit',p.returncode==expected,p.stderr.strip());return out
cases=['A-main','A-incidental','A-blocked-staging','B-other'];rr={n:tr(E/n) for n in cases};r=rr['A-main'];base=E/'A-main'
old={(int(x['tick']),int(x['body'])):[float(x[c]) for c in ('x_mm','y_mm','z_mm','qx','qy','qz','qw')] for x in csv.DictReader((I/'R10-E3-pose.csv').open()) if x['phase']=='continuous' and x['mode']=='0'}
new={(x['case'],int(x['tick']),int(x['body'])):([float(x[c]) for c in ('x_mm','y_mm','z_mm','qx','qy','qz','qw')],float(x['cmd_vx']),float(x['cmd_vz']),[int(x[k]) for k in ('pa_added','pa_persisted','pb_added','pb_persisted','ab_added','ab_persisted')]) for x in csv.DictReader((I/'R18-E3-continuous.csv').open()) if x['phase']=='continuous'}
for name,rows in rr.items():
 p=E/name;ll=list(csv.DictReader((p/'render-ledger.tsv').open(),delimiter='\t'));ar=actual(rows)
 ck(name+' actual ticks monotone',[int(x['tick']) for x in ll]==list(range(len(ll))) and [x['tick'] for x in ar]==list(range(1,len(ll))))
 ck(name+' exact integer world q',all(x['clock']==[1,x['tick'],Q0+24*x['tick'],Q0] for x in rows) and all(int(x['world_q'])==Q0+24*int(x['tick']) for x in ll))
 ck(name+' same actor and two distinct object IDs',all(x['physical_player_id']==x['bodies'][2]['id']=='liv:w131-aya' and x['bodies'][3]['id']=='object:r11-diagnostic-box' and x['bodies'][4]['id']=='object:r18-household-B' and x['player']==[round(x['bodies'][2]['pose'][0]),round(x['bodies'][2]['pose'][2])] for x in rows))
 ck(name+' exact five-body authority ledger',all(x['bodies'][i]['pose']==[float(ll[x['tick']][f'body{i}_'+k]) for k in ('x_mm','y_mm','z_mm','qx','qy','qz','qw')] and x['bodies'][i]['id']==ll[x['tick']][f'body{i}_id'] for x in rows for i in range(5)))
 ck(name+' old R10 bodies fixed reference through600',all(x['bodies'][i]['pose']==old[x['tick'],i] for x in rows if x['tick']<=600 for i in (0,1)))
 ck(name+' independent actual three physical bodies exact',all(x['bodies'][i+2]['pose']==new[name,x['tick'],i][0] for x in rows for i in (0,1,2)))
 ck(name+' independent command-only drive input exact',all([x['cmd_vx'],x['cmd_vz']]==list(new[name,x['tick'],0][1:3]) for x in ar))
 ck(name+' independent pair contacts exact',all(x['pair_contacts']==new[name,x['tick'],0][3] for x in ar))
 ck(name+' one physical hold max',all(sum(y['binding'][4] for y in x['tasks'])<=1 and x['hold']==next((y['id'] for y in x['tasks'] if y['binding'][4]),0) for x in rows))
 ck(name+' stale no additional tick or physical or binding state',all(x['bodies']==rows[j-1]['bodies'] and x['clock']==rows[j-1]['clock'] and x['tasks']==rows[j-1]['tasks'] and x['hold']==rows[j-1]['hold'] for j,x in enumerate(rows) if j and x['tick']==rows[j-1]['tick']))
 dec=[x for x in rows if x['route'] and x['route']['decision']];fb=[x for x in rows if x['route'] and x['route']['feedback']]
 if dec:
  los=json.loads((E/f'los-{name}.json').read_text());ck(name+' independent F07 actual eye raw grids',los['PASS']==len(dec) and not los['FAIL'] and not los['unknown_truth_leak_cells'])
  ck(name+' exact grid SHA',all(sha(p/'grids'/(x['route']['grid_hash']+'.bin'))==x['route']['grid_hash'] for x in dec))
  ck(name+' physical projected cell feedback exact',all(not x['route']['committed'] or x['planned_cell']==x['route']['to'] for x in fb))
  ck(name+' actual intent feedback count',rows[-1]['decisions']==len(dec) and rows[-1]['feedbacks']==len(fb))
 # actual continuous movement not 50mm teleport
 prev=[-1000,700,1100];mx=0
 for x in ar:
  a=x['bodies'][2]['pose'][:3];mx=max(mx,math.dist(a,prev));prev=a
 ck(name+' finite actual physical displacement',mx<20.1,mx)
 d=json.loads((p/'render-stats.json').read_text());ck(name+' native RGB/depth exact',not any(d[k] for k in ('color_diff','depth_diff','native_diff')) and (d['validation'] or name=='A-blocked-staging'))
 ck(name+' final scheduler archive digest',rows[-1]['scheduler_after']==sha(p/'route.bin'))
 # each actual bound start uses previous measured target full float pose, integer E1 projection
 for j,x in enumerate(rows):
  if x['result']=='object_bound':
   y=task(x,x['task_id']);i=3 if x['object_id']==101 else 4;pre=rows[j-1]['bodies'][i]['pose']
   ck(name+' exact measured baseline '+str(x['task_id']),y['baseline_pose']==pre and y['start_pose_mm']==[round(v) for v in pre[:3]] and y['binding'][:4]==[x['object_id'],x['grant_id'],x['lease_epoch'],x['baseline_receipt']])
ck('A physical action single effect under old grant',at(r,415)['result']=='effect_committed' and task(at(r,415),18001)['binding'][0:7]==[101,1001,1,5001,1,1,180031])
ck('successor A calendar booking at exact midnight pre350',at(r,351)['result']=='calendar_booked' and task(at(r,351),18002)['binding'][8:]==[1,350] and task(at(r,351),18002)['occurrence'][3]==CLOSE and at(r,350)['clock'][2]==CLOSE)
ck('B independent resource calendar booking while old hold persists',at(r,352)['result']=='calendar_booked' and task(at(r,352),18003)['binding'][8:]==[1,351] and at(r,352)['hold']==18001 and task(at(r,352),18003)['window'][3]==102)
ck('adjacent both physical starts deferred while A active',all(at(r,t)['result']=='denied_existing_hold' and at(r,t)['hold']==18001 for t in (353,354)) and at(r,355)['result']=='denied_effect' and at(r,355)['cmd_vx']==0)
ck('A-B actual contact incidental B physical displacement retained',sum(bool(x['pair_contacts'][4] or x['pair_contacts'][5]) for x in actual(r) if x['tick']<=418)>0 and at(r,418)['bodies'][4]['pose'][0]-at(r,282)['bodies'][4]['pose'][0]>100 and not any(x['pair_contacts'][2] or x['pair_contacts'][3] for x in actual(r) if x['tick']<=1007))
ck('incidental-only B no receipt no direct B action',task(at(r,414),18003)['binding'][3:7]==[0,0,0,0] and at(r,414)['result']=='denied_binding_grant_or_baseline' and task(rr['A-incidental'][-1],18003)['effect'][3]==0)
ck('A hold persists even after committed effect until release',at(r,415)['hold']==18001 and at(r,416)['result']==at(r,417)['result']=='denied_existing_hold' and at(r,418)['result']=='released' and at(r,418)['hold']==0)
ck('same A successor now actual fresh baseline and hold',at(r,499,'begin')['result']=='object_bound' and at(r,499,'begin')['hold']==18002 and task(at(r,499,'begin'),18002)['start_pose_mm']==[1126,400,1100] and task(at(r,499,'begin'),18002)['binding'][:4]==[101,1002,2,5002])
ck('stale old release/receipt and cross-task old receipt cannot mutate successor',len([x for x in r if x['tick']==499 and x['result']=='stale_rejected_no_tick'])==3 and all(x['hold']==18002 for x in r if x['tick']==499))
ck('successor zero drive cannot commit incidental old A work',at(r,505)['result']=='denied_duration' and task(at(r,505),18002)['effect'][3]==0 and at(r,506)['result']=='released' and at(r,507)['result']=='updated')
ck('B actual new staging position and object-specific baseline',at(r,1008,'begin')['result']=='object_bound' and at(r,1008,'begin')['hold']==18003 and task(at(r,1008,'begin'),18003)['start_pose_mm']==[1626,400,1100] and task(at(r,1008,'begin'),18003)['binding'][:4]==[102,1003,3,5003] and math.dist(at(r,1008,'begin')['bodies'][2]['pose'][::2][:2],at(r,418)['bodies'][2]['pose'][::2][:2])>100)
ck('old receipt/release and cross-task baseline cannot mutate B hold',len([x for x in r if x['tick']==1008 and x['result']=='stale_rejected_no_tick'])==3 and all(x['hold']==18003 for x in r if x['tick']==1008))
ck('authentic B direct contact and new measured displacement',task(at(r,1128),18003)['target_contact_steps']>=1 and at(r,1128)['bodies'][4]['pose'][2]-task(at(r,1128),18003)['baseline_pose'][2]>=100 and task(at(r,1128),18003)['effect'][3]==0)
ck('B actual separate receipt under current binding',at(r,1129)['result']=='effect_committed' and task(at(r,1129),18003)['binding'][0:7]==[102,1003,3,5003,1,1,180033] and at(r,1130)['hold']==0)
ck('exactly A and B receipts, never successor',[(x['task_id'],x['receipt'],x['tick']) for x in r if x['result']=='effect_committed']==[(18001,180031,415),(18003,180033,1129)])
a=rr['A-blocked-staging'];ck('historical failed staging retains actual A effect and B displacement, no B receipt',task(a[-1],18001)['effect'][3]==1 and task(a[-1],18002)['binding'][5]==task(a[-1],18003)['binding'][5]==0 and task(a[-1],18003)['binding'][3]==0)
ck('wrong world denied without booking or hold',rr['B-other'][0]['result']=='denied_authority' and rr['B-other'][-1]['tasks']==[] and rr['B-other'][-1]['hold']==0)
# split actual command stream incl pending route, adjacent booking, old/new holds
def split(path,cut):
 lines=path.read_text().splitlines();before=[];after=[];tick=0
 for l in lines:
  v=l.split()
  if v[0]=='wait':n=int(v[-1]);batch=True
  else:
   expected=int(v[5]);batch=v[6] in ('S','F') and len(v)==(8 if v[6]=='S' else 11);n=int(v[-1]) if batch else (1 if expected==tick and v[6]!='Z' else 0)
   if v[4]!='lease-r18-aya':n=0
  if tick<cut<tick+n and batch:
   u=v.copy();u[-1]=str(cut-tick);before.append(' '.join(u));u=v.copy();u[-1]=str(tick+n-cut)
   if u[0]=='auth':u[5]=str(cut)
   after.append(' '.join(u))
  elif tick<cut:before.append(l)
  else:after.append(l)
  tick+=n
 return '\n'.join(before)+'\n','\n'.join(after)+'\n'
for cut in (4,282,350,352,415,418,499,506,600,1008,1129,1130):
 aa,bb=split(I/'A-main-r18.txt',cut);p=run('cut'+str(cut)+'-first',aa);q=run('cut'+str(cut)+'-resume',bb,state=p/'state.txt')
 for fn in ('state.txt','physics10.bin','physics12.bin','route.bin','task-stats.json','render-last.ppm','registry.tsv'):ck(f'cut{cut} exact {fn}',sha(q/fn)==sha(base/fn))
 ck(f'cut{cut} joined trace exact',(p/'trace.jsonl').read_bytes()+(q/'trace.jsonl').read_bytes()==(base/'trace.jsonl').read_bytes())
 ck(f'cut{cut} joined ledger exact',(p/'render-ledger.tsv').read_text().splitlines()+(q/'render-ledger.tsv').read_text().splitlines()[2:]==(base/'render-ledger.tsv').read_text().splitlines())
p=run('rerender-final','',state=base/'state.txt',cadence=2)
for fn in ('state.txt','physics10.bin','physics12.bin','route.bin','render-last.ppm'):ck('rerender no extra clock or receipt '+fn,sha(p/fn)==sha(base/fn))
p=T/'tamper';p.mkdir(exist_ok=True)
for fn in ('physics10.bin','physics12.bin','route.bin','state.txt'):shutil.copy(base/fn,p/fn)
s=(p/'state.txt').read_text().replace('C 18003 5003 180033','C 18003 5001 180031',1);(p/'state.txt').write_text(s);(p/'state.txt.sha256').write_text(sha(p/'state.txt')+'\n')
run('tamper-baseline-receipt','wait 1\n',state=p/'state.txt',expected=1)
metrics={}
for name in ['perf-adaptive-fixed','perf-rank-fixed','perf-duplicate-fixed','perf-full-fixed','validate-continuous-two','validate-skipped','validate-style']:
 p=E/name
 for fn in ('state.txt','physics10.bin','physics12.bin','route.bin','task-stats.json','trace.jsonl','render-ledger.tsv','registry.tsv'):ck(name+' canonical '+fn,sha(p/fn)==sha(base/fn))
 d=json.loads((p/'render-stats.json').read_text());ck(name+' exact render diff',not any(d[k] for k in ('color_diff','depth_diff','native_diff')))
 vals=list(csv.DictReader((p/'timing.csv').open()));w=[float(x['total_wall_ms']) for x in vals];metrics[name]={'mean_wall_ms':statistics.mean(w),'p95_wall_ms':sorted(w)[int(.95*(len(w)-1))],'over8_333':sum(x>8.333 for x in w),'render_mean_cpu_ms':statistics.mean(float(x['render_cpu_ms']) for x in vals)}
(E/'r18-timing-summary.json').write_text(json.dumps(metrics,indent=2)+'\n')
out={'PASS':sum(c['pass'] for c in checks),'FAIL':sum(not c['pass'] for c in checks),'checks':checks};(E/'r18-results.json').write_text(json.dumps(out,indent=2)+'\n');print('R18',out['PASS'],out['FAIL']);print([c for c in checks if not c['pass']]);sys.exit(bool(out['FAIL']))
