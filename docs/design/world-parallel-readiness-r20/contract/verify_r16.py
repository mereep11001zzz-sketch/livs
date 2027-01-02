import csv,json,pathlib,hashlib,subprocess,shutil,sys,statistics,math
P=pathlib.Path(__file__).resolve().parent;I=P/'input';E=P/'evidence';T=E/'r16-audit';T.mkdir(exist_ok=True);B=P/'build/livs_w142_r16';A='A-alt78';Z='B-full-test-room'
checks=[];Q0=86400*185-1850
def ck(n,x,d=None):checks.append({'name':n,'pass':bool(x),'detail':d})
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def tr(p):return [json.loads(x) for x in (p/'trace.jsonl').read_text().splitlines()]
def at(rs,t,action=None):return [x for x in rs if x['tick']==t and (action is None or x['action']==action)][-1]
def run(n,cmd,layout=A,state='-',expected=0):
 out=T/n
 if out.exists():shutil.rmtree(out)
 c=T/(n+'.cmd');c.write_text(cmd)
 p=subprocess.run([str(B),'--r16',str(P/'w142-r16/FX01-original.glb'),str(I/(layout+'.glb')),str(I/(layout+'-fixture.tsv')),str(c),str(state),str(out),'0','0','1','0','1','0','1'],capture_output=True,text=True)
 (T/(n+'.log')).write_text(p.stdout+p.stderr);ck(n+' exit',p.returncode==expected,p.stderr.strip());return out
cases=['A-main','A-static','A-static-proof','A-stationary','A-expired','A-future','A-late-nav','A-far','B-other'];rr={n:tr(E/n) for n in cases};r=rr['A-main'];base=E/'A-main'
old={(int(x['tick']),int(x['body'])):[float(x[c]) for c in ('x_mm','y_mm','z_mm','qx','qy','qz','qw')] for x in csv.DictReader((I/'R10-E3-pose.csv').open()) if x['phase']=='continuous' and x['mode']=='0'}
new={(x['case'],int(x['tick']),int(x['body'])):([float(x[c]) for c in ('x_mm','y_mm','z_mm','qx','qy','qz','qw')],float(x['cmd_vx']),float(x['cmd_vz'])) for x in csv.DictReader((I/'R16-E3-pose.csv').open()) if x['phase']=='continuous'}
for name,rows in rr.items():
 p=E/name;ll=list(csv.DictReader((p/'render-ledger.tsv').open(),delimiter='\t'));actual=[]
 for x in rows:
  if actual and x['tick']==actual[-1]['tick']:continue
  if x['tick']>0:actual.append(x)
 ck(name+' ticks monotone exact', [int(x['tick']) for x in ll]==list(range(len(ll))) and [x['tick'] for x in actual]==list(range(1,len(ll))))
 ck(name+' rational world q per tick',all(x['clock']==[1,x['tick'],Q0+24*x['tick'],Q0] for x in rows) and all(int(x['world_q'])==Q0+24*int(x['tick']) for x in ll))
 ck(name+' same Liv physical identity',all(x['same_entity_player'] and x['physical_player_id']==x['bodies'][2]['id']=='liv:w131-aya' and x['player']==[round(x['bodies'][2]['pose'][0]),round(x['bodies'][2]['pose'][2])] for x in rows))
 ck(name+' exact continuous pose and projection ledger',all(x['bodies'][i]['pose']==[float(ll[x['tick']][f'body{i}_'+k]) for k in ('x_mm','y_mm','z_mm','qx','qy','qz','qw')] and x['bodies'][i]['id']==ll[x['tick']][f'body{i}_id'] for x in rows for i in range(4)))
 ck(name+' old native physical bodies independent exact',all(x['bodies'][i]['pose']==old[x['tick'],i] for x in rows for i in (0,1)))
 ck(name+' independent same-body and box full 7-component pose',all(x['bodies'][i+2]['pose']==new['A-static' if name=='A-static-proof' else name,x['tick'],i][0] for x in rows for i in (0,1)))
 ck(name+' independent actual drive command input exact',all([x['cmd_vx'],x['cmd_vz']]==list(new['A-static' if name=='A-static-proof' else name,x['tick'],0][1:]) for x in actual))
 prev=[-1000,700,1100];maxstep=0.;bad=[]
 for x in actual:
  pos=x['bodies'][2]['pose'][:3];step=math.dist(prev,pos);maxstep=max(maxstep,step)
  if step>20.1 or math.hypot(x['cmd_vx'],x['cmd_vz'])>1200:bad.append(x['tick'])
  prev=pos
 ck(name+' continuous finite speed bounded actual steps',not bad,maxstep)
 ck(name+' duplicate no tick holds exact body and clock',all(x['bodies']==rows[j-1]['bodies'] and x['clock']==rows[j-1]['clock'] for j,x in enumerate(rows) if j and x['tick']==rows[j-1]['tick']))
 dec=[x for x in rows if x['route'] and x['route']['decision']];fb=[x for x in rows if x['route'] and x['route']['feedback']]
 if dec:
  los=json.loads((E/f'los-{name}.json').read_text());ck(name+' independent actual eye LOS',los['PASS']==len(dec) and not los['FAIL'] and not los['unknown_truth_leak_cells'])
  ck(name+' actual grid digest',all(sha(p/'grids'/(x['route']['grid_hash']+'.bin'))==x['route']['grid_hash'] for x in dec))
  ck(name+' physical projected grid feedback only after actual body',all(not x['route']['committed'] or x['planned_cell']==x['route']['to'] for x in fb))
  ck(name+' original decision tick feedback distinct',all(any(y['route']['decision_tick']==x['route']['decision_tick'] and y['route']['from']==x['route']['from'] and y['route']['to']==x['route']['to'] for y in dec) for x in fb))
  ck(name+' counts exact',rows[-1]['decisions']==len(dec) and rows[-1]['feedbacks']==len(fb))
 d=json.loads((p/'render-stats.json').read_text());ck(name+' actual native render RGB/depth exact',d['validation'] and not any(d[k] for k in ('color_diff','depth_diff','native_diff')))
 ck(name+' final scheduler digest',rows[-1]['scheduler_after']==sha(p/'route.bin'))
ck('day rollover discrete exact',at(r,77)['clock'][2]<86400*185<=at(r,78)['clock'][2])
ck('actual arrival physically within25mm, not teleport',at(r,224)['arrival_tick']==224 and at(r,224)['task'][1]==4 and math.dist([500,1100],[at(r,224)['bodies'][2]['pose'][0],at(r,224)['bodies'][2]['pose'][2]])<=25)
ck('arrival not effect complete',at(r,224)['effect'][3]==0 and at(r,224)['schedule'][6]==0)
ck('revocation after actual arrival',at(r,273,'permission')['effect'][1:4]==[0,2,0])
ck('revoked before force, begin and commit denied',at(r,274)['result']=='denied_permission_window_or_position' and all(at(r,t)['cmd_vz']==0 and at(r,t)['result']=='denied_effect' for t in range(275,280)) and at(r,280)['result']=='denied_permission_window_or_position')
ck('regrant actual spatial eligibility',at(r,281)['effect'][1:4]==[1,3,0] and at(r,282,'effect_begin')['window'][4]==1 and at(r,282,'effect_begin')['body_box_distance_mm']<=600 and at(r,282,'effect_begin')['player_speed_mm_s']<=50)
ck('zero-input no credit, duration rejection',all(at(r,t)['effect_credit']==0 and at(r,t)['window'][6]==0 for t in range(283,288)) and at(r,288,'effect_commit')['result']=='denied_duration')
ck('force actual only authorized window',[x['tick'] for x in r if x['cmd_vz']]==list(range(289,409)) and all(x['clock'][2]-24<x['window'][1] and x['effect'][1] for x in r if x['cmd_vz']))
ck('measured contact and finite box displacement before receipt',at(r,408)['body_box_distance_mm']<=600 and at(r,408)['contact_steps']>0 and at(r,408)['bodies'][3]['pose'][2]-at(r,408)['effect_baseline_z']>=100 and at(r,408)['effect'][3]==0)
ck('world duration from actual executed interval only',at(r,408)['window'][6]==24*sum(x['effect_credit'] for x in r if x['tick']<=408) and at(r,408)['window'][6]>=at(r,408)['window'][2])
ck('effect committed once after actual body action',len([x for x in r if x['result']=='effect_committed'])==1 and at(r,409,'effect_commit')['effect']==[1,1,3,1,160031,408])
ck('duplicate effect same tick and distinct receipt rejected',[(x['tick'],x['result']) for x in r if x['action']=='effect_commit' and x['result'] in ('effect_committed','duplicate','denied_receipt_conflict')]==[(409,'effect_committed'),(409,'duplicate'),(409,'denied_receipt_conflict')])
for n in ('A-static','A-static-proof','A-stationary','A-expired','A-far'):
 a=rr[n];ck(n+' no effect commit',not any(x['result']=='effect_committed' for x in a) and a[-1]['effect'][3]==0)
a=rr['A-static'];ck('fixed box physical displacement zero',abs(at(a,408)['bodies'][3]['pose'][2]-at(a,288)['bodies'][3]['pose'][2])<1 and at(a,409)['result']=='denied_duration' and at(a,408)['window'][6]<at(a,408)['window'][2])
a=rr['A-static-proof'];ck('short duration passes but fixed box actual physical proof rejected',at(a,408)['window'][6]>=at(a,408)['window'][2] and abs(at(a,408)['bodies'][3]['pose'][2]-at(a,288)['bodies'][3]['pose'][2])<1 and at(a,409)['result']=='denied_effect_proof')
a=rr['A-stationary'];ck('no-input actual duration zero and no effect',at(a,408)['window'][6]==0 and at(a,409)['result']=='denied_duration')
a=rr['A-expired'];ck('window half-open close terminates force',all(x['cmd_vz']==0 for x in a if x['tick']>350) and at(a,350)['window'][4]==0 and at(a,409)['result']=='denied_permission_window_or_position')
a=rr['A-future'];ck('future task cannot move before open',all(x['cmd_vx']==0 for x in a if x['tick']<=60) and any(x['cmd_vx'] for x in a if x['tick']>60) and a[-1]['task'][1]==4)
a=rr['A-late-nav'];ck('late navigation no semantic completion',a[-1]['task'][1]==5 and a[-1]['arrival_tick']==-1 and a[-1]['effect'][3]==0)
a=rr['A-far'];ck('actual far body cannot reserve or apply force',a[-1]['task'][1]==4 and at(a,153)['body_box_distance_mm']>600 and at(a,153)['result']=='denied_permission_window_or_position' and not any(x['cmd_vz'] for x in a))
a=rr['B-other'];ck('wrong-world no task and no effect',a[0]['result']=='denied_authority' and a[-1]['schedule'][1]==0 and all(x['cmd_vx']==x['cmd_vz']==0 for x in a))
# split actual history batch at arbitrary physical tick, including pending route/effect and day rollover
lines=(I/'A-main-r16.txt').read_text().splitlines()
def split(cut):
 before=[];after=[];tick=0
 for l in lines:
  v=l.split()
  if v[0]=='wait':n=int(v[1]);batch=True
  else:
   expected=int(v[5]);batch=v[6] in ('S','F') and len(v)==(8 if v[6]=='S' else 9);n=int(v[-1]) if batch else (1 if expected==tick else 0)
   if v[6] in ('G','B','C') and expected==tick:
    # identify no-tick replay rows from native trace results
    if expected==273 and v[6]=='G' or expected==282 and v[6]=='B' or expected==409 and v[6]=='C':n=0
   if v[4]!='lease-r16-aya':n=0
  if tick<cut<tick+n and batch:
   n1=cut-tick;n2=n-n1;u=v.copy();u[-1]=str(n1);before.append(' '.join(u));u=v.copy();u[-1]=str(n2)
   if u[0]=='auth':u[5]=str(cut)
   after.append(' '.join(u))
  elif tick<cut:before.append(l)
  else:after.append(l)
  tick+=n
 return '\n'.join(before)+'\n','\n'.join(after)+'\n'
for cut in (4,78,223,224,272,281,282,350,408,409):
 aa,bb=split(cut);p=run('cut'+str(cut)+'-first',aa);q=run('cut'+str(cut)+'-resume',bb,state=p/'state.txt')
 for fn in ('state.txt','physics10.bin','physics12.bin','route.bin','task-stats.json','render-last.ppm','registry.tsv'):ck(f'cut{cut} exact {fn}',sha(q/fn)==sha(base/fn))
 ck(f'cut{cut} joined trace exact',(p/'trace.jsonl').read_bytes()+(q/'trace.jsonl').read_bytes()==(base/'trace.jsonl').read_bytes())
 ck(f'cut{cut} joined ledger exact',(p/'render-ledger.tsv').read_text().splitlines()+(q/'render-ledger.tsv').read_text().splitlines()[2:]==(base/'render-ledger.tsv').read_text().splitlines())
p=T/'tamper';p.mkdir(exist_ok=True)
for fn in ('physics10.bin','physics12.bin','route.bin','state.txt'):shutil.copy(base/fn,p/fn)
s=(p/'state.txt').read_text().replace('G 2 0','G 2 1',1);(p/'state.txt').write_text(s);(p/'state.txt.sha256').write_text(sha(p/'state.txt')+'\n')
run('tamper-reject','wait 1\n',state=p/'state.txt',expected=1)
profiles=['perf-auto-fixed','perf-full-fixed','perf-duplicate-fixed','perf-auto-switch','perf-duplicate-switch','perf-auto-continuous','perf-direct-continuous','perf-full-continuous','validate-continuous-two','validate-style','validate-low-switch']
metrics={}
for name in profiles:
 p=E/name
 for fn in ('state.txt','physics10.bin','physics12.bin','route.bin','task-stats.json','trace.jsonl','render-ledger.tsv','registry.tsv'):ck(name+' canonical '+fn,sha(p/fn)==sha(base/fn))
 d=json.loads((p/'render-stats.json').read_text());ck(name+' render diff',not any(d[k] for k in ('color_diff','depth_diff','native_diff')))
 vals=list(csv.DictReader((p/'timing.csv').open()));w=[float(x['total_wall_ms']) for x in vals];metrics[name]={'mean_wall_ms':statistics.mean(w),'p95_wall_ms':sorted(w)[int(.95*(len(w)-1))],'over8_333':sum(x>8.333 for x in w),'render_mean_cpu_ms':statistics.mean(float(x['render_cpu_ms']) for x in vals),'frame_reuses':d['frame_reuses']}
(E/'r16-timing-summary.json').write_text(json.dumps(metrics,indent=2)+'\n')
out={'PASS':sum(c['pass'] for c in checks),'FAIL':sum(not c['pass'] for c in checks),'checks':checks};(E/'r16-results.json').write_text(json.dumps(out,indent=2)+'\n');print('R16',out['PASS'],out['FAIL']);print([c for c in checks if not c['pass']]);sys.exit(bool(out['FAIL']))
