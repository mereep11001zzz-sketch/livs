import json,math,csv,hashlib,subprocess
from pathlib import Path
E=Path('evidence');checks=[]
def ck(n,v):checks.append({'name':n,'pass_':bool(v)})
def rows(n):return [json.loads(x) for x in (E/n/'trace.jsonl').read_text().splitlines()]
def st(n):return json.loads((E/n/'task-stats.json').read_text())
def ts(r):return [x for x in r if x['advanced']]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
names=['A-handoff20','A-handoff-nodrive20','A-coop20','A-coop-one20','A-coop-no-consent20','A-auto-cross20','A-cross-control20','B-other20']
for name in names:
 r=rows(name);t=ts(r);s=st(name);p=E/name
 ck(name+' sequential ticks',[x['tick'] for x in t]==list(range(1,len(t)+1)))
 ck(name+' authoritative exact q',all(x['clock'][1]==x['tick'] and x['clock'][2]==5832819600+24*x['tick'] for x in r))
 ck(name+' distinct physical identity',all(x['bodies'][2]['id']=='liv:w131-aya' and x['bodies'][5]['id']=='liv:w131-ren' and x['bodies'][3]['id']!=x['bodies'][4]['id'] for x in r))
 ck(name+' bounded input',all(math.hypot(*x['cmd'][:2])<=1200 and math.hypot(*x['cmd'][2:])<=1200 for x in t))
 ck(name+' ledger length',len(list(csv.DictReader((p/'render-ledger.tsv').open(),delimiter='\t')))==len(t)+1)
 ck(name+' state digest',digest(p/'state.txt')==(p/'state.txt.sha256').read_text().strip())
 z=json.loads((p/'render-stats.json').read_text());ck(name+' zero render diff',z['color_diff']==z['depth_diff']==z['native_diff']==0)
h=rows('A-handoff20');n=rows('A-handoff-nodrive20');hf=st('A-handoff20');nf=st('A-handoff-nodrive20')
def proof(r,g):return next((x for x in r['proofs'] if x['grant']==g),None)
p=proof(hf,1004);pn=proof(nf,1004)
t0=next(x['tick'] for x in h if x['action']=='F' and x['tick']>240)
pre=t0-1
ht=ts(h);nt=ts(n)
ck('handoff positive/negative physical prefix exact',ht[:pre]==nt[:pre])
ck('new holder Ren actual new A receipt',p['actor']==2 and p['object']==101 and p['started'] and p['receipt']==200031 and p['force']>0 and p['contact']>0)
ck('no-drive inherits no receipt',pn and not pn['started'] and pn['receipt']==0 and pn['contact']==0)
before=ht[pre-1]['bodies'][3]['pose']
ck('fresh baseline actual exact pre-drive',p['baseline']==before[:3])
ck('new baseline differs from prior Aya',math.dist(p['baseline'],proof(hf,1001)['baseline'])>100)
ck('own displacement over threshold',math.dist(p['baseline'],hf['bodies'][3]['pose'][:3])>=100)
ck('old grant explicit denial',any(x['action']=='X' and x['rc']<0 for x in h))
ck('stale release after handoff denial',any(x['action']=='R' and x['actor']==1 and x['rc']<0 and x['slots'][0][0]==2 for x in h))
ck('old receipt cannot be reused',all(x['result']!='committed' for x in h if x['action']=='C' and x['actor']==2 and x['receipt']==190031))
ck('own new receipt exactly once',sum(x['result']=='committed' and x['receipt']==200031 for x in h)==1)
ck('new receipt duplicate',sum(x['result']=='duplicate' and x['receipt']==200031 for x in h)==1)
ck('no-drive displacement negligible',math.dist(nt[pre-1]['bodies'][3]['pose'][:3],nf['bodies'][3]['pose'][:3])<1)
c=rows('A-coop20');o=rows('A-coop-one20');nc=rows('A-coop-no-consent20');cf=st('A-coop20');of=st('A-coop-one20');ncf=st('A-coop-no-consent20')
ck('explicit both participant consent',any(x['coop'][4]==2 for x in c))
ck('explicit both participant begin shared baseline',any(x['coop'][5]==2 and x['members'][0][9]==x['members'][1][9]==20011 for x in c))
ck('both physically drive/direct contact simultaneously',sum(x['credit']==[1,1] for x in c)>0)
ck('both contribution IDs distinct',cf['members'][0][8]==200041 and cf['members'][1][8]==200042)
ck('one shared outcome receipt',cf['coop'][9]==200050)
ck('premature one contribution outcome denied',any(x['action']=='U' and x['rc']<0 and x['coop'][7]==1 for x in c))
ck('duplicate outcome idempotence',sum(x['action']=='U' and x['rc']==0 for x in c)==2 and cf['coop'][9]==200050)
ck('both released',cf['coop'][11]==2)
ck('co-op one-only no false second contribution',of['members'][0][8]==200041 and not of['members'][1][8] and not of['coop'][9])
ck('co-op one-only actual displacement retained',math.dist(of['coop_baseline'],of['bodies'][3]['pose'][:3])>100)
ck('absent consent no force from requests',all(x['cmd']==[0,0,0,0] for x in nc if x['action']=='E'))
ck('absent consent no outcome',not ncf['coop'][9])
ck('co-op no exclusive holds',all(not x['slots'][0][0] and not x['slots'][1][0] for x in c+o+nc))
auto=rows('A-auto-cross20');un=rows('A-cross-control20')
ck('autonomous local side selection',any(x['autonomous_mode']==1 and x['sidestep_side'] in (-1,1) and x['cmd'][3]!=0 for x in auto))
ck('autonomous actual resumed',any(x['autonomous_mode']==2 for x in auto))
ck('autonomous no body contact',sum(sum(x['pair_contacts'][:2]) for x in auto)==0)
ck('autonomous both cross',auto[-1]['bodies'][2]['pose'][0]>500 and auto[-1]['bodies'][5]['pose'][0]<-500)
ck('uncontrolled actual direct contact',sum(sum(x['pair_contacts'][:2]) for x in un)>0)
# Independently recompute predictor from previous real poses, and given desired bounded command.
prev=[[-1000,700,1100],[1000,700,1100]]
ok=True
for x in auto:
 if x['action']=='J':
  xx=prev[0][0]-prev[1][0];zz=prev[0][2]-prev[1][2];v=x['requested'];dx=.15*(v[0]-v[2]);dz=.15*(v[1]-v[3]);u=max(0,min(1,-(xx*dx+zz*dz)/max(1e-12,dx*dx+dz*dz)))
  ok &= abs(math.hypot(xx+u*dx,zz+u*dz)-x['predicted_gap_mm'])<1e-8
 prev=[x['bodies'][2]['pose'],x['bodies'][5]['pose']]
ck('autonomous swept relative distance analytic exact',ok)
ck('wrong world no co-op invite',all(not x['coop'][0] for x in rows('B-other20')))
for pth in sorted(E.glob('r20-*')):
 if not pth.is_dir() or pth.name.startswith(('r20-split-','r20-join-')):continue
 z=json.loads((pth/'render-stats.json').read_text());ck(pth.name+' render exact',not(z['color_diff'] or z['depth_diff'] or z['native_diff']))
 for f in ['state.txt','physics19.bin','physics10.bin','slot.bin','coop.bin','trace.jsonl','render-ledger.tsv']:
  ck(pth.name+' same '+f,digest(pth/f)==digest(E/'A-coop20'/f))
def split(name,cut,label,scenario):
 raw=(Path('input')/(name+'-r20.txt')).read_text().splitlines()
 p=E/('r20-split-'+label);q=E/('r20-join-'+label);a=Path('input')/('r20-prefix-'+label+'.txt');b=Path('input')/('r20-suffix-'+label+'.txt')
 a.write_text('\n'.join(raw[:cut])+'\n');b.write_text('\n'.join(raw[cut:])+'\n')
 args=['build/livs_w142_r20','--r20','w142-r20/FX01-original.glb','input/A-alt78.glb','input/A-alt78-fixture.tsv'];tail=['0','0','1','0','1',str(scenario),'2']
 subprocess.run(args+[str(a),'-',str(p)]+tail,check=True)
 subprocess.run(args+[str(b),str(p/'state.txt'),str(q)]+tail,check=True)
 target=E/(name+'20')
 for f in ['state.txt','physics19.bin','physics10.bin','slot.bin','coop.bin','render-last.ppm']:
  ck(label+' restored '+f,digest(q/f)==digest(target/f))
 ck(label+' joined trace',(p/'trace.jsonl').read_bytes()+(q/'trace.jsonl').read_bytes()==(target/'trace.jsonl').read_bytes())
# before fresh handoff first force, pending cooperative consent and before first drive, after one contribution before shared outcome
split('A-handoff',24,'handoff-pre-drive',0)
split('A-coop',3,'coop-consent',2)
split('A-coop',7,'coop-pre-drive',2)
split('A-coop',10,'coop-contribution',2)
checks.sort(key=lambda x:x['name'])
passed=sum(x['pass_'] for x in checks)
(E/'r20-results.json').write_text(json.dumps({'passed':passed,'total':len(checks),'checks':checks},indent=2)+'\n')
print(passed,len(checks),[x['name'] for x in checks if not x['pass_']])
if passed!=len(checks):raise SystemExit(1)
