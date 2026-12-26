"""Synthetic constitutional procedure fixtures. Not real law or the LIVS game."""
from pathlib import Path
import json,math
P=Path(__file__).resolve().parent
cases=[]
def test(label,result,expected):
 assert result==expected,(label,result,expected)
 cases.append(dict(test=label,expected=expected,result=result))
def vote(seats,yes,no,abstain,mode='ordinary'):
 present=yes+no+abstain
 if min(yes,no,abstain)<0 or present>seats:return False
 if present < seats//2+1:return False
 if mode=='amendment':return yes>=math.ceil(2*seats/3)
 # fixture rule: majority of participating members; actual countries may define differently
 return yes>present/2
test('parliamentary_cabinet_confidence',vote(100,38,18,4),True)
test('confidence_tie_not_adopted',vote(100,30,30,0),False)
test('lack_of_quorum',vote(100,49,0,0),False)
test('constitutional_amendment_threshold',vote(100,66,10,0,'amendment'),False)
test('constitutional_amendment_supermajority',vote(100,67,10,0,'amendment'),True)
def appointment(model,provenance,confidence=False):
 if model in ('PR','CM'):return provenance=='legislature' and confidence
 if model=='PE':return provenance=='verified_election'
 if model=='SP':return provenance=='head_nomination_with_parliament' and confidence
 if model=='CO':return provenance=='council_resolution'
 if model=='CA':return provenance=='authorized_selection_body'
 return False
test('president_from_verified_election',appointment('PE','verified_election'),True)
test('president_not_appointed_by_player',appointment('PE','server_admin'),False)
test('constitutional_monarch_cabinet_requires_confidence',appointment('CM','legislature',False),False)
test('semi_president_dual_process',appointment('SP','head_nomination_with_parliament',True),True)
test('collective_council_uses_resolution',appointment('CO','council_resolution'),True)
test('administration_requires_constitutional_selection',appointment('CA','authorized_selection_body'),True)
# Explicit role claims and jurisdiction; server moderation is not a game constitutional office.
powers={'legislature':{'national_law','national_budget'},'regional_assembly':{'regional_education','regional_budget'},'municipal':{'local_park_permit','local_business_permit'},'cabinet':{'execute_national_budget'},'court':{'hear_appeal'},'ceremonial_monarch':{'ceremony'}}
def authorized(role,action):
 return action in powers.get(role,set())
test('monarch_cannot_spend_by_ceremonial_position',authorized('ceremonial_monarch','execute_national_budget'),False)
test('server_admin_not_legislator',authorized('server_admin','national_law'),False)
test('federal_region_can_approve_regional_education',authorized('regional_assembly','regional_education'),True)
test('regional_assembly_cannot_override_national_currency_law',authorized('regional_assembly','national_law'),False)
test('municipal_permit_in_assigned_scope',authorized('municipal','local_business_permit'),True)
def federal_amend(yes,regions):
 return vote(100,yes,100-yes,0,'amendment') and regions>=math.ceil(2*6/3)
test('federal_amendment_misses_region_approval',federal_amend(72,3),False)
test('federal_amendment_with_regional_approval',federal_amend(72,4),True)
def spending(role,authorized_budget,proposed):
 return authorized(role,'execute_national_budget') and proposed<=authorized_budget and proposed>=0
test('budgeted_spend_within_cap',spending('cabinet',1000,740),True)
test('budget_over_cap_rejected',spending('cabinet',1000,1001),False)
# Law version and effective time independent from vote. Preserve original legal version.
laws={'permit-law':[dict(version=1,effective_day=0,application='old-rule')]}
events={}
def enact(ev,role,law,new,effective_day,passed):
 intent=(role,law,new,effective_day,passed)
 if ev in events:return 'idempotent' if events[ev]==intent else 'conflict'
 if not passed or not authorized(role,'national_law') or effective_day<laws[law][-1]['effective_day']:return 'rejected'
 laws[law].append(dict(version=laws[law][-1]['version']+1,effective_day=effective_day,application=new));events[ev]=intent;return 'enacted'
def effective(law,day):
 return max((x for x in laws[law] if x['effective_day']<=day),key=lambda x:x['version'])
test('law_adopted_future_effective',enact('E1','legislature','permit-law','new-rule',5,True),'enacted')
test('law_before_effective_day_retains_old_version',effective('permit-law',4)['version'],1)
test('law_after_effective_day_has_new_version',effective('permit-law',5)['version'],2)
test('identical_session_retry_is_idempotent',enact('E1','legislature','permit-law','new-rule',5,True),'idempotent')
test('changed_payload_same_event_id_rejected',enact('E1','legislature','permit-law','different-rule',5,True),'conflict')
assert len(laws['permit-law'])==2
# Administrative appeal: eligible evidence, hearing opportunity, scope and reasons, not assumed guilt.
def appeal(role,jurisdiction,evidence_logged,hearing_offered):
 return authorized(role,'hear_appeal') and jurisdiction and evidence_logged and hearing_offered
test('appeal_requires_hearing_and_record',appeal('court',True,True,False),False)
test('eligible_appeal_ready_for_adjudication',appeal('court',True,True,True),True)
(P/'governance-fixture-results.json').write_text(json.dumps(dict(status='hypothetical procedure tests only',test_count=len(cases),tests=cases,law_versions=laws,actual_constitution_or_game_not_verified=True),indent=2)+'\n')
print(len(cases),'hypothetical procedure fixtures passed')
