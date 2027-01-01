import copy,json,hashlib,subprocess,tempfile,shutil,sys,os
from collections import Counter
from pathlib import Path
from adapter import P,CATS,CATALOGUE,OWNERS,PLANS,digest,locator
from build_fixture import pin
from build_r04 import SPEC,NEW_KINDS
from r04_gates import R04Oracle
L=lambda n:json.loads((P/n).read_text())
S=L('fixture-original-payloads.json');R=L('fixture-authority-registry.json');J=L('fixture-commit-ledger.json');T=L('fixture-trust-pin.json')
def oracle(s=S,r=R,j=J,t=T):return R04Oracle(t,r,s,j)
def copyx():return copy.deepcopy(S),copy.deepcopy(R),copy.deepcopy(J)
def repin(s,r,j):return oracle(s,r,j,pin(s,r,j))
def row(r,n):return next(x for x in r['issues'] if x['source_key']==n)
def ref(x):return {k:x[k] for k in ('world','branch','contract','kind','record_id','version','revision','region','epoch')}
F={x['source_key']:ref(x) for x in R['issues']}
tests=[]
def ck(name,expect,out,**kw):
 good=out['code']==expect and out['production_authorization'] is False and not out.get('actual_execution',False)
 tests.append(dict(name=name,expected=expect,actual=out['code'],passed=good,**kw))
 if not good:print('FAIL',name,out)
def direct(n,changes=None,principal='fixture:reader',at=100,o=None):return (o or oracle()).resolve({**F[n],**(changes or {})},principal,at)
def source(n,other=None,wrapper=None,o=None):
 f=F[n];return (o or oracle()).adapt_source(f['contract'],f['kind'],other or n,wrapper or S[n])
def mutate(n,fn,update_locator=True):
 s,r,j=copyx();fn(s[n]['record']);rr=row(r,n);rr['payload_sha256']=digest(s[n])
 if update_locator:rr['locator']=locator(rr['contract'],rr['kind'],s[n])
 return repin(s,r,j)
priorS=L('prior/fixture-original-payloads.json');priorR=L('prior/fixture-authority-registry.json');priorJ=L('prior/fixture-commit-ledger.json')
assert all(S[k]==v for k,v in priorS.items()) and R['issues'][:len(priorR['issues'])]==priorR['issues'] and J[:len(priorJ)]==priorJ
for n in priorS:ck('prior exact '+n,'IDENTITY_RESOLVED_FIXTURE',direct(n))
for k,n,id,rev in SPEC:
 expect='CATALOGUE_RECORD_RESOLVED_FIXTURE' if k in CATALOGUE else 'IDENTITY_RESOLVED_FIXTURE'
 ck('issued '+n,expect,direct(n),type=k)
 ck('source '+n,expect,source(n),type=k)
 for fld,val,why in [('world','world:other','REFERENCE_UNRESOLVED'),('branch','branch:other','REFERENCE_UNRESOLVED'),('contract','urn:wrong','REFERENCE_UNRESOLVED'),('version','0.9.0','REFERENCE_UNRESOLVED'),('revision','999','REFERENCE_UNRESOLVED'),('epoch','6','REQUEST_AUTHORITY_MISMATCH'),('region','fixture:other','REQUEST_AUTHORITY_MISMATCH'),('kind','Snapshot','TYPE_MISMATCH')]:
  ck(n+' '+fld,why,direct(n,{fld:val}),type=k)
 ck(n+' access','ACCESS_DENIED',direct(n,principal='fixture:stranger'),type=k)
 ck(n+' endpoint-1',expect,direct(n,at=999),type=k)
 ck(n+' endpoint','AUTHORITY_TIME',direct(n,at=1000),type=k)
 ck(n+' unissued','IDENTITY_NOT_ISSUED',source(n,other='unissued:'+n),type=k)
 ck(n+' hash not id','REFERENCE_UNRESOLVED',direct(n,{'record_id':digest(S[n])}),type=k)
 for fld,val,reason in [('owner','clock','WRONG_OWNER'),('source_key','unresolved','SOURCE_UNRESOLVED'),('payload_sha256','0'*64,'PAYLOAD_DIGEST_MISMATCH'),('status','candidate','IDENTITY_NOT_ISSUED')]:
  s,r,j=copyx();row(r,n)[fld]=val;ck(n+' row '+fld,reason,direct(n,o=repin(s,r,j)),type=k)
 s,r,j=copyx();r['issues'].append(copy.deepcopy(row(r,n)));ck(n+' duplicate exact','AMBIGUOUS_IDENTITY',direct(n,o=repin(s,r,j)),type=k)
 s,r,j=copyx();r['issues'].append({**row(r,n),'record_id':'fixture:other-'+n,'source_key':'other-'+n});ck(n+' duplicate locator','AMBIGUOUS_LOCATOR',direct(n,o=repin(s,r,j)),type=k)
 s,r,j=copyx();r['issues'].append({**row(r,n),'record_id':'fixture:other-'+n,'revision':'91'});ck(n+' duplicate source','AMBIGUOUS_SOURCE',source(n,o=repin(s,r,j)),type=k)
 s,r,j=copyx();rr=row(r,n);rr['locator']={**rr['locator'],'unexpected':True};ck(n+' locator corruption','SOURCE_LOCATOR_MISMATCH',direct(n,o=repin(s,r,j)),type=k)
 s,r,j=copyx();row(r,n)['readers'].append('fixture:stranger');ck(n+' unpinned registry','TRUST_DIGEST_MISMATCH',direct(n,o=oracle(s,r,j)),type=k)
 if k in CATALOGUE:
  s,r,j=copyx();row(r,n)['scope_type']='live';ck(n+' catalogue only','CATALOGUE_SCOPE_MISMATCH',direct(n,o=repin(s,r,j)),type=k)
  ck(n+' live world reject','REFERENCE_UNRESOLVED',direct(n,{'world':'world:fixture','branch':'branch:fixture'}),type=k)
 else:
  path={'FactRef':'fact','KnowledgeRef':'observer','BioClock':'individual'}.get(k)
  def drift(b): (b[path] if path else b)['context']['branch_id']='branch:other'
  ck(n+' context mismatch','SOURCE_CONTEXT_MISMATCH',direct(n,o=mutate(n,drift)),type=k)
# paired authority and causal gates. All remain synthetic, every success explicit candidate-only.
def gate(name,refs,expect,changes=(),kwargs=None):
 o=oracle() if not changes else mutate(*changes);ret=getattr(o,name)(*[F[n] for n in refs],**(kwargs or {}));ck(name+':'+expect,expect,ret);return ret
fund=['balance-A','hold-A','currency-A','quote-A','settlement-proposed']
witness={}
witness['funds']=gate('funds_candidate',fund,'FUNDS_PROPOSAL_ONLY')
for n,fn,code in [
 ('hold-A',lambda b:b['account'].update(revision='2'),'FUNDS_IDENTITY_MISMATCH'),
 ('hold-A',lambda b:b.update(state='released'),'HOLD_NOT_OPEN'),
 ('hold-A',lambda b:b.update(captured_minor='501'),'HOLD_OR_BALANCE_INVALID'),
 ('settlement-proposed',lambda b:b.update(state='committed'),'SETTLEMENT_NOT_PROPOSAL'),
 ('settlement-proposed',lambda b:b['posting_records'][0].update(command_id='fixture:other'),'POSTING_CAUSE_MISMATCH'),
 ('settlement-proposed',lambda b:b['posting_records'][0]['lines'][1].update(signed_minor='99'),'POSTING_NOT_BALANCED'),
 ('settlement-proposed',lambda b:b['hold_refs'][0].update(id='fixture:other'),'PROPOSAL_LINK_MISMATCH'),
 ('settlement-proposed',lambda b:b['hold_refs'][0].update(revision='2'),'PROPOSAL_LINK_MISMATCH'),
 ('quote-A',lambda b:b.update(fee_minor='101'),'FEE_EXCEEDS_DEBIT')]:
 gate('funds_candidate',fund,code,(n,fn))
gate('funds_candidate',fund,'HOLD_NOT_OPEN',kwargs={'at':65_000_000})
gate('funds_candidate',fund,'QUOTE_EXPIRED_OR_NOT_YET',kwargs={'at':59_000_000})
witness['parcel']=gate('parcel_candidate',['parcel-proposed'],'PARCEL_AREA_CANDIDATE_ONLY')
gate('parcel_candidate',['parcel-proposed'],'PARCEL_AREA_NOT_CONSERVED',('parcel-proposed',lambda b:b.update(new_area_m2=[40.,70.])))
gate('parcel_candidate',['parcel-proposed'],'SOURCE_SCHEMA_INVALID',('parcel-proposed',lambda b:b['new_parcels'][1].update(id=b['new_parcels'][0]['id'])))
gate('parcel_candidate',['parcel-proposed'],'PARCEL_DUPLICATE_ID',('parcel-proposed',lambda b:b['new_parcels'][1].update(id=b['new_parcels'][0]['id'],revision='2')))
witness['route']=gate('route_candidate',['path-edge'],'EDGE_DIMENSION_CANDIDATE_ONLY')
gate('route_candidate',['path-edge'],'EDGE_NOT_EFFECTIVE',kwargs={'at':70_000_000})
gate('route_candidate',['path-edge'],'EDGE_LIMIT_EXCEEDED',kwargs={'width':1.3})
gate('route_candidate',['path-edge'],'EDGE_NOT_OPEN',('path-edge',lambda b:b.update(physical_state='closed')))
witness['knowledge']=gate('knowledge_candidate',['fact-occurrence','knowledge-observer'],'KNOWLEDGE_CANDIDATE_ONLY')
gate('knowledge_candidate',['fact-occurrence','knowledge-observer'],'KNOWLEDGE_CAUSALITY',('knowledge-observer',lambda b:b['received_at'].update(world_time_us='61000000')))
gate('knowledge_candidate',['fact-occurrence','knowledge-observer'],'FACT_LINK_MISMATCH',('knowledge-observer',lambda b:b['source_fact']['fact'].update(revision='2')))
witness['design']=gate('design_candidate',['catalogue-house','catalogue-area','design-unmapped'],'DESIGN_CATALOGUE_ONLY')
gate('design_candidate',['catalogue-house','catalogue-area','design-unmapped'],'DESIGN_SOURCE_LINK_MISMATCH',('design-unmapped',lambda b:b['source'].update(raw_key='other')))
gate('design_candidate',['catalogue-house','catalogue-area','design-unmapped'],'DESIGN_RUNTIME_UNQUALIFIED',('design-unmapped',lambda b:b.update(status='linked')))
witness['role']=gate('role_candidate',['civic-grant','decision-denied'],'ROLE_DECISION_NOT_APPROVED')
gate('role_candidate',['civic-grant','decision-denied'],'ROLE_ORG_MISMATCH',('decision-denied',lambda b:b['organization'].update(revision='2')))
witness['decision']=gate('decision_candidate',['decision-pending'],'DECISION_PENDING_CANDIDATE_ONLY')
gate('decision_candidate',['decision-pending'],'DECISION_OUTSIDE_WINDOW',kwargs={'at':65_000_000})
gate('decision_candidate',['decision-pending'],'DECISION_OUTSIDE_WINDOW',kwargs={'at':59_000_000})
gate('decision_candidate',['decision-pending'],'DECISION_NOT_PENDING',('decision-pending',lambda b:b.update(status='accepted')))
witness['entry']=gate('entry_candidate',['entry-rejected'],'ENTRY_NOT_ELIGIBLE')
gate('entry_candidate',['entry-rejected'],'ENTRY_ASSIGNMENT_UNQUALIFIED',('entry-rejected',lambda b:b.update(status='committed')))
witness['branch']=gate('branch_candidate',['branch-registry','snapshot-gamma-fixture'],'BRANCH_PARENT_MISMATCH')
gate('branch_candidate',['branch-registry','snapshot-gamma-fixture'],'BRANCH_FORK_MISMATCH',('branch-registry',lambda b:b.update(parent_branch='branch:fixture',fork_hash='0'*64)))
gate('branch_candidate',['branch-registry','snapshot-gamma-fixture'],'BRANCH_CREATION_UNQUALIFIED',('branch-registry',lambda b:b.update(parent_branch='branch:fixture',fork_seq=S['snapshot-gamma-fixture']['record']['commit_seq'],fork_hash=S['snapshot-gamma-fixture']['record']['state_hash'])))
witness['migration']=gate('migration_candidate',['migration-pending'],'MIGRATION_NOT_VERIFIED')
gate('migration_candidate',['migration-pending'],'MIGRATION_RUNTIME_UNQUALIFIED',('migration-pending',lambda b:b.update(result='passed')))
witness['bioclock']=gate('bioclock_candidate',['bio-clock'],'BIOCLOCK_PROJECTION_ONLY')
# earlier exact original oracle and outputs; independent clone preserves all nested R02/R01 probes.
locks=L('SOURCE-LOCK.json')
for f in locks['files']:
 b=(P/f['path']).read_bytes();assert len(b)==f['bytes'] and hashlib.sha256(b).hexdigest()==f['sha256']
for f in (P/'source').rglob('*'):
 if f.is_file() and '__pycache__' not in f.parts and f.suffix!='.pyc':assert f.read_bytes()==(P/'prior/source'/f.relative_to(P/'source')).read_bytes(),str(f)
with tempfile.TemporaryDirectory() as td:
 d=Path(td)/'r03';shutil.copytree(P/'prior',d)
 c=subprocess.run([sys.executable,'verify.py'],cwd=d,check=True,capture_output=True,text=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
 exact=all((P/'prior'/n).read_bytes()==(d/n).read_bytes() for n in ('RESULTS.json','TESTS.json','COVERAGE.json','GATE-WITNESSES.json'));assert exact
 old=json.loads((d/'RESULTS.json').read_text());assert old['new_pass']==472 and old['old_r02_tests']==396 and old['old_boundary_tests']==62 and old['old_r02_exact'] and old['old_boundary_exact']
coverage=[]
for (u,k),p in PLANS.items():coverage.append(dict(contract=u,kind=k,owner_candidate=p['expected_authoritative_owner_candidate'],locator_fields=p['locator_required_fields'],status='FIXTURE_ADAPTER_TESTED',r04_added=k in NEW_KINDS,catalogue_only=k in CATALOGUE,production_resolved=False))
summary=dict(new_tests=len(tests),new_pass=sum(x['passed'] for x in tests),old_r03_tests=472,old_r03_exact=exact,old_r02_tests=396,old_r02_exact=True,old_boundary_tests=62,old_boundary_exact=True,source_files_locked=len(locks['files']),schema_types=134,native_self_prior=85,nonself_total=49,added_types=len(NEW_KINDS),nonself_fixture_adapter_tested=len(CATS),nonself_untouched=49-len(CATS),catalogue_only_adapters=2,test_issued_rows=len(R['issues']),actual_production_resolved=0,recognized_production_adapters=0,real_authority=False,production_authorization=False,actual_journal=False,product_tests=0,reason_counts=dict(Counter(x['actual'] for x in tests)))
for n,v in [('GATE-WITNESSES.json',witness),('RESULTS.json',summary),('TRACK-SUMMARY.json',summary),('COVERAGE.json',coverage),('TESTS.json',tests)]:(P/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(summary,indent=2));assert summary['new_tests']==summary['new_pass']
