import copy,json,hashlib,sys,tempfile,subprocess,os,shutil
from adapter import P,Oracle,CATS,OWNERS,PLANS,key,digest,locator
from build_fixture import pin
from collections import Counter
L=lambda name:json.loads((P/name).read_text())
S=L('fixture-original-payloads.json'); R=L('fixture-authority-registry.json'); J=L('fixture-commit-ledger.json'); T=L('fixture-trust-pin.json')
def copyx():return copy.deepcopy(S),copy.deepcopy(R),copy.deepcopy(J)
def ref(r):return {k:r[k] for k in ('world','branch','contract','kind','record_id','version','revision','region','epoch')}
by={r['source_key']:r for r in R['issues']}
F={k:ref(r) for k,r in by.items()}
def oracle(s=S,r=R,j=J,t=T):return Oracle(t,r,s,j)
def row(r,key):return next(v for v in r['issues'] if v['source_key']==key)
def repin(s,r,j):return oracle(s,r,j,pin(s,r,j))
tests=[]
def check(name,expected,out,**details):
    tests.append(dict(name=name,expected=expected,actual=out['code'],passed=expected==out['code'] and out['production_authorization'] is False,**details))
    if not tests[-1]['passed']:print('FAIL',name,out)
def direct(k,changes=None,principal='fixture:reader',at=100,o=None):
    v=copy.deepcopy(F[k]);v.update(changes or {})
    return (o or oracle()).resolve(v,principal,at)
def source(k,changes=None,source_key=None,o=None):
    v=copy.deepcopy(S[k]);v['record'].update(changes or {})
    return (o or oracle()).adapt_source(by[k]['contract'],by[k]['kind'],source_key or k,v)
def chain(suffix='alpha',o=None,changes=None):
    refs=[F[f'{x}-{suffix}-{y}'] for x,y in [('command','fixture'),('receipt','committed'),('event','fixture'),('bundle','fixture'),('snapshot','fixture'),('checkpoint','fixture')]]
    for idx,v in (changes or {}).items():refs[idx]=v
    return (o or oracle()).journal_chain(*refs)
def signed_payload(s,r,j,k,mutator,update_locator=True):
    mutator(s[k]['record'])
    r0=row(r,k);r0['payload_sha256']=digest(s[k])
    if update_locator:r0['locator']=locator(r0['contract'],r0['kind'],s[k])
    # This updates the synthetic externally issued member only in matched altered cases,
    # exercising semantic controls beyond trust-integrity controls.
    for z in j:
        for m in z['members']+z['checkpoint']:
            if m['record_id']==r0['record_id'] and m['revision']==r0['revision']:m['payload_sha256']=r0['payload_sha256']
for k,v in F.items():
    check('解決: '+k,'IDENTITY_RESOLVED_FIXTURE',direct(k),type=v['kind'],path='ref')
    check('原本から発行済IDへ: '+k,'IDENTITY_RESOLVED_FIXTURE',source(k),type=v['kind'],path='source')
    for field,value,reason in [('branch','branch:wrong','REFERENCE_UNRESOLVED'),('world','world:wrong','REFERENCE_UNRESOLVED'),('revision','999','REFERENCE_UNRESOLVED'),('contract','urn:other','REFERENCE_UNRESOLVED'),('version','0.9.0','REFERENCE_UNRESOLVED'),('epoch','6','REQUEST_AUTHORITY_MISMATCH'),('region','fixture:wrong','REQUEST_AUTHORITY_MISMATCH'),('kind','Snapshot' if v['kind']!='Snapshot' else 'Command','TYPE_MISMATCH')]:
        check('不一致 '+field+': '+k,reason,direct(k,{field:value}),type=v['kind'])
    check('非許可者: '+k,'ACCESS_DENIED',direct(k,principal='fixture:stranger'),type=v['kind'])
    check('権限期限直前: '+k,'IDENTITY_RESOLVED_FIXTURE',direct(k,at=999),type=v['kind'])
    check('権限期限一致: '+k,'AUTHORITY_TIME',direct(k,at=1000),type=v['kind'])
    check('未発行source: '+k,'IDENTITY_NOT_ISSUED',source(k,source_key='foo-'+k),type=v['kind'])
    b=copy.deepcopy(S[k]['record']['context']);b['branch_id']='branch:other'
    check('内容改変: '+k,'PAYLOAD_DIGEST_MISMATCH',source(k,{'context':b}),type=v['kind'])
K='clock-sample-fixture'
check('hashを発行済IDの代替にしない','REFERENCE_UNRESOLVED',direct(K,{'record_id':digest(S[K])}))
check('入力辞書でない','INCOMPLETE_REFERENCE',oracle().resolve(None))
check('revisionの型が違う','INCOMPLETE_REFERENCE',direct(K,{'revision':17}))
check('曖昧なrevision表記','INCOMPLETE_REFERENCE',direct(K,{'revision':'017'}))
check('自己指定の権限なし','REQUEST_AUTHORITY_MISMATCH',oracle().resolve({k:v for k,v in F[K].items() if k!='epoch'}))

s,r,j=copyx();r['issues'].append(copy.deepcopy(row(r,K)))
check('台帳重複・同ID','AMBIGUOUS_IDENTITY',direct(K,o=repin(s,r,j)))
check('発行元の重複','AMBIGUOUS_SOURCE',source(K,o=repin(s,r,j)))
s,r,j=copyx();r['issues'].append({**row(r,K),'record_id':'fixture:duplicate-clock','source_key':'same-time-other'})
check('同スコープ/版/同locator・別ID','AMBIGUOUS_LOCATOR',direct(K,o=repin(s,r,j)))
for field,value,reason in [('owner','baseline','WRONG_OWNER'),('epoch','6','AUTHORITY_EPOCH_OR_REGION'),('region','fixture:other','AUTHORITY_EPOCH_OR_REGION'),('status','proposal','IDENTITY_NOT_ISSUED'),('payload_sha256','d'*64,'PAYLOAD_DIGEST_MISMATCH'),('source_key','missing','SOURCE_UNRESOLVED')]:
    s,r,j=copyx();row(r,K)[field]=value
    check('発行行の'+field+'不一致',reason,direct(K,o=repin(s,r,j)))
s,r,j=copyx();r['owners']['clock']['kinds']=[]
check('種別に対する権威欠落','AUTHORITY_UNKNOWN',direct(K,o=repin(s,r,j)))
s,r,j=copyx();r['owners']['clock']['branch']='branch:other'
check('権威の枝不一致','AUTHORITY_SCOPE',direct(K,o=repin(s,r,j)))
s,r,j=copyx();r['issues'][2]['readers'].append('fixture:stranger')
check('改竄台帳を信頼ピンで拒否','TRUST_DIGEST_MISMATCH',direct(K,o=oracle(s,r,j)))
s,r,j=copyx();s[K]['record']['presence_count']='999'
check('改竄原本を信頼ピンで拒否','TRUST_DIGEST_MISMATCH',direct(K,o=oracle(s,r,j)))
s,r,j=copyx();j[0]['commit_seq']='999'
check('改竄ジャーナルを信頼ピンで拒否','TRUST_DIGEST_MISMATCH',direct(K,o=oracle(s,r,j)))
s,r,j=copyx();signed_payload(s,r,j,K,lambda b:b['context'].update(branch_id='branch:other'))
check('発行元との枝不一致','SOURCE_CONTEXT_MISMATCH',direct(K,o=repin(s,r,j)))
s,r,j=copyx();signed_payload(s,r,j,K,lambda b:b.update(rate_denominator=0))
check('原本スキーマ型不一致','SOURCE_SCHEMA_INVALID',direct(K,o=repin(s,r,j)))
s,r,j=copyx();signed_payload(s,r,j,K,lambda b:b['time'].update(tick_id='99'),False)
check('原本locator未一致','SOURCE_LOCATOR_MISMATCH',direct(K,o=repin(s,r,j)))
s,r,j=copyx();s[K]=copy.deepcopy(s['lease-entry-fixture']);row(r,K)['payload_sha256']=digest(s[K])
check('原本タグ不一致','SOURCE_TYPE_MISMATCH',direct(K,o=repin(s,r,j)))
s,r,j=copyx();signed_payload(s,r,j,'command-alpha-fixture',lambda b:b.update(authority_epoch='6'))
check('命令自体の権威世代不一致','COMMAND_AUTHORITY_MISMATCH',direct('command-alpha-fixture',o=repin(s,r,j)))
check('旧pending版の厳密参照','IDENTITY_RESOLVED_FIXTURE',direct('receipt-alpha-pending'))
check('旧pending版で確定扱い不可','RECEIPT_NOT_COMMITTED',chain(changes={1:F['receipt-alpha-pending']}))
check('正しいalpha確定組','JOURNAL_LINKED_FIXTURE',chain())
check('正しいbeta確定組','JOURNAL_LINKED_FIXTURE',chain('beta'))
check('正しく発行された別Receipt','COMMAND_RECEIPT_MISMATCH',chain(changes={1:F['receipt-beta-committed']}))
check('正しく発行された別Event','COMMIT_CAUSALITY',chain(changes={2:F['event-beta-fixture']}))
check('正しく発行された別Bundle','BUNDLE_MISMATCH',chain(changes={3:F['bundle-beta-fixture']}))
check('高watermarkでも無関係Checkpoint','CHECKPOINT_EVIDENCE_MISMATCH',chain(changes={4:F['snapshot-beta-fixture'],5:F['checkpoint-beta-fixture']}))
check('別型をjournal欄に流用','JOURNAL_TYPE',chain(changes={0:F[K]}))
def mutate_j(k,fn):
    s,r,j=copyx();signed_payload(s,r,j,k,fn);return repin(s,r,j)
for k,fn,code,n in [
('receipt-alpha-committed',lambda b:b.update(payload_hash='d'*64),'COMMAND_RECEIPT_MISMATCH','同命令IDで異payload'),
('receipt-alpha-committed',lambda b:b.update(commit_seq='43'),'COMMIT_CAUSALITY','receipt別番号'),
('event-alpha-fixture',lambda b:b.update(receipt_ref='fixture:receipt-beta-issued'),'COMMIT_CAUSALITY','event別受領'),
('event-alpha-fixture',lambda b:b['time'].update(world_time_us='0'),'COMMIT_PRECEDES_COMMAND','命令前のevent'),
('bundle-alpha-fixture',lambda b:b['receipt'].update(payload_hash='d'*64),'BUNDLE_MISMATCH','bundle埋込受領改変'),
('snapshot-alpha-fixture',lambda b:b.update(commit_seq='40'),'SNAPSHOT_WATERMARK','古い透かし'),
('snapshot-alpha-fixture',lambda b:b.update(rule_bundle_hash='b'*64),'SNAPSHOT_CAUSALITY','別規則スナップショット'),
('checkpoint-alpha-fixture',lambda b:b['snapshot'].update(state_hash='d'*64),'CHECKPOINT_MISMATCH','埋込snapshot改変')]:
    check(n,code,chain(o=mutate_j(k,fn)))
s,r,j=copyx();j[0]['members'][2]['payload_sha256']='c'*64
check('journal明示メンバー不一致','JOURNAL_EVIDENCE_MISMATCH',chain(o=repin(s,r,j)))
s,r,j=copyx();j[0]['epoch']='6'
check('journal権威世代不一致','JOURNAL_AUTHORITY',chain(o=repin(s,r,j)))
s,r,j=copyx();j.append(copy.deepcopy(j[0]))
check('journal二重確定候補','JOURNAL_AMBIGUOUS_OR_UNRESOLVED',chain(o=repin(s,r,j)))
s,r,j=copyx();j.pop(0)
check('journal未登録','JOURNAL_AMBIGUOUS_OR_UNRESOLVED',chain(o=repin(s,r,j)))
s,r,j=copyx();signed_payload(s,r,j,'snapshot-alpha-fixture',lambda b:b.update(receipt_hash='e'*64));signed_payload(s,r,j,'checkpoint-alpha-fixture',lambda b:b.update(snapshot=copy.deepcopy(s['snapshot-alpha-fixture']['record'])))
check('receipt prefix不一致','SNAPSHOT_RECEIPT_PREFIX_MISMATCH',chain(o=repin(s,r,j)))
# Preserve all R01 source bytes and rerun untouched original 62 boundary probes in temp clone.
locked=L('SOURCE-LOCK.json')
for r in locked['files']:
    data=(P/r['copy']).read_bytes();assert len(data)==r['bytes'] and hashlib.sha256(data).hexdigest()==r['sha256']
with tempfile.TemporaryDirectory() as td:
    orig=P/'source/contract-original'; dst=__import__('pathlib').Path(td)/'replay';shutil.copytree(orig,dst)
    cp=subprocess.run([sys.executable,'verify.py'],cwd=dst,capture_output=True,text=True,check=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
    out=json.loads((dst/'verification.json').read_text())
    old_exact=(dst/'verification.json').read_bytes()==(orig/'verification.json').read_bytes() and all(p.read_bytes()==(orig/'cases'/p.name).read_bytes() for p in (dst/'cases').glob('*.json'))
    assert out['passed']==out['count']==62 and old_exact,cp.stdout
# 35 untouched types explicitly remain blocked even if schema shape valid.
cover=[]
for (urn,kind),plan in PLANS.items():
    cover.append(dict(contract=urn,kind=kind,owner_candidate=plan['expected_authoritative_owner_candidate'],locator_fields=plan['locator_required_fields'],status='FIXTURE_ADAPTER_TESTED' if kind in CATS else 'ADAPTER_REQUIRED',production_resolved=False))
    if kind not in CATS:
        check('未対象型拒否: '+kind,'UNSUPPORTED_TYPE',oracle().resolve({**F[K],'kind':kind}),type=kind)
assert len(cover)==49
summary=dict(new_tests=len(tests),new_pass=sum(t['passed'] for t in tests),old_tests=62,old_exact=old_exact,source_files_locked=len(locked['files']),schema_types=134,native_self_prior=85,nonself_total=49,nonself_fixture_adapter_tested=len(CATS),nonself_untouched=49-len(CATS),test_issued_rows=len(R['issues']),recognized_production_adapters=0,real_authority=False,production_authorization=False,actual_journal=False,product_tests=0,identity_only=True,reason_counts=dict(Counter(t['actual'] for t in tests)))
for n,o in [('TESTS.json',tests),('COVERAGE.json',cover),('RESULTS.json',summary)]:(P/n).write_text(json.dumps(o,indent=2,ensure_ascii=False)+'\n')
print(json.dumps(summary,indent=2));assert summary['new_pass']==summary['new_tests']
