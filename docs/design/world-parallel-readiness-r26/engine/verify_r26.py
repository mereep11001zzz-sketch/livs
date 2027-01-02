import math,json,pathlib as P,hashlib,subprocess,sys
E=P.Path('evidence');I=P.Path('input');B=P.Path('build/livs_w142_r26');T=E/'r26-checks';T.mkdir(exist_ok=True)
checks=[]
def gate(n,v):checks.append({'name':n,'passed':bool(v)})
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(d):return [json.loads(x) for x in (E/d/'trace.jsonl').read_text().splitlines()]
def adv(r):return [x for x in r if x['advanced']]
def sess(r):return r['sessions'][-1]
def group(r):return sess(r)['group']
def safe(r):return sess(r)['safety']
def contact(r):return sess(r)['contact_gate']
def pos(r):return r['actual_state'][64:66]
def outcome(r):return group(r)[6]
def actual(r): return r['actual_state']
profiles=['main26','diagonal26','protect26','withdraw26','no-consent26','hold-only26','protect-no-command26','blocked26','weak26','early-recontact26','strict-onset26']
tr={}
for d in profiles:
 r=rows(d);a=adv(r);tr[d]=(r,a)
 f=list(map(int,(E/d/'fixture.txt').read_text().splitlines()[0].split()[1:]));w=f[3]/1000.;m=w/9.81
 gate(d+' actual clock sequential',all(x['tick']==i+1 and x['clock'][2]==x['clock'][3]+24*x['tick'] and actual(x)[0]==x['tick'] for i,x in enumerate(a)))
 gate(d+' exact actual finite schema',all(len(actual(x))==136 and len(x['cmd'])==17 and all(math.isfinite(v)for v in actual(x)) and actual(x)[40]==f[0]/1000 and actual(x)[42]==w for x in a))
 gate(d+' mode and actual physics same',all(x['mode']==actual(x)[92]==x['cmd'][16] for x in a))
 gate(d+' no positive horizontal drive outside active except scoped braking',all((x['mode']!=1 or x['predicted_feasible']==1 and x['observed_route']==0 and x['safety_rc']==[0,0] and x['move_rc']==[0,0]) and (x['mode']!=0 or abs(actual(x)[96])+abs(actual(x)[97])<1e-12) for x in a))
 gate(d+' actual predictive no unsupported lift',all(x['predicted_feasible'] or (x['cmd'][5]==0 and x['cmd'][11]==0 and actual(x)[93]==0) for x in a))
 gate(d+' protect separately authorized no positive work',all(x['mode'] not in (2,3) or x['protect_rc']==[0,0] and x['sync_rc']==[0,0] and x['grasp_rc']==[0,0] and actual(x)[96]<=1e-12 and actual(x)[97]<=1e-12 and actual(x)[93]==0 for x in a))
 gate(d+' protective no carry qualification',all(group(x)[10]==group(z)[10] for z,x in zip(a,a[1:]) if x['mode'] in (2,3)))
 gate(d+' actual horizontal momentum',all(all(abs(m*(actual(x)[66+j]-actual(z)[66+j])*60-sum(actual(x)[k+j]for k in (68,70,76)))<1e-7 for j in (0,1))for z,x in zip(a,a[1:])))
 gate(d+' energy work ledger actual',all(abs(actual(x)[107])<1e-9 and abs(actual(x)[99]-sum(actual(x)[96:99]))<1e-9 for x in a))
 for j,k in enumerate((43,53)):
  mm=f[4+j]/1000
  gate(d+f' body {j} momentum',all(abs(mm*(actual(x)[k+1]-actual(z)[k+1])*60-(actual(x)[k+2]+actual(x)[k+3]-mm*9.81-actual(x)[k+4]))<1e-7 and all(abs(mm*(actual(x)[78+j*2+h]-actual(z)[78+j*2+h])*60-(actual(x)[72+j*2+h]-actual(x)[68+j*2+h]))<1e-7 for h in(0,1))for z,x in zip(a,a[1:])))
 gate(d+' same actual object vertical transfer',all(abs(actual(x)[47]-actual(x)[5])<1e-8 and abs(actual(x)[57]-actual(x)[6])<1e-8 for x in a))
 gate(d+' state digest',sha(E/d/'state.txt')==(E/d/'state.txt.sha256').read_text().strip())
 gate(d+' hand and bench impulses match actual time-average forces',all(all(abs(actual(x)[112+j]-actual(x)[5+j]/60)<1e-9 and abs(actual(x)[122+j]-actual(x)[7+j]/60)<1e-9 for j in (0,1))for x in a))
 gate(d+' actual onset count and peak ledger',all(all(actual(x)[110+j]>=0 and actual(x)[110+j]==int(actual(x)[110+j]) and ((actual(x)[110+j]>0) or actual(x)[108+j]==0) and actual(x)[120+j]>=actual(x)[5+j]-1e-8 and actual(x)[116+j]>=0 and actual(x)[124+j] in (0,1) for j in(0,1)) and actual(x)[128]>=sum(actual(x)[7:9])-1e-8 for x in a))
 gate(d+' no contact authority override',all(x['mode']!=1 or x['contact_move_rc']==[0,0] and x['contact_observe']==0 for x in a))
 gate(d+' contact current stage and full actual actuation before credited movement',all(group(x)[10]==group(z)[10] or (contact(x)[5]==4 and x['contact_sample']==0 and x['mode']==1 and actual(x)[93]==1) for z,x in zip(a,a[1:])))
 gate(d+' no contact violation or safety latch bypass',all((contact(z)[5]!=7 and safe(z)[5]!=5) or (x['mode']==0 and x['cmd'][5]==x['cmd'][11]==x['cmd'][14]==x['cmd'][15]==0) for z,x in zip(a,a[1:])))
 gate(d+' receipt only complete',all(not outcome(x) or all(m[10] for m in sess(x)['members']) and group(x)[12]>=30 for x in r))
 print(d,'pos',pos(a[-1]),'group',group(r[-1]),'safety',safe(r[-1]))
for d,target in [('main26',[.4,0]),('diagonal26',[.3,.15]),('protect26',[.4,0]),('early-recontact26',[.4,0])]:
 r,a=tr[d];gate(d+' arrived actual goal and receipt',math.dist(pos(a[-1]),target)<.020 and outcome(r[-1])==260050 and math.hypot(*actual(a[-1])[66:68])<.002 and group(r[-1])[11]>0)
for d in ('weak26','blocked26','no-consent26','hold-only26','withdraw26','protect-no-command26','strict-onset26'):
 r,a=tr[d];gate(d+' no outcome',outcome(r[-1])==0)
for d in ('weak26','blocked26','no-consent26'):
 r,a=tr[d];gate(d+' defer no actuation',all(x['cmd'][5]==x['cmd'][11]==x['cmd'][14]==x['cmd'][15]==0 and actual(x)[93]==0 for x in a))
r,a=tr['protect26'];b=[x for x in a if x['mode']==2];l=[x for x in a if x['mode']==3];sett=[x for x in a if 1120<x['tick']<=1600 and actual(x)[101]==1]
gate('actual protective braking',bool(b) and abs(actual(a[1119])[66]-.15)<1e-5 and .005<pos(b[-1])[0]-pos(a[1119])[0]<.015 and math.hypot(*actual(b[-1])[66:68])<=.002 and sum(actual(x)[96]+actual(x)[97]for x in b)<-.1)
gate('actual controlled lowering and measured contact',len(l)>=350 and bool(sett) and max(actual(x)[102]for x in a if 1120<x['tick']<=1600)<=.06 and max(actual(x)[128]for x in a if 1120<x['tick']<=1600)<175 and all(actual(x)[100]>0 for x in l if actual(x)[1]>.76) and all(x['mode']==3 for x in a if 1128<x['tick']<=1600 and actual(x)[1]>.76))
gate('lower plane physically settled',bool(sett) and abs(actual(sett[-1])[1]-.71817)<.001 and abs(sum(actual(sett[-1])[7:9])-140)<.1 and safe(r[-1])[10]>0)
gate('fresh route actual resume',safe(r[-1])[13]==1 and safe(r[-1])[11]==0 and [(x['observed_route'],x['rc'])for x in r if x['action']=='P']==[(0,0),(2,0),(0,0)])
gate('no active transport while protective/unknown',all(x['mode']!=1 and actual(x)[93]==0 for x in a if 1120<x['tick']<=1600))
gate('unprotected fall unsafe latch',safe(tr['protect-no-command26'][0][-1])[5]==5 and safe(tr['protect-no-command26'][0][-1])[11]>0)
gate('withdraw unsafe latch',safe(tr['withdraw26'][0][-1])[5]==5 and safe(tr['withdraw26'][0][-1])[11]>0)
gate('withdraw no protective consent bypass',all(x['mode']==0 and x['cmd'][5]==x['cmd'][11]==x['cmd'][14]==x['cmd'][15]==0 for x in tr['withdraw26'][1] if x['tick']>1120))
gate('weak body predicted support cannot reproduce R24 unsafe physical translation',all(x['predicted_feasible']==0 and actual(x)[64]==actual(x)[65]==0 for x in tr['weak26'][1]))
gate('new hand epochs after actual released lower plane',all(contact(r[-1])[10+j]>contact(a[1599])[10+j] and sum(actual(x)[110+j]for x in a if x['tick']>1600)>0 for j in(0,1)) and actual(a[1599])[124:126]==[0,0] and contact(r[-1])[18]==1 and contact(r[-1])[16]==0)
gate('bench actual substep onset velocity and peak during protection bounded',max(max(actual(x)[129:131])for x in a if 1120<x['tick']<=1600)<=.15 and max(actual(x)[128]for x in a if 1120<x['tick']<=1600)<175 and sum(actual(x)[131]+actual(x)[132]for x in a if 1120<x['tick']<=1600)>=2)
gate('actual both hand force loss during lower settle',any(actual(x)[124]==0 and actual(x)[125]==0 and actual(x)[101]==1 for x in a if 1120<x['tick']<=1600))
re,ae=tr['early-recontact26']
gate('stale prior contact receipt denied after fresh revision',any(x['action']=='X' and x['rc']<0 for x in re))
firstmove=next((x['tick'] for x in ae if x['tick']>1600 and x['mode']==1),None)
gate('early move requested but gated until fresh 30 real support ticks',firstmove is not None and firstmove>1630 and all(x['mode']==0 for x in ae if 1600<x['tick']<firstmove) and contact(ae[firstmove-2])[7]>=30 and all(actual(x)[1]>.90 and abs(actual(x)[3])<.001 and abs(actual(x)[4])<.005 for x in ae[firstmove-31:firstmove-1]))
rn,an=tr['strict-onset26'];gate('strict measured onset threshold negative latches no carry',contact(rn[-1])[5]==7 and contact(rn[-1])[19]>0 and any(max(actual(x)[108:110])>.005 for x in an) and not any(x['mode']==1 for x in an) and outcome(rn[-1])==0)
for d in ('r26-live','r26-geometry','r26-instant'):
 for fn in ('trace.jsonl','render-ledger.tsv','physical.bin','sync.bin','grasp.bin','safety.bin','contact.bin','state.txt','task-stats.json'):
  gate(d+' exact '+fn,(E/d/fn).read_bytes()==(E/'protect26'/fn).read_bytes())
def split(name,base,fixture,inp,cut):
 lines=(I/f'{inp}-r26.txt').read_text().splitlines();pre=T/f'{name}-pre.txt';post=T/f'{name}-post.txt';pre.write_text('\n'.join(lines[:cut])+'\n');post.write_text('\n'.join(lines[cut:])+'\n')
 p=T/f'{name}-prefix';q=T/f'{name}-suffix';cmd=[str(B),'--r26',str(I/f'{fixture}-r26-fixture.txt')]
 subprocess.run(cmd+[str(pre),'-',str(p),'1','0','1'],check=True)
 subprocess.run(cmd+[str(post),str(p/'state.txt'),str(q),'1','0','1'],check=True)
 for fn in ('physical.bin','sync.bin','grasp.bin','safety.bin','contact.bin','state.txt','task-stats.json','render-last.ppm'):
  gate(name+' exact '+fn,(q/fn).read_bytes()==(E/base/fn).read_bytes())
 gate(name+' trace join',(p/'trace.jsonl').read_bytes()+(q/'trace.jsonl').read_bytes()==(E/base/'trace.jsonl').read_bytes())
 gate(name+' ledger join',(p/'render-ledger.tsv').read_text().splitlines()+(q/'render-ledger.tsv').read_text().splitlines()[2:]==(E/base/'render-ledger.tsv').read_text().splitlines())
split('moving-before-invalidation','protect26','general-open','protect',12)
split('route-invalidated','protect26','general-open','protect',13)
split('lowered','protect26','general-open','protect',14)
split('relifted','protect26','general-open','protect',16)
checks.sort(key=lambda x:x['name']);r={'PASS':sum(x['passed']for x in checks),'FAIL':sum(not x['passed']for x in checks),'checks':checks};(E/'r26-results.json').write_text(json.dumps(r,indent=2)+'\n');print(r['PASS'],r['FAIL'])
for x in checks:
 if not x['passed']:print('FAIL',x['name'])
sys.exit(bool(r['FAIL']))
