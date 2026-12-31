import json,hashlib,copy,csv
from pathlib import Path
from collections import Counter
from jsonschema import Draft202012Validator
from referencing import Registry,Resource
W='urn:livs:world101:contract:0.1.0#/$defs/'
R=lambda k:{"$ref":W+k}
E=lambda *v:{"enum":list(v)}
N=lambda x:{"anyOf":[x,{"type":"null"}]}
A=lambda x:{"type":"array","items":x}
S={"type":"string","minLength":1}
P={"type":"number","minimum":0}
L=R('LiveRef');T=R('TimeRef');PR=R('PayloadRef');C=R('Counter');H=R('Hash')
base={"context":R('WorldContext'),"self":L,"as_of":T,"event":L}
def O(props,common=True):
 p={**(base if common else {}),**props};return {"type":"object","properties":p,"required":list(p),"additionalProperties":False}
mode=E('aggregate','simplified','detailed')
defs={
'DailyActivityOutcomeCore':O(dict(individual=L,activity=PR,place=L,outcome=N(L),consumption=A(PR),experience=N(PR),state=E('planned','partial','complete','interrupted'),remaining=N(PR))),
'LearningSessionCore':O(dict(learner=L,teacher=N(L),program=PR,start=N(T),end=N(T),state=E('scheduled','attended','partial','absent','completed'),outcome=N(L),skill_effect=N(PR),knowledge_effect=N(PR))),
'AssessmentQualificationCore':O(dict(learner=L,criterion=PR,authority=L,result=E('pending','pass','fail','unknown'),evidence=N(PR),recognition=N(L),rights=N(L),valid_from=N(T),valid_until=N(T))),
'WorkResultCore':O(dict(assignment=L,worker=L,contract=PR,start=T,end=N(T),state=E('partial','complete','interrupted'),outcome=L,outputs=A(PR),quality=N(PR),compensation=N(L),remaining=N(PR))),
'ServiceFulfillmentCore':O(dict(customer=L,provider=L,offer=PR,reservation=N(L),contract=PR,state=E('planned','allocated','provided_partial','complete','interrupted','cancelled'),actual_outcome=N(L),receipt=N(L),actual_payment=N(L),remaining=N(PR))),
'PublicServiceResponseCore':O(dict(request=L,agency=L,assigned_staff=A(L),dispatch=N(L),arrival=N(L),outcome=N(L),medical_recovery=N(PR),state=E('requested','assigned','en_route','partial','completed','interrupted','closed'))),
'WorkRevisionCore':O(dict(work=L,prior=N(L),editor=L,source_assets=A(PR),licence=E('verified','unknown','restricted'),artifact=N(PR),state=E('draft','review','adopted','retired'))),
'WorkReleaseCore':O(dict(work_revision=L,publisher=L,licence=E('verified','unknown','restricted'),public_scope=L,state=E('proposed','released','restricted','withdrawn'),release_event=N(L),channel=PR)),
'EventParticipationCore':O(dict(event_id=L,actor=L,role=E('performer','worker','competitor','visitor','guest'),slot=N(L),state=E('invited','reserved','checked_in','participated','left','cancelled'),attendance_event=N(L),attendance_time=N(T))),
'EventOccurrenceCore':O(dict(plan=L,venue=L,planned_start=T,planned_end=T,actual_start=N(T),actual_end=N(T),actual_outcomes=A(L),participants=A(L),state=E('planned','running','partial','completed','postponed','cancelled','interrupted'),remaining=N(PR))),
'CompetitionResultCore':O(dict(session=L,competitor=L,rule_version=PR,rule_state=E('candidate','approved','retired'),outcomes=A(L),score=N({"type":"number"}),unit=S,evidence=N(PR),verdict=E('pending','provisional','confirmed','revised','invalidated'),prior=N(L))),
'DetailTransitionCore':O(dict(target=L,region=L,from_mode=mode,to_mode=mode,source_state=PR,target_state=N(PR),effective_at=T,summary_cutoff=T,pending_refs=A(PR),outcome=N(L),state=E('candidate','committed','interrupted'))),
'PopulationRepresentationCore':O(dict(region=L,species=PR,explicit_ids=A(L),explicit_count=C,anonymous_count=C,total_count=C,source_ledger=PR)),
'RegionalHandoffBundle':O(dict(transfer=R('Transfer'),state=E('prepared','committed','aborted'),checkpoint=PR,commit_seq=C,receipt_refs=A(L),lease=N(L),remaining=N(PR))),
'PlayerSessionCore':O(dict(player=L,individual=L,lease=N(L),join_at=T,leave_at=N(T),state=E('connecting','active','disconnected','recovering'),delegation=N(L),pending_decisions=A(L))),
'ScaleMeasurementCore':O(dict(build=H,platform=E('windows','linux','other'),scenario=PR,hardware=PR,region_count=C,population=C,active_clients=C,trace=PR,kind=E('synthetic','product'),status=E('unverified','limited','pass','fail'),evidence=N(PR))),
'ExtensionManifestCore':O(dict(extension=PR,dependencies=A(PR),permission_scope=N(PR),licence=E('verified','unknown','restricted'),proof=N(PR),state=E('candidate','rejected','validated','active','disabled')))
}
schema={"$schema":"https://json-schema.org/draft/2020-12/schema","$id":"urn:livs:f15-f16-f18:design-supplement:0.1.0","title":"S10 limited core supplement envelopes, not executable product","$defs":defs,"oneOf":[O({"kind":{"const":k},"record":{"$ref":"#/$defs/"+k}},False) for k in defs]}
def dump(path,x,pretty=True):
 Path(path).write_text(json.dumps(x,ensure_ascii=False,indent=2 if pretty else None,separators=None if pretty else (',',':'))+'\n')
dump('supplement.schema.json',schema)
expected={'world-contract.schema.json':'a87c3b55caf084c3c4673dfc04279b43cf854605','f01-f02-supplement.schema.json':'c5a718f75d6f038a61ea9e2fefee249a3cca3af0','f03-f09-supplement.schema.json':'9a672f6dfe16d12ca3040606be083d894b1eb45e','f04-supplement.schema.json':'6448612ebf5e99bbbfdae0ccb4e8ba0ccee8364a','f05-f06-f10-supplement.schema.json':'1ad2cbd70adca6284fe98622a1f13e8d1d2ce105','f07-supplement.schema.json':'246370dbf221c2a109061965afd7e79996a075a8','f08-supplement.schema.json':'d2008d2acbb50268c9c5920e58ccb2b1b786f0dd','f11-f14-f17-supplement.schema.json':'d586245ed202de25594fdf4fbfd77b9672f93a50','f12-f13-supplement.schema.json':'9ad7aba6ae987c76cf01c4ff937f143cfe2d3679'}
registry=Registry();hashes={}
for n,h in expected.items():
 b=(Path('reference')/n).read_bytes();sha=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest();assert sha==h;hashes[n]=sha
 a=json.loads(b);registry=registry.with_resource(a['$id'],Resource.from_contents(a))
Draft202012Validator.check_schema(schema);validator=Draft202012Validator(schema,registry=registry)
ctx={"world_id":"world:test","branch_id":"branch:test","schema_version":"0.1.0"}
ref=lambda i:{"context":ctx,"id":i,"revision":"1"}
t=lambda i:{"world_time_us":str(i),"world_min":"0","tick_id":"1"}
pr={"contract":"fictional-fixture","record_id":"rule:test","version":"0.1.0","revision":"1"}
b={"context":ctx,"self":ref("record:test"),"as_of":t(30),"event":ref("event:test")}
# W101 Transfer exactly as original fields.
w=json.load(open('reference/world-contract.schema.json'))['$defs']['Transfer']
print('Transfer keys',w['required'])
transfer=dict(self=ref('transfer:a'),entity=ref('liv:a'),source_region='region:a',destination_region='region:b',old_epoch='1',next_epoch='2',status='committed',commit_seq='2')
records={
'DailyActivityOutcomeCore':dict(individual=ref('liv:a'),activity=pr,place=ref('place:a'),outcome=ref('outcome:a'),consumption=[pr],experience=pr,state='complete',remaining=None),
'LearningSessionCore':dict(learner=ref('liv:a'),teacher=ref('liv:b'),program=pr,start=t(2),end=t(10),state='completed',outcome=ref('outcome:a'),skill_effect=pr,knowledge_effect=pr),
'AssessmentQualificationCore':dict(learner=ref('liv:a'),criterion=pr,authority=ref('org:a'),result='pass',evidence=pr,recognition=ref('event:a'),rights=ref('right:a'),valid_from=t(10),valid_until=None),
'WorkResultCore':dict(assignment=ref('assignment:a'),worker=ref('liv:a'),contract=pr,start=t(2),end=t(10),state='complete',outcome=ref('outcome:a'),outputs=[pr],quality=pr,compensation=ref('receipt:a'),remaining=None),
'ServiceFulfillmentCore':dict(customer=ref('liv:a'),provider=ref('liv:b'),offer=pr,reservation=ref('reservation:a'),contract=pr,state='complete',actual_outcome=ref('outcome:a'),receipt=ref('receipt:a'),actual_payment=ref('receipt:b'),remaining=None),
'PublicServiceResponseCore':dict(request=ref('request:a'),agency=ref('org:a'),assigned_staff=[ref('liv:b')],dispatch=ref('event:a'),arrival=ref('event:b'),outcome=ref('outcome:a'),medical_recovery=pr,state='completed'),
'WorkRevisionCore':dict(work=ref('work:a'),prior=None,editor=ref('liv:a'),source_assets=[pr],licence='verified',artifact=pr,state='adopted'),
'WorkReleaseCore':dict(work_revision=ref('revision:a'),publisher=ref('liv:a'),licence='verified',public_scope=ref('scope:a'),state='released',release_event=ref('event:a'),channel=pr),
'EventParticipationCore':dict(event_id=ref('event:a'),actor=ref('liv:a'),role='performer',slot=ref('reservation:a'),state='participated',attendance_event=ref('event:b'),attendance_time=t(15)),
'EventOccurrenceCore':dict(plan=ref('plan:a'),venue=ref('place:a'),planned_start=t(4),planned_end=t(18),actual_start=t(5),actual_end=t(16),actual_outcomes=[ref('outcome:a')],participants=[ref('liv:a')],state='completed',remaining=None),
'CompetitionResultCore':dict(session=ref('session:a'),competitor=ref('liv:a'),rule_version=pr,rule_state='approved',outcomes=[ref('outcome:a')],score=2,unit='game_points',evidence=pr,verdict='confirmed',prior=None),
'DetailTransitionCore':dict(target=ref('liv:a'),region=ref('region:a'),from_mode='simplified',to_mode='detailed',source_state=pr,target_state=pr,effective_at=t(20),summary_cutoff=t(18),pending_refs=[pr],outcome=ref('outcome:a'),state='committed'),
'PopulationRepresentationCore':dict(region=ref('region:a'),species=pr,explicit_ids=[ref('liv:a'),ref('liv:b')],explicit_count='2',anonymous_count='8',total_count='10',source_ledger=pr),
'RegionalHandoffBundle':dict(transfer=transfer,state='committed',checkpoint=pr,commit_seq='2',receipt_refs=[ref('receipt:a')],lease=ref('lease:a'),remaining=pr),
'PlayerSessionCore':dict(player=ref('player:a'),individual=ref('liv:a'),lease=ref('lease:a'),join_at=t(1),leave_at=None,state='active',delegation=None,pending_decisions=[]),
'ScaleMeasurementCore':dict(build='a'*64,platform='linux',scenario=pr,hardware=pr,region_count='1',population='8',active_clients='1',trace=pr,kind='synthetic',status='limited',evidence=pr),
'ExtensionManifestCore':dict(extension=pr,dependencies=[pr],permission_scope=pr,licence='verified',proof=pr,state='active')}
def refs(x):
 if isinstance(x,dict):
  if 'context' in x:yield x['context']
  for v in x.values():yield from refs(v)
 elif isinstance(x,list):
  for v in x:yield from refs(v)
def us(x):return int(x['world_time_us'])
def semantics(k,r):
 if any(c!=r['context'] for c in refs(r)):return False
 now=us(r['as_of']);s=r.get('state')
 if k=='DailyActivityOutcomeCore':
  if s=='planned':return r['outcome'] is None and not r['consumption'] and r['experience'] is None
  if s=='complete':return r['outcome'] is not None and r['remaining'] is None
  if s=='partial':return r['outcome'] is not None and r['remaining'] is not None
 if k=='LearningSessionCore':
  if s in ('scheduled','absent'):return all(r[x] is None for x in ['start','end','outcome','skill_effect','knowledge_effect'])
  if s=='completed':return r['start'] is not None and r['end'] is not None and us(r['start'])<us(r['end'])<=now and r['outcome'] is not None
 if k=='AssessmentQualificationCore':
  if r['result']!='pass':return r['recognition'] is None and r['rights'] is None and r['valid_from'] is None and r['valid_until'] is None
  return r['evidence'] is not None and (r['rights'] is None or (r['recognition'] is not None and r['valid_from'] is not None and us(r['valid_from'])<=now and (r['valid_until'] is None or us(r['valid_from'])<us(r['valid_until']))))
 if k=='WorkResultCore':
  if us(r['start'])>now or (r['end'] is not None and not us(r['start'])<=us(r['end'])<=now):return False
  if s=='complete':return r['end'] is not None and r['remaining'] is None
  if s=='partial':return r['remaining'] is not None
 if k=='ServiceFulfillmentCore':
  if s in ('planned','allocated'):return r['actual_outcome'] is None and r['receipt'] is None
  if s=='complete':return r['actual_outcome'] is not None and r['receipt'] is not None and r['remaining'] is None
  if s=='provided_partial':return r['actual_outcome'] is not None and r['receipt'] is not None and r['remaining'] is not None
 if k=='PublicServiceResponseCore':
  if s=='requested':return not r['assigned_staff'] and all(r[x] is None for x in ['dispatch','arrival','outcome','medical_recovery'])
  if s=='completed':return bool(r['assigned_staff']) and all(r[x] is not None for x in ['dispatch','arrival','outcome'])
 if k=='WorkRevisionCore':return s!='adopted' or r['licence']=='verified' and r['artifact'] is not None
 if k=='WorkReleaseCore':return s!='released' or r['licence']=='verified' and r['release_event'] is not None
 if k=='EventParticipationCore':
  if s in ('invited','reserved'):return r['attendance_event'] is None and r['attendance_time'] is None
  if s in ('checked_in','participated','left'):return r['attendance_event'] is not None and r['attendance_time'] is not None and us(r['attendance_time'])<=now
 if k=='EventOccurrenceCore':
  if us(r['planned_start'])>=us(r['planned_end']):return False
  if s=='planned':return r['actual_start'] is None and r['actual_end'] is None and not r['actual_outcomes'] and not r['participants']
  if s=='completed':return r['actual_start'] is not None and r['actual_end'] is not None and us(r['actual_start'])<=us(r['actual_end'])<=now and bool(r['actual_outcomes']) and r['remaining'] is None
  if s=='partial':return r['actual_start'] is not None and bool(r['actual_outcomes']) and r['remaining'] is not None
 if k=='CompetitionResultCore':
  if r['verdict'] in ('confirmed','revised'):return r['rule_state']=='approved' and bool(r['outcomes']) and r['score'] is not None and r['evidence'] is not None
 if k=='DetailTransitionCore':
  if us(r['summary_cutoff'])>us(r['effective_at']) or us(r['effective_at'])>now:return False
  if s=='committed':return r['target_state'] is not None and r['outcome'] is not None and r['from_mode']!=r['to_mode']
  if s=='candidate':return r['outcome'] is None
 if k=='PopulationRepresentationCore':
  ids=[q['id'] for q in r['explicit_ids']];return len(ids)==len(set(ids))==int(r['explicit_count']) and int(r['total_count'])==int(r['explicit_count'])+int(r['anonymous_count'])
 if k=='RegionalHandoffBundle':
  x=r['transfer'];return int(x['next_epoch'])==int(x['old_epoch'])+1 and x['status']==s
 if k=='PlayerSessionCore':
  if us(r['join_at'])>now:return False
  if s=='active':return r['lease'] is not None and r['leave_at'] is None
  if s=='disconnected':return r['leave_at'] is not None and us(r['join_at'])<=us(r['leave_at'])<=now
 if k=='ScaleMeasurementCore':return r['status']!='pass' or r['kind']=='product' and r['evidence'] is not None
 if k=='ExtensionManifestCore':return s not in ('active','validated') or r['licence']=='verified' and r['permission_scope'] is not None and r['proof'] is not None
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
 ('DailyActivityOutcomeCore',{'state':'planned'}),('LearningSessionCore',{'state':'absent'}),
 ('AssessmentQualificationCore',{'result':'fail'}),('WorkResultCore',{'remaining':pr}),
 ('ServiceFulfillmentCore',{'state':'allocated'}),('PublicServiceResponseCore',{'assigned_staff':[]}),
 ('WorkRevisionCore',{'licence':'unknown'}),('WorkReleaseCore',{'release_event':None}),
 ('EventParticipationCore',{'state':'reserved'}),('EventOccurrenceCore',{'actual_end':None}),
 ('EventOccurrenceCore',{'state':'planned'}),('CompetitionResultCore',{'rule_state':'candidate'}),
 ('DetailTransitionCore',{'outcome':None}),('PopulationRepresentationCore',{'total_count':'11'}),
 ('PopulationRepresentationCore',{'explicit_ids':[ref('liv:a'),ref('liv:a')]}),
 ('RegionalHandoffBundle',{'transfer':transfer|{'next_epoch':'1'}}),
 ('PlayerSessionCore',{'lease':None}),('ScaleMeasurementCore',{'status':'pass'}),
 ('ExtensionManifestCore',{'permission_scope':None})]:
 test(k,copy.deepcopy(b|records[k]|delta),'semantics',False,k+' negative '+next(iter(delta)))
for k,delta in [
 ('DailyActivityOutcomeCore',{'state':'partial','remaining':pr}),
 ('LearningSessionCore',{'state':'absent','start':None,'end':None,'outcome':None,'skill_effect':None,'knowledge_effect':None}),
 ('ServiceFulfillmentCore',{'state':'provided_partial','remaining':pr}),
 ('WorkRevisionCore',{'state':'draft','licence':'unknown','artifact':None}),
 ('EventOccurrenceCore',{'state':'partial','remaining':pr}),
 ('PopulationRepresentationCore',{'explicit_ids':[ref('liv:a')],'explicit_count':'1','anonymous_count':'9'}),
 ('PlayerSessionCore',{'state':'disconnected','leave_at':t(20),'lease':None})]:
 test(k,copy.deepcopy(b|records[k]|delta),'semantics',True,k+' alternate '+next(iter(delta)))
req=list(csv.DictReader(open('requirements.tsv'),delimiter='\t'));cases=list(csv.DictReader(open('acceptance-cases.tsv'),delimiter='\t'))
assert len(req)==74 and len(cases)==148
assert len({r['要求ID'] for r in req})==74 and len({x['ケースID'] for x in cases})==148
assert {r['要求ID'] for r in req}=={c['要求ID'] for c in cases} and all(c['状態']=='未実施' for c in cases)
Path('fixtures').mkdir(exist_ok=True)
for k in defs:dump('fixtures/'+k+'.json',[x for x in fixtures if x['input']['kind']==k],False)
out=dict(source_blob_hashes=hashes,requirements=len(req),future_cases=len(cases),integration_future_cases=12,product_tests_run=0,core_types=len(defs),by_stage=dict(Counter(r['stage'] for r in results)),matches=sum(r['match'] for r in results),total=len(results),scope='artificial shapes and single-record local semantics, not real life/service/creation/audio/sports, cross-record permissions or distributed authority, load, measured FPS or Windows product testing',results=results)
dump('verification.json',out);print({k:v for k,v in out.items() if k!='results'});assert all(r['match'] for r in results)
