import sys,math,hashlib,json,subprocess,pathlib as P,shutil
E=P.Path('evidence'); I=P.Path('input'); B=P.Path('build/livs_w142_r24');T=E/'r24-checks';T.mkdir(exist_ok=True)
checks=[]
def gate(n,v): checks.append({'name':n,'passed':bool(v)})
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(d):return [json.loads(x) for x in (E/d/'trace.jsonl').read_text().splitlines()]
def adv(r):return [x for x in r if x['advanced']]
def sess(r):return r['sessions'][-1]
def group(r):return sess(r)['group']
def pos(r):return r['actual_state'][64:66]
def outcome(r):return group(r)[6]
def same(d1,d2,fn):return (E/d1/fn).read_bytes()==(E/d2/fn).read_bytes()
profiles=['main24','hold-only24','interrupt24','withdraw24','no-consent24','wrong-authority24','blocked24','weak24','new-session24','diagonal24']
tr={}
for d in profiles:
 r=rows(d); a=adv(r);tr[d]=(r,a)
 f=list(map(int,(E/d/'fixture.txt').read_text().splitlines()[0].split()[1:])); weight=f[3]/1000.;mg=weight/9.81
 gate(d+' physical sequential clock',all(x['tick']==i+1 and x['clock'][2]==x['clock'][3]+24*x['tick'] for i,x in enumerate(a)))
 gate(d+' actual identity rigid data',all(len(x['actual_state'])==92 and len(x['cmd'])==16 and x['actual_state'][0]==x['tick'] and x['actual_state'][40]==f[0]/1000 and x['actual_state'][42]==weight for x in a))
 gate(d+' no force without authority',all(all(x['cmd'][5+j*6]==0 or x['sync_rc'][j]==x['grasp_rc'][j]==0 and x['pre_contact'][j]==1 for j in (0,1)) for x in a))
 gate(d+' no horizontal action without authority',all(all(x['cmd'][14+j]==0 or (x['move_rc'][j]==0 and x['pre_contact'][j]==1 and x['cmd'][5+6*j]>0 and x['observed_route']==0) for j in (0,1)) for x in a))
 gate(d+' object horizontal momentum',all(all(abs(mg*(x['actual_state'][66+j]-z['actual_state'][66+j])*60-sum(x['actual_state'][k+j] for k in (68,70,76)))<1e-7 for j in (0,1)) for z,x in zip(a,a[1:])))
 for k,j in [(43,0),(53,1)]:
  m=f[4+j]/1000
  gate(d+f' body {j} vertical momentum',all(abs(m*(x['actual_state'][k+1]-z['actual_state'][k+1])*60-(x['actual_state'][k+2]+x['actual_state'][k+3]-m*9.81-x['actual_state'][k+4]))<1e-7 for z,x in zip(a,a[1:])))
  gate(d+f' body {j} horizontal momentum',all(all(abs(m*(x['actual_state'][78+j*2+h]-z['actual_state'][78+j*2+h])*60-(x['actual_state'][72+j*2+h]-x['actual_state'][68+j*2+h]))<1e-7 for h in (0,1)) for z,x in zip(a,a[1:])))
 gate(d+' physical transfer equal',all(abs(x['actual_state'][47]-x['actual_state'][5])<1e-8 and abs(x['actual_state'][57]-x['actual_state'][6])<1e-8 for x in a))
 gate(d+' finite actual state',all(math.isfinite(v) for x in a for v in x['actual_state']))
 gate(d+' state digest',sha(E/d/'state.txt')==(E/d/'state.txt.sha256').read_text().strip())
 gate(d+' no unauthorized outcome',all(not outcome(x) or all(m[10] for m in sess(x)['members']) and group(x)[12]>=30 for x in r))
 print(d,'pos',pos(a[-1]),'group',group(r[-1]),'outcome',outcome(r[-1]))
r,a=tr['main24']
gate('main actual moved to goal',math.dist(pos(a[-1]),[.4,0])<.020 and math.hypot(*a[-1]['actual_state'][66:68])<.002)
gate('main qualified actual carrying',group(r[-1])[11]>0 and outcome(r[-1])==240050)
gate('main real varying horizontal force',max(abs(x['actual_state'][68]) for x in a)>0.1 and min(x['actual_state'][68] for x in a)<-.01)
for d in ['hold-only24','blocked24','no-consent24','weak24','withdraw24']:
 r,a=tr[d];gate(d+' no completed carry',outcome(r[-1])==0)
for d in ['hold-only24','blocked24','no-consent24']:
 r,a=tr[d];gate(d+' no horizontal drive',all(not x['cmd'][14] and not x['cmd'][15] for x in a))
r,a=tr['interrupt24'];gate('interrupt actual unknown and resume',[(x['observed_route'],x['rc']) for x in r if x['action']=='P']==[(0,0),(2,0),(0,0)]);gate('interruption physical hold not move authority',all(not x['cmd'][14] and not x['cmd'][15] for x in a if 1120<x['tick']<=1300));gate('interruption eventual actual outcome',outcome(r[-1])==240050 and math.dist(pos(a[-1]),[.4,0])<.020)
gate("diagonal actual goal",math.dist(pos(tr["diagonal24"][1][-1]),[.3,.15])<.020 and outcome(tr["diagonal24"][0][-1])==240050)
r,a=tr['new-session24']
gate('new session same physical position and fresh baseline', math.dist(pos(a[-1]),[.8,0])<.020 and len(r[-1]['sessions'])==2 and r[-1]['sessions'][0]['group'][6]==240050 and r[-1]['sessions'][0]['group'][15]==2 and sess(r[-1])['baseline']==24012 and sess(r[-1])['pose'][:2]==[400,0] and outcome(r[-1])==240060)
gate('new session old grasp and contribution denied',any(x['action']=='X' and x['rc']<0 for x in r) and any(x['action']=='D' and x['receipt']==240041 and x['tick']==3600 and x['rc']<0 for x in r))
gate('withdraw no drive after consent revocation and drift not erased',all(not x['cmd'][14] and not x['cmd'][15] and not x['cmd'][5] and not x['cmd'][11] for x in tr['withdraw24'][1] if x['tick']>1120) and .24<pos(tr['withdraw24'][1][-1])[0]<.30)
gate('weak grounded failure prevents physical outcome despite displacement',math.dist(pos(tr['weak24'][1][-1]),[.4,0])<.020 and tr['weak24'][1][-1]['actual_state'][91]==0 and outcome(tr['weak24'][0][-1])==0)
gate('passive lower plane actual drift and bench load not credited', .24<pos(tr['interrupt24'][1][1299])[0]<.30 and tr['interrupt24'][1][1299]['actual_state'][7]+tr['interrupt24'][1][1299]['actual_state'][8]>139 and group(tr['interrupt24'][1][1299])[10]==group(tr['interrupt24'][1][1119])[10])
gate('wrong authority denied',any(x['result']=='denied_authority' for x in tr['wrong-authority24'][0]))
for d in ('r24-live','r24-geometry','r24-instant'):
 for fn in ('trace.jsonl','render-ledger.tsv','physical.bin','sync.bin','grasp.bin','state.txt','task-stats.json'):
  gate(d+' exact '+fn,same(d,'main24',fn))
# selected full replay at actual input boundaries
def split(name,base,fixture,inp,cut):
 lines=(I/f'{inp}-r24.txt').read_text().splitlines(); pre=T/f'{name}-pre.txt';post=T/f'{name}-post.txt';pre.write_text('\n'.join(lines[:cut])+'\n');post.write_text('\n'.join(lines[cut:])+'\n')
 p=T/f'{name}-prefix';q=T/f'{name}-suffix'
 cmd=[str(B),'--r24',str(I/f'{fixture}-r24-fixture.txt')]
 subprocess.run(cmd+[str(pre),'-',str(p),'1','0','1'],check=True)
 subprocess.run(cmd+[str(post),str(p/'state.txt'),str(q),'1','0','1'],check=True)
 for fn in ('physical.bin','sync.bin','grasp.bin','state.txt','task-stats.json','render-last.ppm'):
  gate(name+' exact '+fn,(q/fn).read_bytes()==(E/base/fn).read_bytes())
 gate(name+' trace join',(p/'trace.jsonl').read_bytes()+(q/'trace.jsonl').read_bytes()==(E/base/'trace.jsonl').read_bytes())
 gate(name+' ledger join',(p/'render-ledger.tsv').read_text().splitlines()+(q/'render-ledger.tsv').read_text().splitlines()[2:]==(E/base/'render-ledger.tsv').read_text().splitlines())
split('midcarry','interrupt24','general-open','interrupt',12)
split('paused','interrupt24','general-open','interrupt',14)
split('before-drive','main24','general-open','main',11)
split('same-object-reopen','new-session24','general-open','new-session',20)
checks.sort(key=lambda x:x['name']);r={'PASS':sum(x['passed'] for x in checks),'FAIL':sum(not x['passed'] for x in checks),'checks':checks}
(E/'r24-results.json').write_text(json.dumps(r,indent=2)+'\n')
print(r['PASS'],r['FAIL'])
for x in checks:
 if not x['passed']:print('FAIL',x['name'])
sys.exit(bool(r['FAIL']))
