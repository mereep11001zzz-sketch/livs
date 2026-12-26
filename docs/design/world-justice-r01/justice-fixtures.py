"""Design-only fictional record handling; no criminal investigation tactics."""
from pathlib import Path
import json
D=Path(__file__).resolve().parent
tests=[]
def ck(name,condition,**data):
 assert condition,name
 tests.append(dict(name=name,passed=True,**data))
# A damaged shared bicycle. The simulator fact isn't a witness report or public record.
truth={'event_id':'W83-E01','kind':'accidental_property_damage','actor':'LIV-B','country':'N08','region':'R1','day':3}
cases={}
def report(cid,event_reference,reporter,claimed,region):
 payload=(event_reference,reporter,claimed,region)
 if cid in cases:return 'duplicate' if cases[cid]['payload']==payload else 'conflict'
 cases[cid]={'payload':payload,'status':'reported','evidence':{},'decisions':[],'appeals':[],'support':[]}
 return 'reported'
ck('report intake',report('C01','W83-E01','LIV-C','LIV-A','R1')=='reported')
ck('replayed report does not duplicate',report('C01','W83-E01','LIV-C','LIV-A','R1')=='duplicate' and len(cases)==1)
ck('changed report same id conflict',report('C01','W83-E01','LIV-C','LIV-B','R1')=='conflict')
C=cases['C01']
def retrieve_truth(role):
 return truth.copy() if role=='simulation' else None
ck('world fact hidden from public and case roles',all(retrieve_truth(x) is None for x in ['public','intake','court','support','player']))
ck('claim is not fact or judgment',C['payload'][2]=='LIV-A' and truth['actor']=='LIV-B' and not C['decisions'])
def read_case(role,region,authorization=False):
 if role=='public':return {'status':C['status']} # no identities or private case contents
 if role=='support' and region=='R1':return {'support_requests':len(C['support'])}
 if role in ['court','caseworker'] and region=='R1' and authorization:return {'status':C['status'],'evidence':dict(C['evidence'])}
 return None
ck('public status privacy',read_case('public','R1')=={'status':'reported'})
ck('cross-region record denied absent authority',read_case('caseworker','R2',True) is None)
ck('local role lacks case-specific authorization',read_case('court','R1',False) is None)
def add_record(eid,source,content,authorization,region,correction_of=None):
 if not authorization or region!='R1':return 'denied'
 entry=dict(source=source,content=content,correction_of=correction_of)
 if eid in C['evidence']:return 'duplicate' if C['evidence'][eid]==entry else 'conflict'
 if correction_of and correction_of not in C['evidence']:return 'unknown original'
 C['evidence'][eid]=entry;return 'stored'
ck('unauthorized edit rejected',add_record('E0','LIV-X','unverified',False,'R1')=='denied')
ck('record observation with source',add_record('E1','LIV-C','saw damage afterward; attribution uncertain',True,'R1')=='stored')
ck('copy retains same source',add_record('E2','LIV-C','saw damage afterward; attribution uncertain',True,'R1')=='stored' and len({e['source'] for e in C['evidence'].values()})==1)
ck('correction appends not overwrites',add_record('E3','LIV-C','cannot identify actor',True,'R1','E1')=='stored' and C['evidence']['E1']['content'].startswith('saw') and C['evidence']['E3']['correction_of']=='E1')
ck('conflicting record id denied',add_record('E1','LIV-Z','other statement',True,'R1')=='conflict')
ck('independent evidence remains scoped',add_record('E4','LIV-D','separate observation inconsistent with original attribution',True,'R1')=='stored' and read_case('court','R1',True)['evidence']['E4']['source']=='LIV-D')
# Court intake / decision is not automatic guilt computation. Check only procedural preconditions.
def hearing(proper_jurisdiction,independent,notified,understands,access_counsel,capacity,law_version):
 if not proper_jurisdiction:return 'jurisdiction review'
 if not independent:return 'independence review'
 if law_version!='W83-R01':return 'law version review'
 if not notified or not understands:return 'notice/interpreter required'
 if not access_counsel:return 'legal aid required'
 if capacity<=0:return 'wait for hearing'
 C['status']='hearing held';return C['status']
for name,args,expected in [
 ('jurisdiction',(False,True,True,True,True,1,'W83-R01'),'jurisdiction review'),
 ('independence',(True,False,True,True,True,1,'W83-R01'),'independence review'),
 ('law version',(True,True,True,True,True,1,'old'),'law version review'),
 ('interpreter',(True,True,True,False,True,1,'W83-R01'),'notice/interpreter required'),
 ('legal aid',(True,True,True,True,False,1,'W83-R01'),'legal aid required'),
 ('capacity',(True,True,True,True,True,0,'W83-R01'),'wait for hearing')]:
 ck('hearing '+name,hearing(*args)==expected and C['status']=='reported')
ck('hearing confirmed',hearing(True,True,True,True,True,1,'W83-R01')=='hearing held')
def record_decision(decision_id,authorized,reason,outcome):
 if not authorized or C['status']!='hearing held' or not reason:return 'rejected'
 if decision_id in {d['id'] for d in C['decisions']}:return 'duplicate'
 C['decisions'].append(dict(id=decision_id,reason=reason,outcome=outcome));C['status']='decision recorded';return C['status']
ck('no adjudication by unrelated role',record_decision('D0',False,'none','not established')=='rejected')
ck('reasoned decision requires independent actor',record_decision('D1',True,'test clerk records independent adjudicator finding: attribution not established','not established')=='decision recorded' and C['decisions'][0]['outcome']=='not established')
def request_appeal(did,by,reason):
 if not any(d['id']==did for d in C['decisions']) or not reason:return 'rejected'
 key=(did,by,reason)
 if key in C['appeals']:return 'duplicate'
 C['appeals'].append(key);return 'review requested'
ck('appeal preserves prior decision',request_appeal('D1','LIV-A','record correction')=='review requested' and len(C['decisions'])==1)
ck('appeal replay',request_appeal('D1','LIV-A','record correction')=='duplicate')
# Support independent of criminal liability and consent required for mediation.
def support(request,needs_help,capacity):
 if request in C['support']:return 'duplicate'
 if not needs_help:return 'eligibility review'
 if capacity<=0:return 'wait for support'
 C['support'].append(request);return 'appointment available'
ck('support does not require guilty finding',support('SUP1',True,1)=='appointment available')
ck('support capacity genuine',support('SUP2',True,0)=='wait for support')
def mediation(civil,both_consent,independent):return 'may proceed' if civil and both_consent and independent else 'other process required'
ck('voluntary civil mediation',mediation(True,True,True)=='may proceed')
ck('cannot impose settlement',mediation(True,False,True)=='other process required')
# shared reference handoff does not create another incident or authorize unrelated access.
def transfer(case_id,from_region,to_region,approved_receiver,reason):
 if case_id not in cases or not approved_receiver or not reason:return 'pending authority'
 return {'case_id':case_id,'source':from_region,'target':to_region,'scope':'authorized case reference'}
ck('cross-region handoff denied',transfer('C01','R1','R2',False,'review')=='pending authority')
ck('authorized handoff same case id',transfer('C01','R1','R2',True,'review')['case_id']=='C01' and len(cases)==1)
# Same number of service requests, different actual capacity in fictitious districts.
capacity=[]
for name,people,staff,slots,funding,reachable in [('千凪（仮）',12,10,9,9,12),('北凪（仮）',12,6,8,7,10)]:
 served=min(people,staff,slots,funding,reachable)
 capacity.append(dict(name=name,requests=people,staff=staff,slots=slots,funding=funding,reachable=reachable,possible=served,unmet=people-served))
ck('legal aid actual capacity differs',capacity[0]['possible']==9 and capacity[1]['possible']==6,capacity=capacity)
out={'status':'fictional design test records, no live law enforcement','passed':len(tests),'failed':0,'tests':tests,'case':{'public_status':C['status'],'claim_not_established':True,'source_count':len({v['source'] for v in C['evidence'].values()}),'appeal_count':len(C['appeals']),'support_count':len(C['support'])},'capacity':capacity,'actual_justice_verified':False}
(D/'justice-fixture-results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print('PASS',len(tests))
