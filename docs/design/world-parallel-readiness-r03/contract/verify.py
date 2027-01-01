import copy,json,hashlib,subprocess,tempfile,shutil,sys,os
from collections import Counter
from pathlib import Path
from adapter import P,CATS,OWNERS,PLANS,digest,locator
from build_fixture import pin
from build_r03 import SPEC,NEW_KINDS
from civil_gates import CivilOracle
L=lambda n:json.loads((P/n).read_text())
S=L('fixture-original-payloads.json');R=L('fixture-authority-registry.json');J=L('fixture-commit-ledger.json');T=L('fixture-trust-pin.json')
def oracle(s=S,r=R,j=J,t=T):return CivilOracle(t,r,s,j)
def copyx():return copy.deepcopy(S),copy.deepcopy(R),copy.deepcopy(J)
def repin(s,r,j):return oracle(s,r,j,pin(s,r,j))
def row(r,n):return next(x for x in r['issues'] if x['source_key']==n)
def ref(x):return {k:x[k] for k in ('world','branch','contract','kind','record_id','version','revision','region','epoch')}
F={x['source_key']:ref(x) for x in R['issues']}
tests=[]
def ck(name,expect,out,**kw):
 ok=out['code']==expect and out['production_authorization'] is False and not out.get('actual_execution',False)
 tests.append(dict(name=name,expected=expect,actual=out['code'],passed=ok,**kw))
 if not ok:print('FAIL',name,out)
def direct(n,changes=None,principal='fixture:reader',at=100,o=None):
 return (o or oracle()).resolve({**F[n],**(changes or {})},principal,at)
def source(n,other=None,wrapper=None,o=None):
 f=F[n];return (o or oracle()).adapt_source(f['contract'],f['kind'],other or n,wrapper or S[n])
def mutate(n,fn,update_locator=True,update_members=False):
 s,r,j=copyx();fn(s[n]['record']); rr=row(r,n);rr['payload_sha256']=digest(s[n])
 if update_locator:rr['locator']=locator(rr['contract'],rr['kind'],s[n])
 # independently pin altered semantic evidence only for specific test controls.
 if update_members:
  def patch(v):
   if isinstance(v,dict):
    if v.get('record_id')==rr['record_id'] and v.get('revision')==rr['revision'] and 'payload_sha256' in v:v['payload_sha256']=rr['payload_sha256']
    for x in v.values():patch(x)
   if isinstance(v,list):
    for x in v:patch(x)
  patch(j);patch(r['civil_operation_links'])
 return repin(s,r,j)
# old input rows unchanged; old exact replay uses original adapter (not accidental reclassification)
priorS=L('prior/fixture-original-payloads.json');priorR=L('prior/fixture-authority-registry.json');priorJ=L('prior/fixture-commit-ledger.json')
assert all(S[k]==v for k,v in priorS.items()) and R['issues'][:len(priorR['issues'])]==priorR['issues'] and J[:len(priorJ)]==priorJ
for x in priorS:ck('旧発行保持 '+x,'IDENTITY_RESOLVED_FIXTURE',direct(x))
for k,n,id,rev in SPEC:
 ck('発行済厳密参照 '+n,'IDENTITY_RESOLVED_FIXTURE',direct(n),type=k)
 ck('原本参照 '+n,'IDENTITY_RESOLVED_FIXTURE',source(n),type=k)
 for fld,v,why in [('world','world:other','REFERENCE_UNRESOLVED'),('branch','branch:other','REFERENCE_UNRESOLVED'),('contract','urn:wrong','REFERENCE_UNRESOLVED'),('version','0.9.0','REFERENCE_UNRESOLVED'),('revision','999','REFERENCE_UNRESOLVED'),('epoch','6','REQUEST_AUTHORITY_MISMATCH'),('region','fixture:other','REQUEST_AUTHORITY_MISMATCH'),('kind','Snapshot' if k!='Snapshot' else 'Command','TYPE_MISMATCH')]:
  ck(n+' '+fld,why,direct(n,{fld:v}),type=k)
 ck(n+' unauthorized','ACCESS_DENIED',direct(n,principal='fixture:stranger'),type=k)
 ck(n+' endpoint-1','IDENTITY_RESOLVED_FIXTURE',direct(n,at=999),type=k)
 ck(n+' endpoint','AUTHORITY_TIME',direct(n,at=1000),type=k)
 ck(n+' unissued','IDENTITY_NOT_ISSUED',source(n,other='unissued:'+n),type=k)
 ck(n+' hash is not ID','REFERENCE_UNRESOLVED',direct(n,{'record_id':digest(S[n])}),type=k)
 if k in NEW_KINDS:
  w=copy.deepcopy(S[n]);w['record']['context']['branch_id']='branch:other'
  ck(n+' source tampering','PAYLOAD_DIGEST_MISMATCH',source(n,wrapper=w),type=k)
  for fld,val,reason in [('owner','clock','WRONG_OWNER'),('source_key','unresolved','SOURCE_UNRESOLVED'),('payload_sha256','0'*64,'PAYLOAD_DIGEST_MISMATCH'),('status','candidate','IDENTITY_NOT_ISSUED')]:
   s,r,j=copyx();row(r,n)[fld]=val
   ck(n+' issued row '+fld,reason,direct(n,o=repin(s,r,j)),type=k)
  s,r,j=copyx();r['issues'].append(copy.deepcopy(row(r,n)))
  ck(n+' duplicate exact','AMBIGUOUS_IDENTITY',direct(n,o=repin(s,r,j)),type=k)
  s,r,j=copyx();r['issues'].append({**row(r,n),'record_id':'fixture:other-'+n,'source_key':'other-'+n})
  ck(n+' duplicate locator','AMBIGUOUS_LOCATOR',direct(n,o=repin(s,r,j)),type=k)
  s,r,j=copyx();r['issues'].append({**row(r,n),'record_id':'fixture:other-'+n,'revision':'91'})
  ck(n+' duplicate source','AMBIGUOUS_SOURCE',source(n,o=repin(s,r,j)),type=k)
  ck(n+' context mismatch','SOURCE_CONTEXT_MISMATCH',direct(n,o=mutate(n,lambda b:b['context'].update(branch_id='branch:other'))),type=k)
  s,r,j=copyx();rr=row(r,n);rr['locator']={**rr['locator'],'unexpected':True}
  ck(n+' locator corruption','SOURCE_LOCATOR_MISMATCH',direct(n,o=repin(s,r,j)),type=k)
  s,r,j=copyx();row(r,n)['readers'].append('fixture:stranger')
  ck(n+' unpinned registry','TRUST_DIGEST_MISMATCH',direct(n,o=oracle(s,r,j)),type=k)
# Positive and matched repinned controls for storage, articulation, and operation.
def st(o=None):return (o or oracle()).storage_gate(F['cabinet-book-trial'],F['cabinet-content'])
ck('finite storage candidate only','STORAGE_CANDIDATE_ONLY',st())
for n,fn,why in [
 ('cabinet-book-trial',lambda b:b.update(opening_assessment='blocked'),'STORAGE_ASSESSMENT_NOT_CLEAR'),
 ('cabinet-content',lambda b:b.update(unit='L'),'STOCK_UNIT_UNRESOLVED'),
 ('cabinet-book-trial',lambda b:b.update(item_mass_kg=None),'STOCK_UNKNOWN'),
 ('cabinet-content',lambda b:b.update(quantity=2.),'STOCK_PROJECTION_MISMATCH'),
 ('cabinet-book-trial',lambda b:b['oriented_item_extent_m'].update(x_m=.7),'STORAGE_EXTENT_EXCEEDED'),
 ('cabinet-book-trial',lambda b:b.update(item_mass_kg=3.),'STORAGE_OVER_CAPACITY'),
 ('cabinet-content',lambda b:b['container'].update(revision='2'),'CONTAINER_REVISION_MISMATCH')]:
 ck('storage '+why,why,st(mutate(n,fn)))
def art(o=None):return (o or oracle()).articulation_gate(F['chair-joint'],F['chair-seat-install'])
ck('joint state, no motion permission','JOINT_STATE_CANDIDATE_ONLY',art())
for n,fn,why in [
 ('chair-seat-install',lambda b:b['part'].update(revision='2'),'INSTALL_COMPONENT_MISMATCH'),
 ('chair-seat-install',lambda b:b.update(state='detaching'),'INSTALL_NOT_EFFECTIVE'),
 ('chair-seat-install',lambda b:b['effective_from'].update(world_time_us='63000000'),'INSTALL_NOT_EFFECTIVE'),
 ('chair-joint',lambda b:b.update(physical_state='obstructed'),'JOINT_OBSTRUCTED_OR_UNKNOWN'),
 ('chair-joint',lambda b:b.update(actual_value=.1),'JOINT_RANGE_INVALID')]:
 ck('joint '+why,why,art(mutate(n,fn)))
def ch(suf):return [F[f'{x}-{suf}-{y}'] for x,y in [('command','fixture'),('receipt','committed'),('event','fixture'),('bundle','fixture'),('snapshot','fixture'),('checkpoint','fixture')]]
def op(o=None,key='chair-clean-committed',chain=None):return (o or oracle()).operation_gate(F[key],F['chair-condition'],chain or ch('gamma'))
ck('civil journal provenance, not physical operation','CIVIL_OPERATION_JOURNAL_LINKED_FIXTURE',op())
ck('old proposed revision cannot commit','OPERATION_NOT_COMMITTED',op(key='chair-clean-proposed'))
ck('unrelated valid journal alpha cannot authorize','OPERATION_EMBEDDED_RECEIPT_BUNDLE_MISMATCH',op(chain=ch('alpha')))
for n,fn,why in [
 ('chair-clean-committed',lambda b:b.update(kind='repair'),'OPERATION_OUTSIDE_CIVIL_FIXTURE'),
 ('chair-condition',lambda b:b['object'].update(revision='2'),'OPERATION_OBJECT_REVISION_MISMATCH'),
 ('chair-condition',lambda b:b['at'].update(world_time_us='61000000'),'CONDITION_PRECEDES_COMMIT'),
 ('chair-clean-committed',lambda b:b.update(receipt=copy.deepcopy(S['receipt-alpha-committed']['record'])),'OPERATION_EMBEDDED_RECEIPT_BUNDLE_MISMATCH'),
 ('chair-clean-committed',lambda b:b.update(operation_id='fixture:another-clean'),'OPERATION_INTENT_MISMATCH')]:
 ck('operation '+why,why,op(mutate(n,fn,update_members=True)))
s,r,j=copyx();r['civil_operation_links']=[]
ck('no independent op link','OPERATION_LINK_UNRESOLVED_OR_AMBIGUOUS',op(repin(s,r,j)))
s,r,j=copyx();r['civil_operation_links'].append(copy.deepcopy(r['civil_operation_links'][0]))
ck('duplicate independent op link','OPERATION_LINK_UNRESOLVED_OR_AMBIGUOUS',op(repin(s,r,j)))
s,r,j=copyx();r['civil_operation_links'][0]['condition']['payload_sha256']='0'*64
ck('wrong condition evidence','OPERATION_EVIDENCE_MISMATCH',op(repin(s,r,j)))
# Earlier types remain tested but unresolved in production. Untouched explicitly denied.
coverage=[]
for (urn,k),p in PLANS.items():
 coverage.append(dict(contract=urn,kind=k,owner_candidate=p['expected_authoritative_owner_candidate'],locator_fields=p['locator_required_fields'],status='FIXTURE_ADAPTER_TESTED' if k in CATS else 'ADAPTER_REQUIRED',r03_added=k in NEW_KINDS,production_resolved=False))
 if k not in CATS:ck('untouched '+k,'UNSUPPORTED_TYPE',oracle().resolve({**F['chair-clean-committed'],'kind':k}))
# Exact source copies; baseline replay in separate dir from frozen R02.
sources=L('SOURCE-LOCK.json')
for f in sources['files']:
 b=(P/f['path']).read_bytes();assert len(b)==f['bytes'] and hashlib.sha256(b).hexdigest()==f['sha256']
with tempfile.TemporaryDirectory() as td:
 d=Path(td)/'r02';shutil.copytree(P/'prior',d);shutil.copytree(P/'source',d/'source')
 c=subprocess.run([sys.executable,'verify.py'],cwd=d,check=True,capture_output=True,text=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
 exact=all((P/'prior'/n).read_bytes()==(d/n).read_bytes() for n in ('RESULTS.json','TESTS.json','COVERAGE.json'));assert exact
 old=json.loads((d/'RESULTS.json').read_text());assert old['new_pass']==396 and old['old_tests']==62 and old['old_exact']
summary=dict(new_tests=len(tests),new_pass=sum(x['passed'] for x in tests),old_r02_tests=396,old_r02_exact=exact,old_boundary_tests=62,old_boundary_exact=True,source_files_locked=len(sources['files']),schema_types=134,native_self_prior=85,nonself_total=49,added_types=len(NEW_KINDS),nonself_fixture_adapter_tested=len(CATS),nonself_untouched=49-len(CATS),test_issued_rows=len(R['issues']),actual_production_resolved=0,recognized_production_adapters=0,real_authority=False,production_authorization=False,actual_journal=False,product_tests=0,reason_counts=dict(Counter(x['actual'] for x in tests)))
witnesses=dict(storage=st(),articulation=art(),operation=op(),old_proposed=op(key='chair-clean-proposed'),unrelated_valid_chain=op(chain=ch('alpha')),all_production_authorization=False)
assert witnesses['storage']['remaining_mass_kg']==1.4 and witnesses['storage']['reserved'] is False
assert witnesses['articulation']['motion_authorized'] is False and witnesses['operation']['actual_object_changed'] is False
for n,v in [('GATE-WITNESSES.json',witnesses),('RESULTS.json',summary),('TRACK-SUMMARY.json',summary),('COVERAGE.json',coverage),('TESTS.json',tests)]:(P/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(summary,indent=2));assert summary['new_tests']==summary['new_pass']
