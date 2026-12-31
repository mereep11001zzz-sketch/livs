import json,hashlib,copy,csv
from pathlib import Path
from collections import Counter
from jsonschema import Draft202012Validator
from referencing import Registry,Resource
W='urn:livs:world101:contract:0.1.0#/$defs/'
F='urn:livs:f01-f02:design-supplement:0.1.0#/$defs/'
R=lambda k:{"$ref":W+k}
E=lambda *v:{"enum":list(v)}
N=lambda x:{"anyOf":[x,{"type":"null"}]}
A=lambda x:{"type":"array","items":x}
S={"type":"string","minLength":1}
P={"type":"number","minimum":0}
I={"type":"integer","minimum":0}
L=R('LiveRef');T=R('TimeRef');PR=R('PayloadRef');ID=R('LiveID');C=R('Counter');LEASE={"$ref":F+"ControlLease"}
MODE=E('direct','goal','autonomous','delegated')
base={"context":R('WorldContext'),"self":L,"as_of":T,"event":L}
def O(props,common=True):
 p={**(base if common else {}),**props};return {"type":"object","properties":p,"required":list(p),"additionalProperties":False}
defs={
'IntentCore':O(dict(actor=L,controller=ID,mode=MODE,goal=PR,priority=I,basis=PR,importance=E('ordinary','major'),delegation=N(L),proposed_at=T,deadline=N(T))),
'InputSampleCore':O(dict(actor=L,lease=L,lease_epoch=C,device=PR,channel=E('move','look','posture','interaction','safe_other'),profile=PR,sequence=C,phase=E('press','hold','release','axis','reset'),value={"type":"number","minimum":-1,"maximum":1},sample_time_us=C,ingested_at=T)),
'AffordanceCore':O(dict(actor=L,target=L,function=PR,conditions=A(PR),status=E('candidate','eligible','blocked','unknown'),basis=PR)),
'ConstraintCore':O(dict(actor=L,target=N(L),kind=E('physical','body','knowledge','permission','consent','time','resource'),state=E('allowed','blocked','unknown'),basis=PR)),
'PlanCore':O(dict(intent=L,actor=L,steps=A(PR),status=E('proposed','ready','blocked','cancelled'),requirements=A(PR),alternatives=A(PR),review_at=N(T))),
'DelegationCore':O(dict(author=L,individual=L,scope=PR,budget_rule=N(PR),major_policy=E('hold','explicit_scope'),start=T,end=N(T),status=E('active','revoked','expired'))),
'ActionAttemptCore':O(dict(actor=L,intent=L,plan=N(L),command=R('Command'),lease=LEASE,target=N(L),state=E('proposed','admitted','executing','completed','failed','interrupted','cancelled'),reservations=A(L),start=N(T),end=N(T))),
'ActionProgressCore':O(dict(attempt=L,elapsed_action_seconds=P,step_start=T,step_end=T,effect_index=C,committed_event=L,effect_refs=A(PR),fraction={"type":"number","minimum":0,"maximum":1})),
'OutcomeCore':O(dict(attempt=L,state=E('success','partial','failed','interrupted','cancelled'),actual_refs=A(PR),progress=A(L),remaining=N(PR),reason=N(S),receipt=R('Receipt'))),
'ExperienceCore':O(dict(actor=L,attempt=L,outcome=L,executed_seconds=P,experience=N(PR))),
'HandoffCore':O(dict(individual=L,from_mode=MODE,to_mode=MODE,old_lease=LEASE,new_lease=LEASE,location=PR,body=PR,progress=N(PR),effective_at=T)),
'AutonomyProposalCore':O(dict(individual=L,context_basis=PR,knowledge_basis=PR,values_basis=PR,candidates=A(L),chosen=N(L),status=E('proposed','selected','held','rejected'),pending=N(L)))
}
schema={"$schema":"https://json-schema.org/draft/2020-12/schema","$id":"urn:livs:f08:design-supplement:0.1.0","title":"F08 limited supplement envelopes, not executable product","$defs":defs,"oneOf":[O({"kind":{"const":k},"record":{"$ref":"#/$defs/"+k}},False) for k in defs]}
def dump(path,x,pretty=True):
 Path(path).write_text(json.dumps(x,ensure_ascii=False,indent=2 if pretty else None,separators=None if pretty else (',',':'))+'\n')
dump('supplement.schema.json',schema)
expected={'world-contract.schema.json':'a87c3b55caf084c3c4673dfc04279b43cf854605','f01-f02-supplement.schema.json':'c5a718f75d6f038a61ea9e2fefee249a3cca3af0','f03-f09-supplement.schema.json':'9a672f6dfe16d12ca3040606be083d894b1eb45e','f04-supplement.schema.json':'6448612ebf5e99bbbfdae0ccb4e8ba0ccee8364a','f05-f06-f10-supplement.schema.json':'1ad2cbd70adca6284fe98622a1f13e8d1d2ce105','f07-supplement.schema.json':'246370dbf221c2a109061965afd7e79996a075a8'}
registry=Registry();hashes={}
for n,h in expected.items():
 b=(Path('reference')/n).read_bytes();sha=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest();assert sha==h;hashes[n]=sha
 a=json.loads(b);registry=registry.with_resource(a['$id'],Resource.from_contents(a))
Draft202012Validator.check_schema(schema);validator=Draft202012Validator(schema,registry=registry)
ctx={"world_id":"world:test","branch_id":"branch:test","schema_version":"0.1.0"}
ref=lambda i:{"context":ctx,"id":i,"revision":"1"}
t=lambda i:{"world_time_us":str(i),"world_min":"0","tick_id":"1"}
pr={"contract":"fictional-fixture","record_id":"payload:test","version":"0.1.0","revision":"1"}
b={"context":ctx,"self":ref("record:test"),"as_of":t(30),"event":ref("event:test")}
lease=dict(context=ctx,lease_id='lease:a',individual=ref('liv:a'),controller_id='controller:a',lease_epoch='1',delegation_ref=None,effective_from=t(0),effective_until=None,status='active')
old_lease=lease|dict(status='released',effective_until=t(10))
new_lease=lease|dict(lease_id='lease:b',controller_id='controller:b',lease_epoch='2',effective_from=t(10))
cmd=dict(context=ctx,command_id='command:a',actor_id='liv:a',controller_id='controller:a',authority_region='region:a',authority_epoch='1',expected_revisions=[ref('liv:a')],intent_ref=pr,payload_hash='a'*64,submitted_at=t(3))
receipt=dict(context=ctx,command_id='command:a',payload_hash='a'*64,status='committed',commit_seq='1',outcome_ref=pr,reason=None)
records={
'IntentCore':dict(actor=ref('liv:a'),controller='controller:a',mode='direct',goal=pr,priority=1,basis=pr,importance='ordinary',delegation=None,proposed_at=t(1),deadline=None),
'InputSampleCore':dict(actor=ref('liv:a'),lease=ref('lease:a'),lease_epoch='1',device=pr,channel='move',profile=pr,sequence='1',phase='press',value=1,sample_time_us='5',ingested_at=t(10)),
'AffordanceCore':dict(actor=ref('liv:a'),target=ref('object:a'),function=pr,conditions=[pr],status='candidate',basis=pr),
'ConstraintCore':dict(actor=ref('liv:a'),target=ref('object:a'),kind='physical',state='unknown',basis=pr),
'PlanCore':dict(intent=ref('intent:a'),actor=ref('liv:a'),steps=[pr],status='ready',requirements=[pr],alternatives=[],review_at=t(30)),
'DelegationCore':dict(author=ref('controller:a'),individual=ref('liv:a'),scope=pr,budget_rule=pr,major_policy='hold',start=t(0),end=None,status='active'),
'ActionAttemptCore':dict(actor=ref('liv:a'),intent=ref('intent:a'),plan=ref('plan:a'),command=cmd,lease=lease,target=ref('object:a'),state='executing',reservations=[],start=t(5),end=None),
'ActionProgressCore':dict(attempt=ref('action:a'),elapsed_action_seconds=1,step_start=t(5),step_end=t(10),effect_index='1',committed_event=ref('event:a'),effect_refs=[pr],fraction=.5),
'OutcomeCore':dict(attempt=ref('action:a'),state='success',actual_refs=[pr],progress=[ref('progress:a')],remaining=None,reason=None,receipt=receipt),
'ExperienceCore':dict(actor=ref('liv:a'),attempt=ref('action:a'),outcome=ref('outcome:a'),executed_seconds=1,experience=pr),
'HandoffCore':dict(individual=ref('liv:a'),from_mode='autonomous',to_mode='direct',old_lease=old_lease,new_lease=new_lease,location=pr,body=pr,progress=pr,effective_at=t(10)),
'AutonomyProposalCore':dict(individual=ref('liv:a'),context_basis=pr,knowledge_basis=pr,values_basis=pr,candidates=[ref('intent:a')],chosen=ref('intent:a'),status='selected',pending=None)}
def refs(x):
 if isinstance(x,dict):
  if 'context' in x:yield x['context']
  for v in x.values():yield from refs(v)
 elif isinstance(x,list):
  for v in x:yield from refs(v)
def us(x):return int(x['world_time_us'])
def same(a,b):return a['context']==b['context'] and a['id']==b['id']
def semantics(k,r):
 if any(c!=r['context'] for c in refs(r)):return False
 now=us(r['as_of'])
 if k=='IntentCore':return us(r['proposed_at'])<=now and (r['deadline'] is None or us(r['deadline'])>=us(r['proposed_at'])) and (r['mode']!='delegated' or r['delegation'] is not None)
 if k=='InputSampleCore':return us(r['ingested_at'])<=now and (r['phase'] not in ('release','reset') or r['value']==0)
 if k=='AffordanceCore':return r['status']!='eligible' or bool(r['conditions'])
 if k=='PlanCore':return r['status']!='ready' or bool(r['steps'])
 if k=='DelegationCore':
  return r['end'] is None or us(r['start'])<us(r['end'])
 if k=='ActionAttemptCore':
  q=r['command'];l=r['lease'];a=r['actor'];s=r['start'];e=r['end'];mode=r['state']
  if a['id']!=q['actor_id'] or not same(a,l['individual']) or q['controller_id']!=l['controller_id']:return False
  if s is not None and (us(q['submitted_at'])>us(s) or us(s)>now or us(l['effective_from'])>us(s)):return False
  if mode=='executing':return s is not None and e is None and l['status']=='active' and (l['effective_until'] is None or now<us(l['effective_until']))
  if mode in ('completed','failed','interrupted','cancelled'):return e is not None and us(e)<=now and (s is None or us(s)<=us(e)) and (mode!='completed' or s is not None)
  return e is None
 if k=='ActionProgressCore':return us(r['step_start'])<=us(r['step_end'])<=now and (r['elapsed_action_seconds']==0 or bool(r['effect_refs']))
 if k=='OutcomeCore':
  rec=r['receipt'];state=r['state']
  if state=='success':return rec['status']=='committed' and rec['commit_seq'] is not None and rec['outcome_ref'] is not None and bool(r['actual_refs']) and r['remaining'] is None
  if state=='partial':return rec['status'] in ('committed','interrupted') and bool(r['progress']) and bool(r['actual_refs']) and r['remaining'] is not None and r['reason'] is not None
  return rec['status'] in ('rejected','interrupted','committed') and r['reason'] is not None and (not r['progress'] or bool(r['actual_refs']))
 if k=='ExperienceCore':return (r['executed_seconds']>0)==(r['experience'] is not None)
 if k=='HandoffCore':
  o=r['old_lease'];n=r['new_lease'];a=r['individual'];et=us(r['effective_at'])
  return same(a,o['individual']) and same(a,n['individual']) and o['lease_id']!=n['lease_id'] and int(o['lease_epoch'])<int(n['lease_epoch']) and o['status'] in ('released','expired') and n['status']=='active' and o['effective_until'] is not None and us(o['effective_until'])==us(n['effective_from'])==et<=now
 if k=='AutonomyProposalCore':
  s=r['status'];c=r['chosen']
  if s=='selected':return c is not None and any(same(c,x) for x in r['candidates']) and r['pending'] is None
  if s=='held':return c is None and r['pending'] is not None
  return c is None
 return True
fixtures=[];results=[]
def test(k,r,stage,want,label):
 inp={'kind':k,'record':r};got=validator.is_valid(inp) and (stage=='shape' or semantics(k,r))
 fixtures.append(dict(name=label,stage=stage,expected=want,input=inp))
 results.append(dict(name=label,stage=stage,expected=want,actual=got,match=got==want))
for k,x in records.items():
 r=copy.deepcopy(b|x);test(k,r,'shape',True,k+' nominal')
 bad=copy.deepcopy(r);del bad['event'];test(k,bad,'shape',False,k+' missing event')
 bad=copy.deepcopy(r);bad['extra']=1;test(k,bad,'shape',False,k+' extra field')
 test(k,r,'semantics',True,k+' local meaning')
 bad=copy.deepcopy(r);bad['self']['context']={**bad['self']['context'],'branch_id':'branch:other'};test(k,bad,'semantics',False,k+' cross branch')
for k,delta in [
 ('IntentCore',{'mode':'delegated'}),('IntentCore',{'deadline':t(0)}),
 ('InputSampleCore',{'phase':'release'}),('AffordanceCore',{'status':'eligible','conditions':[]}),
 ('PlanCore',{'steps':[]}),('DelegationCore',{'end':t(0)}),
 ('ActionAttemptCore',{'actor':ref('liv:other')}),('ActionAttemptCore',{'lease':lease|{'status':'expired'}}),
 ('ActionProgressCore',{'step_end':t(4)}),('OutcomeCore',{'remaining':pr}),
 ('OutcomeCore',{'receipt':receipt|{'status':'pending','commit_seq':None}}),
 ('ExperienceCore',{'executed_seconds':0}),('HandoffCore',{'new_lease':new_lease|{'lease_epoch':'1'}}),
 ('HandoffCore',{'old_lease':lease}),('AutonomyProposalCore',{'chosen':ref('intent:other')})]:
 test(k,copy.deepcopy(b|records[k]|delta),'semantics',False,k+' negative '+next(iter(delta)))
for k,delta in [
 ('InputSampleCore',{'phase':'release','value':0}),('IntentCore',{'mode':'delegated','delegation':ref('delegation:a')}),
 ('ActionAttemptCore',{'state':'interrupted','end':t(20)}),
 ('OutcomeCore',{'state':'partial','remaining':pr,'reason':'fictional interruption','receipt':receipt|{'status':'interrupted'}}),
 ('ExperienceCore',{'executed_seconds':0,'experience':None}),
 ('AutonomyProposalCore',{'status':'held','chosen':None,'pending':ref('decision:a')})]:
 test(k,copy.deepcopy(b|records[k]|delta),'semantics',True,k+' alternate '+next(iter(delta)))
req=list(csv.DictReader(open('requirements.tsv'),delimiter='\t'));cases=list(csv.DictReader(open('acceptance-cases.tsv'),delimiter='\t'))
assert len(req)==28 and len(cases)==62
assert len({r['要求ID'] for r in req})==28 and len({x['ケースID'] for x in cases})==62
assert {r['要求ID'] for r in req}=={c['要求ID'] for c in cases} and all(c['状態']=='未実施' for c in cases)
Path('fixtures').mkdir(exist_ok=True)
for k in defs:
 dump('fixtures/'+k+'.json',[x for x in fixtures if x['input']['kind']==k],False)
out=dict(source_blob_hashes=hashes,requirements=len(req),future_cases=len(cases),integration_future_cases=10,product_tests_run=0,core_types=len(defs),by_stage=dict(Counter(r['stage'] for r in results)),matches=sum(r['match'] for r in results),total=len(results),scope='artificial schema shapes and single-record local semantics only; not actual real-time input, autonomy, physical motion, cross-record authority, permissions, replay or game test',results=results)
dump('verification.json',out);print({k:v for k,v in out.items() if k!='results'});assert all(r['match'] for r in results)
