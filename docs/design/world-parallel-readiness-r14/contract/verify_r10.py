import csv,json,pathlib,hashlib,subprocess,shutil,sys
P=pathlib.Path(__file__).resolve().parent;I=P/'input';E=P/'evidence';T=E/'r10-audit';T.mkdir(exist_ok=True);B=P/'build/livs_w142_r10';A='A-alt78';Z='B-full-test-room'
checks=[]
def ck(n,x,d=None):checks.append({'name':n,'pass':bool(x),'detail':d})
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def tr(p):return [json.loads(x) for x in (p/'trace.jsonl').read_text().splitlines()]
def led(p):return list(csv.DictReader((p/'render-ledger.tsv').open(),delimiter='\t'))
def run(n,cmd,layout=A,state='-',mode=1,expected=0):
 out=T/n
 if out.exists():shutil.rmtree(out)
 c=T/(n+'.cmd');c.write_text(cmd)
 r=subprocess.run([str(B),'--r10',str(P/'w142-r10/FX01-original.glb'),str(I/(layout+'.glb')),str(I/(layout+'-fixture.tsv')),str(c),str(state),str(out),str(mode)],capture_output=True,text=True)
 (T/(n+'.log')).write_text(r.stdout+r.stderr)
 ck(n+' exit',r.returncode==expected,r.stderr.strip());return out
oracle={(int(x['tick']),int(x['body'])):[float(x[c]) for c in ('x_mm','y_mm','z_mm','qx','qy','qz','qw')] for x in csv.DictReader((I/'R10-E3-pose.csv').open()) if x['phase']=='continuous' and x['mode']=='0'}
raw=(I/(A+'-r10.txt')).read_text()
def validate_case(name,case,cmd,layout,mode):
 p=run(name,cmd,layout,mode=mode);r=tr(p);end=r[-1];l=led(p)
 ck(name+' one tick each command except rejects',[x['tick'] for x in r if x['action']!='ai-request']==list(range(1,end['tick']+1)))
 ck(name+' ledger & physics exact tick',[int(x['tick']) for x in l]==list(range(end['tick']+1)) and all(x['tick']==x['physics_tick'] for x in r))
 ck(name+' both boxes native pose matches independent E3',all(x['boxes'][i]['pose']==oracle[x['tick'],i] for x in r for i in (0,1)))
 ck(name+' exact two-body ledger pose',all([float(x[f'box{i}_'+k]) for k in ('x_mm','y_mm','z_mm','qx','qy','qz','qw')]==oracle[int(x['tick']),i] for x in l for i in (0,1)))
 ck(name+' second body moved due actual simulated contact',float(l[-1]['box1_x_mm'])>float(l[0]['box1_x_mm'])+1)
 ck(name+' peer autonomy same clock',any(x['tick']==223 and x['peer']==[4200,1800] and x['arrivals']==1 for x in r))
 rr=json.loads((p/'render-stats.json').read_text())
 ck(name+' actual live render every committed tick',rr['frames']==end['tick']+1 and all(rr[k]==0 for k in ('rgb_diff','depth_diff','native_rgb_diff','alternate_rgb_depth_diff')) and rr['default']['hits']>0,rr)
 for f in ('state.txt','state.txt.sha256','physics.bin','ai.bin','trace.jsonl','render-ledger.tsv','render-first.ppm','render-last.ppm','registry.tsv','geometry.json','render-stats.json'):
  ck(name+' deterministic repeat '+f,sha(p/f)==sha(E/case/f))
 return p,r,l
learn,r,l=validate_case('learned',A,raw,A,1)
fixed,f,fl=validate_case('fixed','A-fixed',raw,A,0)
other,b,bl=validate_case('B-denied',Z,(I/(Z+'-r10.txt')).read_text(),Z,1)
ck('actual rejected authority and stale no tick',[x['result'] for x in r[3:5]]==['denied_authority','denied_stale_tick'] and r[3]['tick']==3 and r[4]['tick']==3 and r[3]['decision_count']==0 and r[4]['feedback_count']==0)
ck('wrong world denied at tick0',b[0]['result']=='denied_authority' and b[0]['tick']==0 and b[-1]['decision_count']==0)
for name,rows in [('learned',r),('fixed',f)]:
 ai=[x for x in rows if x['ai'] is not None]
 ck(name+' actual 300 decisions feedbacks',len(ai)==300 and ai[-1]['decision_count']==ai[-1]['feedback_count']==300)
 ck(name+' before-after model hash causal chain',all(a['ai']['model_after']==b['ai']['model_before'] for a,b in zip(ai,ai[1:])))
 ck(name+' model final checkpoint exact',ai[-1]['ai']['model_after']==sha((learn if name=='learned' else fixed)/'ai.bin'))
 # Validate actual contact and change vs progress, previous trace may be denied row.
 bad=[];prev=[-1000,1100]
 for x in rows:
  a=x['ai']
  if a:
   dist=lambda p:abs(p[0]-a['target'][0])+abs(p[1]-a['target'][1])
   if a['progress_mm']!=dist(prev)-dist(x['player']) or (a['committed']==0 and (x['player']!=prev or not x['hits'])):bad.append(x['tick'])
  prev=x['player']
 ck(name+' feedback derived actual native motion/contact',not bad,bad)
 ck(name+' arrived exact same target',rows[-1]['player_world_mm']==[29600,700,114150])
ck('matched learned fewer actual blocks',r[-1]['ai_blocked']==22 and f[-1]['ai_blocked']==33,{'learned':r[-1]['ai_blocked'],'fixed':f[-1]['ai_blocked']})
ck('same command horizon and physics state between policies',r[-1]['tick']==f[-1]['tick'] and sha(learn/'physics.bin')==sha(fixed/'physics.bin'))
ck('different resulting AI checkpoint',sha(learn/'ai.bin')!=sha(fixed/'ai.bin'))
# Replay initial greedy-only failure under current mode1: retain evidence, not claim
# autonomous path finding. State format gained mode after initial run, compare actual
# committed trajectory and receipt/physics.
greedy=run('initial-greedy',(I/'A-initial-greedy.txt').read_text());g=tr(greedy)
ck('initial greedy failed target retained',g==tr(E/'initial-greedy') and g[-1]['player']==[5650,1050] and g[-1]['ai_blocked']==22)
# Split during real two-box collision at ticks4/6, then during live obstacle learning.
lines=raw.splitlines()
for cut in (4,6,140):
 first_count=cut-3;left='\n'.join(lines[:5]+[lines[5].replace(' 3 200 ',' 3 '+str(first_count)+' ')])+'\n'
 right='\n'.join([lines[5].replace(' 3 200 ',' '+str(cut)+' '+str(200-first_count)+' ')]+lines[6:])+'\n'
 p=run('cut'+str(cut)+'-first',left)
 q=run('cut'+str(cut)+'-resume',right,state=p/'state.txt')
 ck('cut'+str(cut)+' exact trace',tr(p)+tr(q)==r)
 ck('cut'+str(cut)+' exact ledger',led(p)+led(q)[1:]==l)
 for fn in ('state.txt','physics.bin','ai.bin','render-last.ppm','geometry.json','registry.tsv'):
  ck('cut'+str(cut)+' exact '+fn,sha(q/fn)==sha(learn/fn))
 ck('cut'+str(cut)+' renderer first/last continuity',sha(p/'render-last.ppm')==sha(q/'render-first.ppm'))
run('reject-wrong-mode','wait 1\n',state=learn/'state.txt',mode=0,expected=1)
run('reject-cross-layout','wait 1\n',layout=Z,state=learn/'state.txt',expected=1)
for fn in ('ai.bin','physics.bin'):
 bad=T/('tamper-'+fn);bad.mkdir(exist_ok=True)
 for x in ('ai.bin','physics.bin'):shutil.copyfile(learn/x,bad/x)
 data=bytearray((bad/fn).read_bytes());data[-1]^=1;(bad/fn).write_bytes(data)
 state=(learn/'state.txt').read_text().replace(sha(learn/fn),sha(bad/fn));(bad/'state.txt').write_text(state);(bad/'state.txt.sha256').write_text(sha(bad/'state.txt')+'\n')
 run('reject-semantic-'+fn,'wait 1\n',state=bad/'state.txt',expected=1)
bad=T/'tamper-history';bad.mkdir(exist_ok=True)
for fn in ('ai.bin','physics.bin'):shutil.copyfile(learn/fn,bad/fn)
state=(learn/'state.txt').read_text().replace('AI 8000 1050','AI 7950 1050',1);(bad/'state.txt').write_text(state);(bad/'state.txt.sha256').write_text(sha(bad/'state.txt')+'\n')
# Original behavior-equivalent target edit escaped final-state-only audit.
# New per-event causal chain must reject an outer-rehashed history edit.
run('reject-behavior-equivalent-history','wait 1\n',state=bad/'state.txt',expected=1)
bad2=T/'tamper-material-history';bad2.mkdir(exist_ok=True)
for fn in ('ai.bin','physics.bin'):shutil.copyfile(learn/fn,bad2/fn)
state=(learn/'state.txt').read_text().replace('AI 8000 1050','AI -1000 1100',1);(bad2/'state.txt').write_text(state);(bad2/'state.txt.sha256').write_text(sha(bad2/'state.txt')+'\n')
run('reject-material-history-tamper','wait 1\n',state=bad2/'state.txt',expected=1)
res={'scope':'R10 live CPU native AI, physical box-box Jolt, E2 render per committed tick; authored waypoint fixture not product','PASS':sum(c['pass'] for c in checks),'FAIL':sum(not c['pass'] for c in checks),'checks':checks}
(E/'r10-results.json').write_text(json.dumps(res,indent=2)+'\n');print(res['PASS'],res['FAIL'])
for c in checks:
 if not c['pass']:print('FAIL',c)
sys.exit(bool(res['FAIL']))
