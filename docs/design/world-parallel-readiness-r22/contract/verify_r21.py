import json,math,csv,hashlib,subprocess
from pathlib import Path
E=Path('evidence');checks=[]
def ck(n,b):checks.append({'name':n,'pass_':bool(b)})
def rows(n):return [json.loads(x) for x in (E/n/'trace.jsonl').read_text().splitlines()]
def st(n):return json.loads((E/n/'task-stats.json').read_text())
def ts(r):return [x for x in r if x['advanced']]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
names=['normal','swapped','alt-fresh','staggered','no-consent','withdraw-left','withdraw-right','early-reposition','late-reposition','late-recovery','revoke','wrong-authority']
for n in names:
 name='support-'+n+'21';p=E/name;r=rows(name);t=ts(r)
 ck(name+' contiguous ticks',[x['tick'] for x in t]==list(range(1,len(t)+1)))
 ck(name+' same shared q',all(x['clock'][1]==x['tick'] and x['clock'][2]==5832819600+24*x['tick'] and x['actual_state'][0]==x['tick'] for x in r))
 ck(name+' physical state finite',all(math.isfinite(v) for x in r for v in x['actual_state']))
 ck(name+' physical force caps',all(0<=x['actual_state'][5]<=x['cmd'][1]+1e-9 and 0<=x['actual_state'][6]<=x['cmd'][3]+1e-9 for x in t))
 ck(name+' no unauthorized force',all((not x['cmd'][1] or x['use_rc'][0]==0) and (not x['cmd'][3] or x['use_rc'][1]==0) for x in t))
 ck(name+' ledger length',len(list(csv.DictReader((p/'render-ledger.tsv').open(),delimiter='\t')))==len(t)+1)
 ck(name+' state digest',digest(p/'state.txt')==(p/'state.txt.sha256').read_text().strip())
 z=json.loads((p/'render-stats.json').read_text());ck(name+' exact diagnostic',z['comparisons']>0 and z['rgb_id_graphic_depth_mismatch']==0)
 ok=True;actual=False
 for x in t:
  d=x['actual_state'];cmd=x['cmd'];g=d[13]==d[14]==1 and d[5]>0 and d[6]>0 and d[7]==d[8]==d[11]==d[12]==0 and abs(d[5]+d[6]-120)<.1 and abs(math.cos(d[2])*((cmd[0]-.7)*d[5]+(cmd[2]-.7)*d[6]))<.1
  stable=abs(d[2])<.02 and abs(d[3])<.001 and abs(d[4])<.005 and .90<d[1]<1.05
  ok &= g==x['geometry_ok'] and stable==x['stable']
  if x['sample_rc']==0 and g and stable:actual=True
 ck(name+' independent force/moment/pose gate',ok)
 ck(name+' actual synchronized only if simultaneous physical qualified',all(not (x['result']=='stable_sample') or x['geometry_ok'] and x['stable'] and x['contacts']==[1,1] for x in t))
main=st('support-normal21');alt=st('support-alt-fresh21');sw=st('support-swapped21')
def ss(x,i=-1):return x['sessions'][i]
def gr(x,i=-1):return ss(x,i)['group']
def pr(x,i=-1):return ss(x,i)['progress']
def members(x,i=-1):return ss(x,i)['members']
ck('normal actual settled 36N/84N',abs(main['actual_state'][5]-36)<.1 and abs(main['actual_state'][6]-84)<.1)
ck('normal both actual sustained support 30 consecutive',pr(main)[1]>=30 and pr(main)[2]>=30 and gr(main)[7]==210050)
ck('normal two participant distinct contributions',members(main)[0][10]==210041 and members(main)[1][10]==210042)
ck('normal one shared outcome',gr(main)[7]==210050)
r=rows('support-normal21')
ck('normal one receipt only before outcome denied',any(x['action']=='C' and x['rc']<0 and gr(x)[7]==0 for x in r))
ck('normal outcome duplicate idempotent',sum(x['action']=='C' and x['rc']==0 for x in r)==2)
ck('swapped no outcome and insufficient support',gr(sw)[7]==0 and pr(sw)[1]==0 and sw['actual_state'][7]+sw['actual_state'][8]>1)
ck('alt fresh actual settled 72N/48N',abs(alt['actual_state'][5]-72)<.1 and abs(alt['actual_state'][6]-48)<.1)
ck('alt fresh both actual support outcome',pr(alt)[1]>=30 and gr(alt)[7]==210050)
stg=st('support-staggered21');r=rows('support-staggered21')
ck('staggered no overlapping applied caps',all(not (x['cmd'][1] and x['cmd'][3]) for x in ts(r)))
ck('staggered no shared synchronized outcome',gr(stg)[7]==0 and pr(stg)[2]==0)
nc=st('support-no-consent21');r=rows('support-no-consent21')
ck('no-consent no force',all(not x['cmd'][1] and not x['cmd'][3] for x in ts(r)))
ck('no-consent no shared outcome',gr(nc)[7]==0)
for name,index in [('withdraw-left',0),('withdraw-right',1)]:
 r=rows('support-'+name+'21');f=st('support-'+name+'21');after=[x for x in ts(r) if x['tick']>180]
 ck(name+' qualified before withdrawal',any(x['tick']==180 and pr(x)[1]>=30 for x in r))
 ck(name+' actual residual support only',all(not x['cmd'][2*index+1] and x['cmd'][2*(1-index)+1]>0 for x in after))
 ck(name+' bench actual reaction no freeze',f['actual_state'][7]+f['actual_state'][8]>1 and f['actual_state'][1]<.95)
 ck(name+' current qualification interrupted/history retained',pr(f)[0]==0 and pr(f)[2]>0)
 ck(name+' incomplete outcome denied',gr(f)[7]==0 and members(f)[0][10]==210041 and not members(f)[1][10])
 ck(name+' bilateral release and aborted',gr(f)[8]==1 and gr(f)[9]==2)
for name,t in [('early-reposition',30),('late-reposition',180)]:
 r=rows('support-'+name+'21');f=st('support-'+name+'21');prev=ts(r)[t-1]['actual_state']
 b=next(x for x in r if len(x['sessions'])==2 and ss(x)['baseline_set'])
 ck(name+' no reset of actual object baseline',ss(b)['baseline_z_m']==prev[1] and ss(b)['baseline_theta']==prev[2])
 ck(name+' old/new actual session distinct',len(f['sessions'])==2 and ss(f,0)['baseline']!=ss(f,1)['baseline'] and gr(f,0)[7]==0)
 ck(name+' stale release and receipt denied',any(x['action']=='R' and x['tick']>t and x['rc']<0 for x in r) and any(x['action']=='D' and x['tick']>t and x['rc']<0 for x in r))
 ck(name+' new grip effective physical coordinate',all(x['cmd'][0]==.5 for x in ts(r)[t:]))
 # Explicitly retain physical result, no expected successful recovery invented.
 ck(name+' old unqualified history not inherited',pr(f,0)[2]==0 and (gr(f,1)[7]==0 or pr(f,1)[1]>=30))
r=rows('support-late-recovery21');f=st('support-late-recovery21');short=rows('support-late-reposition21')
ck('late recovery same physical short prefix 420 ticks',ts(r)[:420]==ts(short))
ck('late recovery actual new baseline from tipped object',ss(f,1)['baseline_z_m']==ts(r)[179]['actual_state'][1] and ss(f,1)['baseline_theta']==ts(r)[179]['actual_state'][2])
ck('late recovery old outcome none, new baseline distinct',gr(f,0)[7]==0 and ss(f,0)['baseline']!=ss(f,1)['baseline'])
ck('late recovery actual stable 72N/48N after extended settle',abs(f['actual_state'][5]-72)<.1 and abs(f['actual_state'][6]-48)<.1 and pr(f,1)[1]>=30 and gr(f,1)[7]==210060)
ck('late recovery unique new contribution receipts',members(f,1)[0][10]==210051 and members(f,1)[1][10]==210052)
r=rows('support-revoke21');f=st('support-revoke21')
ck('revoked other participant denies all synchronized force',all(not x['cmd'][1] and not x['cmd'][3] for x in ts(r) if x['tick']>180))
ck('revocation history retains receipt, no outcome',gr(f)[7]==0 and pr(f)[0]==0 and pr(f)[2]>0 and members(f)[0][10]==210041)
r=rows('support-wrong-authority21')
ck('wrong authority denial and no authorized force',any(x['result']=='denied_authority' for x in r) and all(not x['cmd'][1] and not x['cmd'][3] for x in ts(r)))
for p in sorted(E.glob('r21-*')):
 if not p.is_dir() or p.name.startswith(('r21-split-','r21-join-')):continue
 for f in ['state.txt','support.bin','sync.bin','trace.jsonl','render-ledger.tsv']:
  ck(p.name+' exact '+f,digest(p/f)==digest(E/'support-normal21'/f))
 if p.name in ['r21-normal-live','r21-normal-double']:ck(p.name+' exact final PPM',digest(p/'render-last.ppm')==digest(E/'support-normal21'/'render-last.ppm'))
def split(name,lines,cut,label):
 p=E/('r21-split-'+label);q=E/('r21-join-'+label);a=Path('input')/('r21-prefix-'+label+'.txt');b=Path('input')/('r21-suffix-'+label+'.txt')
 a.write_text('\n'.join(lines[:cut])+'\n');b.write_text('\n'.join(lines[cut:])+'\n')
 args=['build/livs_w142_r21','--r21'];tail=['0','0','1']
 if not p.exists():subprocess.run(args+[str(a),'-',str(p)]+tail,check=True)
 if not q.exists():subprocess.run(args+[str(b),str(p/'state.txt'),str(q)]+tail,check=True)
 target=E/('support-'+name+'21')
 for f in ['state.txt','support.bin','sync.bin','render-last.ppm']:ck(label+' restored '+f,digest(q/f)==digest(target/f))
 ck(label+' joined trace',(p/'trace.jsonl').read_bytes()+(q/'trace.jsonl').read_bytes()==(target/'trace.jsonl').read_bytes())
def lines(n):return (Path('input')/('support-'+n+'-r21.txt')).read_text().splitlines()
a=lines('normal');split('normal',a,4,'pending-consent')
a=lines('normal');a[7:8]=['tick 3 120','tick 3 120'];split('normal',a,8,'physical-support')
split('normal',lines('normal'),9,'one-contribution')
split('withdraw-left',lines('withdraw-left'),9,'withdrawal')
split('early-reposition',lines('early-reposition'),18,'reposition')
a=lines('late-recovery');j=a.index('tick 3 479');a[j:j+1]=['tick 3 239','tick 3 240'];split('late-recovery',a,j+1,'late-recovery-mid')
checks.sort(key=lambda x:x['name']);passed=sum(x['pass_'] for x in checks)
(E/'r21-results.json').write_text(json.dumps({'passed':passed,'total':len(checks),'checks':checks},indent=2)+'\n')
print(passed,len(checks),[x['name'] for x in checks if not x['pass_']])
if passed!=len(checks):raise SystemExit(1)
