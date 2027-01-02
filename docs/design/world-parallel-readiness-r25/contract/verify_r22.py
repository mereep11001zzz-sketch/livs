import math,json,csv,hashlib,subprocess
from pathlib import Path
E=Path('evidence');checks=[]
def ck(n,v):checks.append({'name':n,'pass_':bool(v)})
def rows(n):return [json.loads(x) for x in (E/n/'trace.jsonl').read_text().splitlines()]
def st(n):return json.loads((E/n/'task-stats.json').read_text())
def ts(r):return [x for x in r if x['advanced']]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def plan(n,id=22001):return json.loads((E/n/f'plan-{id}.json').read_text())
def sess(x,i=-1):return x['sessions'][i]
def group(x,i=-1):return sess(x,i)['group']
def prog(x,i=-1):return sess(x,i)['progress']
def member(x,i=-1):return sess(x,i)['members']
def fixture(n):
 lines=(E/n/'fixture.txt').read_text().splitlines();f=[int(x) for x in lines[0].split()[1:]];pts=[int(x.split()[1]) for x in lines if x.startswith('P ')];rect=[[int(a)/1000 for a in x.split()[1:]] for x in lines if x.startswith('R ')];return f,pts,rect
def ray(a,b,r,pad=0):
 l,u=0.,1.
 for k in range(2):
  lo,hi=r[k]-pad,r[k+2]+pad;x,y=a[k],b[k];d=y-x
  if abs(d)<1e-15:
   if not lo<=x<=hi:return False
  else:
   aa,bb=sorted(((lo-x)/d,(hi-x)/d));l=max(l,aa);u=min(u,bb)
   if l>u:return False
 return True
names=['calibration22','heldout-open22','heldout-blocked22','heldout-hidden22','no-consent22','no-contact22','withdraw22','new-session22','wrong-authority22']
for n in names:
 p=E/n;r=rows(n);t=ts(r);f,pts,rect=fixture(n)
 ck(n+' contiguous actual tick',[x['tick'] for x in t]==list(range(1,len(t)+1)))
 ck(n+' shared physical authority clock',all(x['clock'][1]==x['tick'] and x['clock'][2]==5832819600+24*x['tick'] and x['actual_state'][0]==x['tick'] for x in r))
 ck(n+' finite actual state',all(math.isfinite(v) for x in r for v in x['actual_state']))
 ck(n+' same object COM constant',all(x['actual_state'][34]==f[0]/1000 for x in r))
 ck(n+' no support without fresh contact and own authority',all((not x['cmd'][5] or x['pre_contact'][0] and x['grasp_rc'][0]==0 and x['sync_rc'][0]==0 and x['contact_receipt'][0]) and (not x['cmd'][11] or x['pre_contact'][1] and x['grasp_rc'][1]==0 and x['sync_rc'][1]==0 and x['contact_receipt'][1]) for x in t))
 ck(n+' force-cap physical bound',all(0<=x['actual_state'][5]<=x['cmd'][5]+1e-8 and 0<=x['actual_state'][6]<=x['cmd'][11]+1e-8 for x in t))
 ck(n+' ledger length',len(list(csv.DictReader((p/'render-ledger.tsv').open(),delimiter='\t')))==len(t)+1)
 ck(n+' state digest',digest(p/'state.txt')==(p/'state.txt.sha256').read_text().strip())
 z=json.loads((p/'render-stats.json').read_text());ck(n+' exact native diagnostic',z['comparisons']>0 and z['rgb_id_graphic_depth_mismatch']==0)
 prev=r[0]['actual_state'];feet_ok=True;hand_ok=True;geom_ok=True;stable_ok=True;receipt_ok=True;rect_ok=True
 seen=set()
 for x in t:
  a=x['actual_state'];c=x['cmd'];tick=x['tick']
  for i,j in enumerate([16,25]):
   fd=[a[j]-prev[j],a[j+1]-prev[j+1]];feet_ok &= math.hypot(*fd)<=1/60+1e-8
   hd=[a[j+2]-prev[j+2]-fd[0],a[j+3]-prev[j+3],a[j+4]-prev[j+4]-fd[1]];hand_ok &= math.sqrt(sum(v*v for v in hd))<=.45/60+1e-8
   rect_ok &= all(not ray([prev[j],prev[j+1]],[a[j],a[j+1]],rr,.15) for rr in rect)
   if c[5+6*i]:
    m=c[2+6*i];bx=prev[34]+(m-prev[34])*math.cos(prev[2]);by=prev[1]+(m-prev[34])*math.sin(prev[2])
    valid=prev[38+i]==1 and abs(prev[36+i]-m)<1e-12 and math.hypot(prev[j+2]-bx,prev[j+4])<=.0200000001 and by-.015<=prev[j+3]<=by+.025 and prev[j+8]<=.600000001
    geom_ok &= valid
   rid=x['contact_receipt'][i]
   if rid:
    expected=100000000+sess(x)['session']*100000+(tick-1)*2+i+1;receipt_ok &= rid==expected and rid not in seen;seen.add(rid)
  g=a[38]==a[39]==a[13]==a[14]==1 and a[5]>0 and a[6]>0 and a[7]==a[8]==a[11]==a[12]==0 and abs(a[5]+a[6]-120)<.1 and abs(math.cos(a[2])*((a[36]-a[34])*a[5]+(a[37]-a[34])*a[6]))<.1
  stable=(.90<a[1]<1.05 and abs(a[2])<.02 and abs(a[3])<.001 and abs(a[4])<.005)
  stable_ok &= g==x['geometry_ok'] and stable==x['stable'];prev=a
 ck(n+' actual feet swept speed no teleport',feet_ok)
 ck(n+' actual hand relative feet movement no teleport',hand_ok)
 ck(n+' no actual foot-rect intersection',rect_ok)
 ck(n+' precontact oracle actual point and reach',geom_ok)
 ck(n+' unique per advancing tick current contact receipt',receipt_ok)
 ck(n+' independent force/moment/stability gate',stable_ok)
 if (p/'plan-22001.json').exists():
  d=plan(n)
  ck(n+' observed candidate grid dimensions',all(len(g)==61*21 for g in d['observed']))
  ok=True
  for i,path in enumerate(d['paths']):
   prevxy=f[1+2*i:3+2*i]
   for v in path:
    k=(v[1]+1200)//50*61+(v[0]+1000)//50
    ok &= d['observed'][i][k]==0 and abs(v[0]-prevxy[0])+abs(v[1]-prevxy[1])==50
    prevxy=v
  ck(n+' known swept route points adjacent',ok)
for n,forces in [('calibration22',(36,84)),('heldout-open22',(45,75)),('heldout-blocked22',(45,75))]:
 s=st(n);p=s['actual_state'];r=rows(n)
 ck(n+' actual route completed',sess(s)['path_cursor']==sess(s)['path_length'] and sess(s)['hand_phase']==[2,2])
 ck(n+' measured target actual feet and hands',abs(p[16]-p[36])<1e-8 and abs(p[25]-p[37])<1e-8 and p[38:40]==[1,1])
 ck(n+' actual support forces',abs(p[5]-forces[0])<.1 and abs(p[6]-forces[1])<.1 and p[7]==p[8]==0 and p[1]>.90)
 ck(n+' actual shared outcome',group(s)[7]==220050 and prog(s)[1]>=30 and member(s)[0][10]==220041 and member(s)[1][10]==220042)
 ck(n+' old tick contact receipt rejected',any(x['action']=='X' and x['rc']<0 for x in r))
 ck(n+' premature outcome denied',any(x['action']=='C' and x['rc']<0 and group(x)[7]==0 for x in r))
 ck(n+' duplicate outcome idempotent',sum(x['action']=='C' and x['rc']==0 for x in r)==2)
o=plan('heldout-open22');b=plan('heldout-blocked22');h=plan('heldout-hidden22')
f,pts,rect=fixture('heldout-blocked22');a=[f[1]/1000,f[2]/1000];end=[pts[b['choice'][0]]/1000,-.35]
ck('matched direct swept obstacle while endpoint clear',any(ray(a,end,rr,.15) for rr in rect) and all(not ray(end,end,rr,.15) for rr in rect))
ck('matched endpoint optical ray clear',all(not ray(a,end,rr,0) for rr in rect))
ck('same feasible points different observed alternate paths',o['choice']==b['choice']==[0,1] and o['paths'][0]!=b['paths'][0])
ck('matched alternate actual successful no body contact',st('heldout-blocked22')['actual_state'][38:40]==[1,1] and all(x['actual_state'][21]==x['actual_state'][30]==0 for x in ts(rows('heldout-blocked22'))))
ck('hidden unknown route honest defer',h['rc']==1 and h['choice']==[-1,-1] and h['status'][0]==2)
r=rows('heldout-hidden22');ck('hidden defer no feet move/no support',all(x['actual_state'][16:18]==[-.5,-.8] and x['actual_state'][25:27]==[1.5,-.8] and x['cmd'][5]==x['cmd'][11]==0 for x in ts(r)) and group(st('heldout-hidden22'))[7]==0)
n=st('no-consent22');r=rows('no-consent22')
ck('actual contact is not consent',n['actual_state'][38:40]==[1,1] and all(x['cmd'][5]==x['cmd'][11]==0 for x in ts(r)) and group(n)[7]==0)
n=st('no-contact22');r=rows('no-contact22')
ck('pre-contact endpoint claim denied',any(x['action']=='B' and x['rc']<0 and x['tick']==0 for x in r) and all(x['cmd'][5]==x['cmd'][11]==0 for x in ts(r)) and group(n)[7]==0)
w=st('withdraw22');r=rows('withdraw22');ck('actual lost contact withdraw no synchronized outcome',w['actual_state'][38:40]==[0,1] and w['actual_state'][5]==0 and w['actual_state'][7]>1 and prog(w)[0]==0 and prog(w)[2]>0 and group(w)[7]==0)
ck('withdraw prior receipt historical no second',member(w)[0][10]==220041 and member(w)[1][10]==0)
r=rows('new-session22');f=st('new-session22');main=ts(rows('heldout-open22'))
ck('new session physical original prefix exact',ts(r)[:900]==main)
ck('new session same current physical object baseline no reset',sess(f,1)['baseline_y']==main[-1]['actual_state'][1] and sess(f,1)['baseline_theta']==main[-1]['actual_state'][2])
ck('new session own independent 30+ actual samples and outcome',group(f,0)[7]==220050 and group(f,1)[7]==220060 and prog(f,1)[2]==240 and member(f,1)[0][10]==220051 and member(f,1)[1][10]==220052)
ck('new session old grasp and premature credit denied',any(x['action']=='X' and x['rc']<0 and len(x['sessions'])==2 for x in r) and any(x['action']=='D' and x['rc']<0 and len(x['sessions'])==2 and x['tick']==900 for x in r))
r=rows('wrong-authority22')
ck('wrong authority no feet movement/no support',any(x['result']=='denied_authority' for x in r) and all(x['actual_state'][16:18]==[-.5,-.8] and x['actual_state'][25:27]==[1.5,-.8] and x['cmd'][5]==x['cmd'][11]==0 for x in ts(r)))
for p in sorted(E.glob('r22-*')):
 if not p.is_dir() or p.name.startswith(('r22-split-','r22-join-')):continue
 for f in ['state.txt','physical.bin','sync.bin','grasp.bin','trace.jsonl','render-ledger.tsv','plan-22001.json']:
  ck(p.name+' same '+f,digest(p/f)==digest(E/'heldout-open22'/f))
 if p.name in ['r22-live','r22-double']:ck(p.name+' same final image',digest(p/'render-last.ppm')==digest(E/'heldout-open22'/'render-last.ppm'))
def lines(n):return (Path('input')/(n+'-r22.txt')).read_text().splitlines()
def split(name,fixture,input_lines,cut,label):
 p=E/('r22-split-'+label);q=E/('r22-join-'+label);a=Path('input')/('r22-prefix-'+label+'.txt');b=Path('input')/('r22-suffix-'+label+'.txt')
 a.write_text('\n'.join(input_lines[:cut])+'\n');b.write_text('\n'.join(input_lines[cut:])+'\n')
 args=['build/livs_w142_r22','--r22','input/'+fixture+'-r22-fixture.txt'];tail=['0','0','1']
 subprocess.run(args+[str(a),'-',str(p)]+tail,check=True);subprocess.run(args+[str(b),str(p/'state.txt'),str(q)]+tail,check=True)
 target=E/name
 for f in ['state.txt','physical.bin','sync.bin','grasp.bin','render-last.ppm','plan-22001.json']:
  ck(label+' restored '+f,digest(q/f)==digest(target/f))
 ck(label+' joined trace',(p/'trace.jsonl').read_bytes()+(q/'trace.jsonl').read_bytes()==(target/'trace.jsonl').read_bytes())
a=lines('main');split('heldout-open22','heldout-open',a,6,'initial-plan')
a=lines('main');j=a.index('approach 300');a[j:j+1]=['approach 150','approach 150'];split('heldout-blocked22','heldout-blocked',a,j+1,'alternate-path')
a=lines('main');j=a.index('support 3 600');split('heldout-open22','heldout-open',a,j,'contact-before-force')
a=lines('main');j=a.index('support 3 600');a[j:j+1]=['support 3 300','support 3 300'];split('heldout-open22','heldout-open',a,j+1,'actual-support')
a=lines('new-session');j=a.index('S 22002 22012 50000 90000 4000');split('new-session22','heldout-open',a,j,'handoff-session')
a=lines('withdraw');j=a.index('support 2 180');a[j:j+1]=['support 2 90','support 2 90'];split('withdraw22','heldout-open',a,j+1,'actual-withdraw')
checks.sort(key=lambda x:x['name']);passed=sum(x['pass_'] for x in checks)
(E/'r22-results.json').write_text(json.dumps({'passed':passed,'total':len(checks),'checks':checks},indent=2)+'\n')
print(passed,len(checks),[x['name'] for x in checks if not x['pass_']])
if passed!=len(checks):raise SystemExit(1)
