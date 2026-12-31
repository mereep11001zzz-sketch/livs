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
Q={"type":"number","minimum":0,"maximum":1}
L=R('LiveRef');T=R('TimeRef');PR=R('PayloadRef');H=R('Hash')
base={"context":R('WorldContext'),"self":L,"as_of":T,"event":L}
def O(props,common=True):
 p={**(base if common else {}),**props};return {"type":"object","properties":p,"required":list(p),"additionalProperties":False}
check=E('allowed','blocked','unknown','not_applicable')
defs={
'FacilitySpaceCore':O(dict(facility=L,parent=N(L),kind=E('level','room','zone','outdoor','service_cavity'),geometry=PR,area_m2=N(P),volume_m3=N(P),purpose=PR)),
'PhysicalPortalCore':O(dict(endpoint_A=L,endpoint_B=L,opening=PR,clearance=PR,state=E('open','closed','limited','unavailable','unknown'))),
'FacilityUseAssessmentCore':O(dict(actor=N(L),target=L,purpose=PR,physical=check,rights=check,reservation=check,supply=check,condition=check,result=E('eligible','partial','blocked','unknown'),basis=PR)),
'ConstructionProgressCore':O(dict(plan=L,method=E('self','partial','delegated'),state=E('pending','working','partial','complete','interrupted'),actual_components=A(L),consumption=A(PR),outcome=N(L),remaining=N(PR))),
'SpaceEnvironmentCore':O(dict(space=L,environment_basis=PR,facility_basis=PR,temperature_K=N(P),humidity=N(Q),illuminance_lx=N(P),data_status=E('observed','computed','estimated','unknown'))),
'RelationshipLink':O(dict(person_A=L,person_B=L,kind=E('biological_parent','adoptive_parent','family','social','partner','other'),valid_from=T,valid_until=N(T),status=E('active','ended','proposed'),rule_ref=PR)),
'ConsentDecision':O(dict(person=L,counterparty=N(L),purpose=PR,scope=PR,state=E('granted','declined','revoked','unknown'),effective_from=T,effective_until=N(T),previous=N(L))),
'PolicyImplementation':O(dict(decision=L,area=L,start=T,end=N(T),state=E('planned','partial','implemented','delayed','cancelled'),actual_service_refs=A(L),budget_receipts=A(L),resource_refs=A(L),outcome=N(L))),
'CompensationCase':O(dict(affected=L,scheme=L,loss_event=L,eligibility=N(L),actual_paid_receipts=A(L),remaining_obligation=N(PR),state=E('proposed','approved','partial','settled','rejected'))),
'FictionalRestriction':O(dict(case=L,individual=L,kind=E('abstract_wanted','custody','game_penalty'),status=E('pending','active','ended','revoked'),start=T,end=N(T),authority=PR,release_event=N(L),recovery=N(L))),
'UIProjection':O(dict(viewer=L,subject=L,source=PR,kind=E('world_read','action'),state=E('candidate','preview','pending','confirmed','rejected','interrupted','unknown'),access=E('allowed','denied','unknown'),receipt=N(L),permitted_fields=A(S))),
'RenderProjection':O(dict(snapshot=L,entity=L,asset=PR,physics=PR,quality=PR,lod=E('aggregate','simplified','detailed'),presentation_only={"const":True})),
'AssetImportManifest':O(dict(design=PR,source_hash=H,output_hash=N(H),source_format=E('blend','gltf','glb','other'),licence=E('verified','unknown','restricted'),reference_style=PR,metres_per_unit={"type":"number","exclusiveMinimum":0},frame_mapping=PR,physical_mapping=N(PR),state=E('draft','imported','validated','rejected'))),
'VoiceRenderManifest':O(dict(utterance=L,reception=L,recipient=L,access=E('allowed','denied','unknown'),fragment=N(PR),locale=S,voice_profile=N(PR),state=E('silent','pending','voice_ready','temporary_text','failed'),audio=N(PR),subtitle=N(PR))),
'RuntimeMeasurement':O(dict(build=H,hardware=PR,settings=PR,snapshot=L,trace=PR,kind=E('synthetic','product'),platform=E('windows','linux','other'),result=E('unverified','limited_pass','pass','fail'),observed_fps=N(P),target_fps={"type":"number","exclusiveMinimum":0},proof=N(PR)))
}
schema={"$schema":"https://json-schema.org/draft/2020-12/schema","$id":"urn:livs:f11-f14-f17:design-supplement:0.1.0","title":"S08 limited core supplement envelopes, not executable product","$defs":defs,"oneOf":[O({"kind":{"const":k},"record":{"$ref":"#/$defs/"+k}},False) for k in defs]}
def dump(path,x,pretty=True):
 Path(path).write_text(json.dumps(x,ensure_ascii=False,indent=2 if pretty else None,separators=None if pretty else (',',':'))+'\n')
dump('supplement.schema.json',schema)
expected={'world-contract.schema.json':'a87c3b55caf084c3c4673dfc04279b43cf854605','f01-f02-supplement.schema.json':'c5a718f75d6f038a61ea9e2fefee249a3cca3af0','f03-f09-supplement.schema.json':'9a672f6dfe16d12ca3040606be083d894b1eb45e','f04-supplement.schema.json':'6448612ebf5e99bbbfdae0ccb4e8ba0ccee8364a','f05-f06-f10-supplement.schema.json':'1ad2cbd70adca6284fe98622a1f13e8d1d2ce105','f07-supplement.schema.json':'246370dbf221c2a109061965afd7e79996a075a8','f08-supplement.schema.json':'d2008d2acbb50268c9c5920e58ccb2b1b786f0dd'}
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
records={
'FacilitySpaceCore':dict(facility=ref('facility:a'),parent=ref('space:floor'),kind='room',geometry=pr,area_m2=10,volume_m3=None,purpose=pr),
'PhysicalPortalCore':dict(endpoint_A=ref('space:a'),endpoint_B=ref('space:b'),opening=pr,clearance=pr,state='open'),
'FacilityUseAssessmentCore':dict(actor=ref('liv:a'),target=ref('space:a'),purpose=pr,physical='allowed',rights='allowed',reservation='allowed',supply='not_applicable',condition='allowed',result='eligible',basis=pr),
'ConstructionProgressCore':dict(plan=ref('plan:a'),method='partial',state='partial',actual_components=[ref('object:a')],consumption=[pr],outcome=ref('outcome:a'),remaining=pr),
'SpaceEnvironmentCore':dict(space=ref('space:a'),environment_basis=pr,facility_basis=pr,temperature_K=293,humidity=None,illuminance_lx=100,data_status='computed'),
'RelationshipLink':dict(person_A=ref('liv:a'),person_B=ref('liv:b'),kind='biological_parent',valid_from=t(5),valid_until=None,status='active',rule_ref=pr),
'ConsentDecision':dict(person=ref('liv:a'),counterparty=ref('liv:b'),purpose=pr,scope=pr,state='granted',effective_from=t(5),effective_until=None,previous=None),
'PolicyImplementation':dict(decision=ref('decision:a'),area=ref('region:a'),start=t(1),end=None,state='partial',actual_service_refs=[ref('service:a')],budget_receipts=[ref('receipt:a')],resource_refs=[ref('stock:a')],outcome=ref('outcome:a')),
'CompensationCase':dict(affected=ref('liv:a'),scheme=ref('scheme:a'),loss_event=ref('event:loss'),eligibility=ref('decision:a'),actual_paid_receipts=[ref('receipt:a')],remaining_obligation=pr,state='partial'),
'FictionalRestriction':dict(case=ref('case:a'),individual=ref('liv:a'),kind='game_penalty',status='ended',start=t(1),end=t(10),authority=pr,release_event=ref('event:release'),recovery=ref('event:recovery')),
'UIProjection':dict(viewer=ref('player:a'),subject=ref('object:a'),source=pr,kind='action',state='confirmed',access='allowed',receipt=ref('receipt:a'),permitted_fields=['status']),
'RenderProjection':dict(snapshot=ref('snapshot:a'),entity=ref('liv:a'),asset=pr,physics=pr,quality=pr,lod='detailed',presentation_only=True),
'AssetImportManifest':dict(design=pr,source_hash='a'*64,output_hash='b'*64,source_format='blend',licence='verified',reference_style=pr,metres_per_unit=1,frame_mapping=pr,physical_mapping=pr,state='validated'),
'VoiceRenderManifest':dict(utterance=ref('utterance:a'),reception=ref('reception:a'),recipient=ref('player:a'),access='allowed',fragment=pr,locale='ja',voice_profile=pr,state='voice_ready',audio=pr,subtitle=pr),
'RuntimeMeasurement':dict(build='c'*64,hardware=pr,settings=pr,snapshot=ref('snapshot:a'),trace=pr,kind='synthetic',platform='linux',result='limited_pass',observed_fps=None,target_fps=120,proof=pr)}
def refs(x):
 if isinstance(x,dict):
  if 'context' in x:yield x['context']
  for v in x.values():yield from refs(v)
 elif isinstance(x,list):
  for v in x:yield from refs(v)
def us(x):return int(x['world_time_us'])
def same(a,b):return a['context']==b['context'] and a['id']==b['id']
def interval(a,z):return z is None or us(a)<us(z)
def semantics(k,r):
 if any(c!=r['context'] for c in refs(r)):return False
 now=us(r['as_of'])
 if k=='FacilitySpaceCore':return r['parent'] is None or not same(r['self'],r['parent'])
 if k=='PhysicalPortalCore':return not same(r['endpoint_A'],r['endpoint_B'])
 if k=='FacilityUseAssessmentCore':
  state=[r[i] for i in ['physical','rights','reservation','supply','condition']]
  return r['result']!='eligible' or all(x in ('allowed','not_applicable') for x in state)
 if k=='ConstructionProgressCore':
  if r['state']=='partial':return r['outcome'] is not None and bool(r['actual_components']) and r['remaining'] is not None
  if r['state']=='complete':return r['outcome'] is not None and bool(r['actual_components']) and r['remaining'] is None
  if r['state']=='pending':return not r['actual_components'] and not r['consumption'] and r['outcome'] is None
  return True
 if k=='SpaceEnvironmentCore':return r['data_status']!='unknown' or all(r[f] is None for f in ['temperature_K','humidity','illuminance_lx'])
 if k=='RelationshipLink':
  return not same(r['person_A'],r['person_B']) and interval(r['valid_from'],r['valid_until']) and (r['status']!='active' or us(r['valid_from'])<=now and (r['valid_until'] is None or now<us(r['valid_until'])))
 if k=='ConsentDecision':return interval(r['effective_from'],r['effective_until']) and us(r['effective_from'])<=now
 if k=='PolicyImplementation':
  if not interval(r['start'],r['end']):return False
  return r['state'] not in ('partial','implemented') or (us(r['start'])<=now and bool(r['actual_service_refs']) and r['outcome'] is not None)
 if k=='CompensationCase':
  if r['state'] in ('proposed','rejected'):return not r['actual_paid_receipts']
  if r['state']=='approved':return r['eligibility'] is not None and not r['actual_paid_receipts']
  if r['state']=='partial':return r['eligibility'] is not None and bool(r['actual_paid_receipts']) and r['remaining_obligation'] is not None
  return r['eligibility'] is not None and r['remaining_obligation'] is None and bool(r['actual_paid_receipts'])
 if k=='FictionalRestriction':
  return interval(r['start'],r['end']) and (r['status'] not in ('ended','revoked') or r['release_event'] is not None)
 if k=='UIProjection':
  if r['access']!='allowed':return not r['permitted_fields'] and r['receipt'] is None and r['state']=='unknown'
  if r['kind']=='action' and r['state']=='confirmed':return r['receipt'] is not None
  if r['state'] in ('preview','candidate'):return r['receipt'] is None
  return True
 if k=='AssetImportManifest':
  if r['state']=='validated':return r['licence']=='verified' and r['output_hash'] is not None and r['physical_mapping'] is not None
  return True
 if k=='VoiceRenderManifest':
  if r['access']!='allowed':return r['state']=='silent' and all(r[x] is None for x in ['fragment','voice_profile','audio','subtitle'])
  if r['state']=='voice_ready':return all(r[x] is not None for x in ['fragment','voice_profile','audio'])
  if r['state']=='temporary_text':return r['fragment'] is not None and r['subtitle'] is not None and r['audio'] is None
  return r['audio'] is None
 if k=='RuntimeMeasurement':
  if r['result']=='pass':return r['kind']=='product' and r['observed_fps'] is not None and r['proof'] is not None
  return True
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
 ('FacilitySpaceCore',{'parent':b['self']}),('PhysicalPortalCore',{'endpoint_B':ref('space:a')}),
 ('FacilityUseAssessmentCore',{'rights':'blocked'}),('FacilityUseAssessmentCore',{'supply':'unknown'}),
 ('ConstructionProgressCore',{'remaining':None}),('SpaceEnvironmentCore',{'data_status':'unknown'}),
 ('RelationshipLink',{'person_B':ref('liv:a')}),('ConsentDecision',{'effective_until':t(1)}),
 ('PolicyImplementation',{'actual_service_refs':[]}),('CompensationCase',{'state':'approved'}),
 ('CompensationCase',{'remaining_obligation':None}),('FictionalRestriction',{'release_event':None}),
 ('UIProjection',{'access':'denied'}),('UIProjection',{'receipt':None}),('RenderProjection',{'presentation_only':False}),
 ('AssetImportManifest',{'licence':'unknown'}),('VoiceRenderManifest',{'access':'denied'}),
 ('VoiceRenderManifest',{'audio':None}),('RuntimeMeasurement',{'result':'pass'})]:
 test(k,copy.deepcopy(b|records[k]|delta),'semantics',False,k+' negative '+next(iter(delta)))
for k,delta in [
 ('FacilityUseAssessmentCore',{'physical':'blocked','result':'blocked'}),
 ('ConstructionProgressCore',{'state':'complete','remaining':None}),
 ('ConsentDecision',{'state':'revoked','previous':ref('consent:a')}),
 ('CompensationCase',{'state':'settled','remaining_obligation':None}),
 ('UIProjection',{'state':'preview','receipt':None}),('RenderProjection',{'lod':'aggregate'}),
 ('AssetImportManifest',{'state':'draft','licence':'unknown','output_hash':None,'physical_mapping':None}),
 ('VoiceRenderManifest',{'state':'temporary_text','audio':None})]:
 test(k,copy.deepcopy(b|records[k]|delta),'semantics',True,k+' alternate '+next(iter(delta)))
req=list(csv.DictReader(open('requirements.tsv'),delimiter='\t'));cases=list(csv.DictReader(open('acceptance-cases.tsv'),delimiter='\t'))
assert len(req)==68 and len(cases)==136
assert len({r['要求ID'] for r in req})==68 and len({x['ケースID'] for x in cases})==136
assert {r['要求ID'] for r in req}=={c['要求ID'] for c in cases} and all(c['状態']=='未実施' for c in cases)
Path('fixtures').mkdir(exist_ok=True)
for k in defs:dump('fixtures/'+k+'.json',[x for x in fixtures if x['input']['kind']==k],False)
out=dict(source_blob_hashes=hashes,requirements=len(req),future_cases=len(cases),integration_future_cases=12,product_tests_run=0,core_types=len(defs),by_stage=dict(Counter(r['stage'] for r in results)),matches=sum(r['match'] for r in results),total=len(results),scope='artificial shapes and single-record local semantics only; not physical building, society, law, permission resolution, actual input/render/audio/Win/FPS or cross-record tests',results=results)
dump('verification.json',out);print({k:v for k,v in out.items() if k!='results'});assert all(r['match'] for r in results)
