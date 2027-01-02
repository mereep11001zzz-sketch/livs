import csv,json,pathlib,hashlib,subprocess,shutil,sys,statistics,math
P=pathlib.Path(__file__).resolve().parent;I=P/'input';E=P/'evidence';T=E/'r17-audit';T.mkdir(exist_ok=True);B=P/'build/livs_w142_r17';A='A-alt78';Z='B-full-test-room'
checks=[];CLOSE=5832828000;Q0=CLOSE-8400;Q1=CLOSE-925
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
def civil(q,offset):
 sec,sub=divmod(q+offset*60*185,185);day,ss=divmod(sec,86400);yr,day=divmod(day,365);m=1
 for n in [31,28,31,30,31,30,31,31,30,31,30,31]:
  if day<n:break
  day-=n;m+=1
 h,ss=divmod(ss,3600);mi,ss=divmod(ss,60);return [2301+yr,m,day+1,h,mi,ss,sub]
def run(n,cmd,layout=A,state='-',expected=0,timeline=0,viewer=-180,cadence=0):
 out=T/n
 if out.exists():shutil.rmtree(out)
 c=T/(n+'.cmd');c.write_text(cmd)
 p=subprocess.run([str(B),'--r17',str(P/'w142-r17/FX01-original.glb'),str(I/(layout+'.glb')),str(I/(layout+'-fixture.tsv')),str(c),str(state),str(out),'0',str(cadence),'1','0','1','0','2',str(timeline),str(viewer),'1'],capture_output=True,text=True)
 (T/(n+'.log')).write_text(p.stdout+p.stderr);ck(n+' exit',p.returncode==expected,p.stderr.strip());return out
cases=['A-finish','A-strict','A-revoke','A-late-start','A-future','B-other'];rr={n:tr(E/n) for n in cases};r=rr['A-finish'];base=E/'A-finish'
old={(int(x['tick']),int(x['body'])):[float(x[c]) for c in ('x_mm','y_mm','z_mm','qx','qy','qz','qw')] for x in csv.DictReader((I/'R10-E3-pose.csv').open()) if x['phase']=='continuous' and x['mode']=='0'}
new={(x['case'],int(x['tick']),int(x['body'])):([float(x[c]) for c in ('x_mm','y_mm','z_mm','qx','qy','qz','qw')],float(x['cmd_vx']),float(x['cmd_vz'])) for x in csv.DictReader((I/'R17-E3-pose.csv').open()) if x['phase']=='continuous'}
for name,rows in rr.items():
 p=E/name;ll=list(csv.DictReader((p/'render-ledger.tsv').open(),delimiter='\t'));ar=actual(rows);q0=Q1 if name=='A-future' else Q0
 ck(name+' ticks monotone exact',[int(x['tick']) for x in ll]==list(range(len(ll))) and [x['tick'] for x in ar]==list(range(1,len(ll))))
 ck(name+' exact world q integer rational',all(x['clock']==[1,x['tick'],q0+24*x['tick'],q0] for x in rows) and all(int(x['world_q'])==q0+24*int(x['tick']) for x in ll))
 ck(name+' independent 365day civil venue and viewer',all(x['venue_civil']==civil(x['clock'][2],120) and x['viewer_civil']==civil(x['clock'][2],-180) for x in rows) and all(json.loads(x['venue_civil'])==civil(int(x['world_q']),120) and json.loads(x['viewer_civil'])==civil(int(x['world_q']),-180) for x in ll))
 ck(name+' same actor continuous physical identity',all(x['same_entity_player'] and x['physical_player_id']==x['bodies'][2]['id']=='liv:w131-aya' and x['player']==[round(x['bodies'][2]['pose'][0]),round(x['bodies'][2]['pose'][2])] for x in rows))
 ck(name+' exact physical ledger',all(x['bodies'][i]['pose']==[float(ll[x['tick']][f'body{i}_'+k]) for k in ('x_mm','y_mm','z_mm','qx','qy','qz','qw')] and x['bodies'][i]['id']==ll[x['tick']][f'body{i}_id'] for x in rows for i in range(4)))
 ck(name+' old two box reference exact',all(x['bodies'][i]['pose']==old[x['tick'],i] for x in rows for i in (0,1)))
 ck(name+' independent same-body and box exact seven components',all(x['bodies'][i+2]['pose']==new[name,x['tick'],i][0] for x in rows for i in (0,1)))
 ck(name+' independent actual physical command input exact',all([x['cmd_vx'],x['cmd_vz']]==list(new[name,x['tick'],0][1:]) for x in ar))
 ck(name+' duplicate no extra world or physical tick',all(x['bodies']==rows[j-1]['bodies'] and x['clock']==rows[j-1]['clock'] for j,x in enumerate(rows) if j and x['tick']==rows[j-1]['tick']))
 d=json.loads((p/'render-stats.json').read_text());ck(name+' RGB/depth independent native exact',d['validation'] and not any(d[k] for k in ('color_diff','depth_diff','native_diff')))
 ck(name+' final route digest',rows[-1]['scheduler_after']==sha(p/'route.bin'))
 dec=[x for x in rows if x['route'] and x['route']['decision']]
 if dec:
  los=json.loads((E/f'los-{name}.json').read_text());ck(name+' independent F07 actual eye LOS',los['PASS']==len(dec) and not los['FAIL'] and not los['unknown_truth_leak_cells'])
  ck(name+' all grid SHA exact',all(sha(p/'grids'/(x['route']['grid_hash']+'.bin'))==x['route']['grid_hash'] for x in dec))
 if name!='B-other':
  x=rows[-1];policy=0 if name in ('A-strict','A-future') else 1;oid=170002 if name=='A-future' else 170001
  ck(name+' immutable occurrence revision ID policy',all(x['occurrence'][0:3]==[oid,1,1] and x['occurrence'][5]==policy and x['occurrence'][3]==(CLOSE if name=='A-future' else CLOSE-120*185) and x['occurrence'][4]==(CLOSE+120*185 if name=='A-future' else CLOSE) for x in rows if x['task'][0]))
ck('aligned exact local year boundary',at(r,349)['venue_civil'][:3]==[2301,12,31] and at(r,350)['venue_civil']==[2302,1,1,0,0,0,0] and at(r,350)['viewer_civil'][:3]==[2301,12,31])
ck('nonaligned local opening no leap',at(rr['A-future'],38)['clock'][2]==CLOSE-13 and at(rr['A-future'],39)['clock'][2]==CLOSE+11 and at(rr['A-future'],39)['venue_civil']==[2302,1,1,0,0,0,11])
ck('future occurrence no physical movement before admission',all(x['cmd_vx']==0 for x in rr['A-future'] if x['tick']<=39) and any(x['cmd_vx'] for x in rr['A-future'] if x['tick']>39))
ck('same preclose actual physical stream',all(at(r,t)['bodies']==at(rr['A-strict'],t)['bodies'] and [at(r,t)['cmd_vx'],at(r,t)['cmd_vz']]==[at(rr['A-strict'],t)['cmd_vx'],at(rr['A-strict'],t)['cmd_vz']] for t in range(1,350)) and at(r,350)['bodies']==at(rr['A-strict'],350)['bodies'])
ck('strict half-open cutoff no force past close',at(rr['A-strict'],350)['window'][4]==0 and not any(x['cmd_vz'] for x in rr['A-strict'] if x['tick']>350))
ck('strict same actual physical trajectory as revoked finish',all(x['bodies']==at(rr['A-revoke'],x['tick'])['bodies'] for x in actual(rr['A-strict'])))
ck('strict no rollback of actual momentum or position',at(rr['A-strict'],439)['bodies'][3]['pose'][2]>at(rr['A-strict'],350)['bodies'][3]['pose'][2] and at(rr['A-strict'],439)['effect'][3]==0)
ck('explicit finish existing remains reserved across close',at(r,350)['window'][4]==1 and at(r,350)['occurrence'][5:8]==[1,2880,1] and any(x['cmd_vz'] for x in r if x['tick']>350))
ck('new begin explicitly denied even with existing reservation',any(x['tick']==350 and x['result']=='late_begin_denied_existing_only' and x['window'][4]==1 for x in r))
ck('finish only actual duration and contact before grace',at(r,408)['contact_steps']>0 and at(r,408)['window'][6]>=at(r,408)['window'][2] and at(r,408)['clock'][2]<CLOSE+2880 and at(r,408)['bodies'][3]['pose'][2]-at(r,408)['effect_baseline_z']>=100)
ck('receipt once no extra tick',[(x['tick'],x['result']) for x in r if x['action']=='effect_commit' and x['result'] in ('effect_committed','duplicate','denied_receipt_conflict')]==[(409,'effect_committed'),(409,'duplicate'),(409,'denied_receipt_conflict')] and r[-1]['effect']==[1,1,3,1,170031,408])
a=rr['A-revoke'];ck('finish existing revocation closes hold at boundary',at(a,351)['effect'][1:4]==[0,4,0] and at(a,351)['window'][4]==0 and at(a,352)['result']=='denied_revision_or_expiry' and not any(x['cmd_vz'] for x in a if x['tick']>350) and a[-1]['effect'][3]==0)
a=rr['A-late-start'];ck('no new admission after close despite finish policy',at(a,351)['result']=='denied_permission_window_or_position' and not any(x['cmd_vz'] for x in a) and a[-1]['effect'][3]==0)
ck('future actual arrival after local occurrence opens',rr['A-future'][-1]['arrival_tick']==261 and rr['A-future'][-1]['effect'][3]==0)
ck('B no authorization task no occurrence',rr['B-other'][0]['result']=='denied_authority' and rr['B-other'][-1]['occurrence']==[0]*8)
# split exact command stream at physical ticks, including nonaligned midnight
def split(path,cut):
 lines=path.read_text().splitlines();before=[];after=[];tick=0
 for l in lines:
  v=l.split()
  if v[0]=='wait':n=int(v[1]);batch=True
  else:
   expected=int(v[5]);batch=v[6] in ('S','F') and len(v)==(8 if v[6]=='S' else 9);n=int(v[-1]) if batch else (1 if expected==tick else 0)
   if expected==tick and ((expected==273 and v[6]=='G') or (expected==282 and v[6]=='B') or (expected==350 and v[6]=='B' and 'finish' in path.name) or (expected==409 and v[6]=='C')):n=0
   if v[4]!='lease-r17-aya':n=0
  if tick<cut<tick+n and batch:
   u=v.copy();u[-1]=str(cut-tick);before.append(' '.join(u));u=v.copy();u[-1]=str(tick+n-cut)
   if u[0]=='auth':u[5]=str(cut)
   after.append(' '.join(u))
  elif tick<cut:before.append(l)
  else:after.append(l)
  tick+=n
 return '\n'.join(before)+'\n','\n'.join(after)+'\n'
for case,cuts,tl in [('A-finish',[4,282,349,350,351,408,409],0),('A-strict',[349,350,351],0),('A-future',[38,39],1)]:
 for cut in cuts:
  aa,bb=split(I/(case+'-r17.txt'),cut);p=run(case+'-cut'+str(cut)+'-first',aa,timeline=tl);q=run(case+'-cut'+str(cut)+'-resume',bb,state=p/'state.txt',timeline=tl);ref=E/case
  for fn in ('state.txt','physics10.bin','physics12.bin','route.bin','task-stats.json','render-last.ppm','registry.tsv'):ck(f'{case} cut{cut} exact {fn}',sha(q/fn)==sha(ref/fn))
  ck(f'{case} cut{cut} joined trace exact',(p/'trace.jsonl').read_bytes()+(q/'trace.jsonl').read_bytes()==(ref/'trace.jsonl').read_bytes())
  ck(f'{case} cut{cut} joined ledger exact',(p/'render-ledger.tsv').read_text().splitlines()+(q/'render-ledger.tsv').read_text().splitlines()[2:]==(ref/'render-ledger.tsv').read_text().splitlines())
# pure rerender, viewer display different but authority state/physics/receipt unchanged
p=run('rerender-final-viewer-venue','',state=base/'state.txt',viewer=120,cadence=2)
for fn in ('state.txt','physics10.bin','physics12.bin','route.bin','render-last.ppm'):ck('rerender no clock advance '+fn,sha(p/fn)==sha(base/fn))
ck('rerender trace empty, one original ledger state',not (p/'trace.jsonl').read_bytes() and len((p/'render-ledger.tsv').read_text().splitlines())==2)
p=T/'tamper';p.mkdir(exist_ok=True)
for fn in ('physics10.bin','physics12.bin','route.bin','state.txt'):shutil.copy(base/fn,p/fn)
s=(p/'state.txt').read_text().replace('T 17001 170001 500 1100 0 1 60 120','T 17001 170001 500 1100 0 0 60 0',1);(p/'state.txt').write_text(s);(p/'state.txt.sha256').write_text(sha(p/'state.txt')+'\n')
run('tamper-occurrence-policy','wait 1\n',state=p/'state.txt',expected=1)
profiles=['perf-adaptive-fixed','perf-rank-fixed','perf-duplicate-fixed','perf-full-fixed','perf-adaptive-switch','perf-rank-switch','perf-duplicate-switch','perf-adaptive-continuous','validate-continuous-two','validate-style','validate-low-switch','perf-reference-observation','validate-skipped','validate-viewer-venue']
metrics={}
for name in profiles:
 p=E/name
 for fn in ('state.txt','physics10.bin','physics12.bin','route.bin','registry.tsv'):ck(name+' canonical '+fn,sha(p/fn)==sha(base/fn))
 if name!='validate-viewer-venue':
  for fn in ('task-stats.json','trace.jsonl','render-ledger.tsv'):ck(name+' canonical '+fn,sha(p/fn)==sha(base/fn))
 else:
  def auth_rows(path):return [{k:v for k,v in x.items() if k not in ('viewer_civil','viewer_offset_minutes')} for x in tr(path)]
  ck(name+' viewer only display changed',auth_rows(p)==auth_rows(base) and all(x['viewer_civil']==x['venue_civil'] for x in tr(p)))
 d=json.loads((p/'render-stats.json').read_text());ck(name+' exact render diff',not any(d[k] for k in ('color_diff','depth_diff','native_diff')))
 vals=list(csv.DictReader((p/'timing.csv').open()));w=[float(x['total_wall_ms']) for x in vals];metrics[name]={'mean_wall_ms':statistics.mean(w),'p95_wall_ms':sorted(w)[int(.95*(len(w)-1))],'over8_333':sum(x>8.333 for x in w),'render_mean_cpu_ms':statistics.mean(float(x['render_cpu_ms']) for x in vals),'frame_reuses':d['frame_reuses']}
(E/'r17-timing-summary.json').write_text(json.dumps(metrics,indent=2)+'\n')
out={'PASS':sum(c['pass'] for c in checks),'FAIL':sum(not c['pass'] for c in checks),'checks':checks};(E/'r17-results.json').write_text(json.dumps(out,indent=2)+'\n');print('R17',out['PASS'],out['FAIL']);print([c for c in checks if not c['pass']]);sys.exit(bool(out['FAIL']))
