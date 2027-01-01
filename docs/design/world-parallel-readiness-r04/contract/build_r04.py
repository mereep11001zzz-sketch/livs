"""Explicit synthetic registrations; no allocation by resolver, no actual financial acts."""
import copy,json
from adapter import P,CATS,OWNERS,PLANS,locator,digest,CATALOGUE
from contract_registry import make_wrapper,VAL
from build_fixture import pin,t
L=lambda n:json.loads((P/'prior'/n).read_text())
SPEC=[
 ('EntityLifecycle','detail-lifecycle','fixture:detail-lifecycle-issued','1'),
 ('HistoryFactLink','house-history','fixture:house-history-issued','1'),
 ('EntryProposal','entry-rejected','fixture:entry-rejected-issued','1'),
 ('PendingDecision','decision-pending','fixture:decision-pending-issued','1'),
 ('BoundaryLayer','civic-layer','fixture:civic-layer-issued','1'),
 ('ParcelChange','parcel-proposed','fixture:parcel-proposed-issued','1'),
 ('SpatialEdge','path-edge','fixture:path-edge-issued','1'),
 ('RightTerms','right-terms','fixture:right-terms-issued','1'),
 ('OrgRoleGrant','civic-grant','fixture:civic-grant-issued','1'),
 ('AuthorityDecision','decision-denied','fixture:decision-denied-issued','1'),
 ('ContractRevision','contract-draft','fixture:contract-draft-issued','1'),
 ('CurrencyDefinition','currency-A','fixture:currency-A-issued','1'),
 ('AccountBalanceView','balance-A','fixture:balance-A-issued','1'),
 ('FundsHold','hold-A','fixture:hold-A-issued','1'),
 ('FXQuote','quote-A','fixture:quote-A-issued','1'),
 ('SettlementManifest','settlement-proposed','fixture:settlement-proposed-issued','1'),
 ('DesignRef','catalogue-house','fixture:catalogue-house-issued','1'),
 ('DesignAggregate','catalogue-area','fixture:catalogue-area-issued','1'),
 ('DesignMap','design-unmapped','fixture:design-unmapped-issued','1'),
 ('FactRef','fact-occurrence','fixture:fact-occurrence-issued','1'),
 ('KnowledgeRef','knowledge-observer','fixture:knowledge-observer-issued','1'),
 ('Migration','migration-pending','fixture:migration-pending-issued','1'),
 ('Branch','branch-registry','fixture:branch-registry-issued','1'),
 ('BioClock','bio-clock','fixture:bio-clock-issued','1')]
NEW_KINDS={k for k,_,_,_ in SPEC}
def fixture():
 s=L('fixture-original-payloads.json');r=L('fixture-authority-registry.json');j=L('fixture-commit-ledger.json')
 for k,n,id,rev in SPEC:s[n]=make_wrapper(CATS[k],0)
 def b(n):return s[n]['record']
 ctx={'world_id':'world:fixture','branch_id':'branch:fixture','schema_version':'0.1.0'}
 def live(id,rev='1'):return dict(context=copy.deepcopy(ctx),id='fixture:'+id,revision=rev)
 def ref(n,rev='1'):
  k,_,id,_=next(x for x in SPEC if x[1]==n)
  return dict(contract=CATS[k]['contract'],record_id=id,version='0.1.0',revision=rev)
 person=live('person-P');parcel=live('parcel-A');org=live('organization-A');acct=live('account-A');curr=live('currency-A')
 b('detail-lifecycle').update(entity_id=person['id'],change_kind='materialize',before_revision='1',after_revision='2',origin='existing_detail_change',commit_seq='44')
 b('house-history').update(subject=parcel,certainty='confirmed')
 b('entry-rejected').update(proposal_id='fixture:entry-X',target_ref=None,status='rejected')
 b('decision-pending').update(decision_id='fixture:decision-P',individual=person,status='pending',proposed_at=t(60_000_000,101),deadline=t(65_000_000,103))
 b('civic-layer').update(layer_id='fixture:layer-A',layer_kind='cadastral',geometry_version='3',effective_from=t(60_000_000,101),status='draft')
 b('parcel-proposed').update(operation='split',previous_parcels=[parcel],new_parcels=[live('parcel-B'),live('parcel-C')],parent_area_m2=100.,new_area_m2=[40.,60.],survey_tolerance_m2=0.001,status='proposed')
 b('path-edge').update(edge_id='fixture:edge-A',from_place=live('place-A'),to_place=live('place-B'),width_m=1.2,clearance_m=2.,max_abs_grade=.04,physical_state='open',effective_from=t(60_000_000,101),effective_to=t(70_000_000,104))
 b('right-terms')['right'].update(asset=parcel,holder=person)
 b('civic-grant').update(grant_id='fixture:grant-A',organization=org,member=person,decision_ref=ref('decision-denied'))
 b('decision-denied').update(decision_id='fixture:decision-A',organization=org,outcome='denied')
 b('contract-draft').update(contract=live('contract-A'),party_refs=[person,org],status='draft')
 b('currency-A').update(currency=curr,display_code='FIX',minor_exponent=2,issuer=org,status='candidate')
 b('balance-A').update(account=acct,holder=person,currency=curr,posted_minor='2500',held_minor='500',approved_credit_remaining_minor='0',authorized_negative_balance=False,as_of_seq='43')
 b('hold-A').update(hold_id='fixture:hold-A',account=acct,currency=curr,amount_minor='500',captured_minor='0',state='held',expires_at=t(65_000_000,103))
 b('quote-A').update(quote=live('quote-A'),source_currency=curr,destination_currency=live('currency-B'),provider=org,rate_numerator='3',rate_denominator='2',fee_minor='20',fee_currency=curr,issued_at=t(60_000_000,101),expires_at=t(65_000_000,103))
 st=b('settlement-proposed');st.update(settlement_id='fixture:settlement-A',quote_ref=live('quote-A'),hold_refs=[live('hold-A')],state='proposed')
 rec=st['posting_records'][0];rec.update(command_id=st['command_id'])
 rec['lines']=[dict(account=acct,domain='money',unit='FIX',signed_minor='-100',signed_si=None),dict(account=live('account-B'),domain='money',unit='FIX',signed_minor='100',signed_si=None)]
 catalogue=b('catalogue-house');catalogue.update(commit='d'*40,path='fixtures/civil-house.json',raw_key='design-house-A',catalog_version='0.1.0',status='candidate')
 b('catalogue-area').update(source=copy.deepcopy(catalogue),metric='parcel_area',scenario='fixture',period='fixture-year',unit='m2',value=100.)
 b('design-unmapped').update(source=copy.deepcopy(catalogue),runtime_targets=[],status='unmapped')
 b('fact-occurrence').update(fact=live('fact-A'),subject=parcel,effective_from=t(60_000_000,101),announced_at=t(61_000_000,101))
 b('knowledge-observer').update(observer=person,source_fact=copy.deepcopy(b('fact-occurrence')),observed_at=t(62_000_000,102),received_at=t(63_000_000,102),confidence=.7)
 b('migration-pending').update(from_version='0.1.0',to_version='0.2.0',result='pending')
 b('branch-registry').update(parent_branch='branch:parent',fork_seq='43',fork_hash='a'*64)
 b('bio-clock').update(individual=person,bio_time_us='90000000',action_seconds=11.5625)
 for k,n,id,rev in SPEC:
  c=CATS[k];o=OWNERS[k];payload=s[n];cat=k in CATALOGUE
  if not VAL[c['contract']].is_valid(payload):
   errs=list(VAL[c['contract']].iter_errors(payload))
   for e in errs:
    for t0 in e.context:
     if 'posting_records' in list(t0.path) or ('record' in list(t0.path) and len(t0.path)>1):print(t0.path,t0.message)
   raise ValueError(n)
  world='world:design-catalogue' if cat else 'world:fixture';branch='branch:catalogue-fixture' if cat else 'branch:fixture'
  if o not in r['owners']:r['owners'][o]={'world':world,'branch':branch,'region':'fixture:region','epoch':'7','kinds':[]}
  if k not in r['owners'][o]['kinds']:r['owners'][o]['kinds'].append(k)
  issue=dict(world=world,branch=branch,contract=c['contract'],kind=k,record_id=id,version='0.1.0',revision=rev,source_key=n,payload_sha256=digest(payload),locator=locator(c['contract'],k,payload),owner=o,region='fixture:region',epoch='7',status='issued',valid_from='0',valid_until='1000',readers=['fixture:reader'])
  if cat:issue['scope_type']='catalogue-only'
  r['issues'].append(issue)
 return s,r,j
if __name__=='__main__':
 s,r,j=fixture()
 for n,o in [('fixture-original-payloads',s),('fixture-authority-registry',r),('fixture-commit-ledger',j),('fixture-trust-pin',pin(s,r,j))]:(P/(n+'.json')).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n')
 print(len(r['issues']),'issues;',len(NEW_KINDS),'new types')
