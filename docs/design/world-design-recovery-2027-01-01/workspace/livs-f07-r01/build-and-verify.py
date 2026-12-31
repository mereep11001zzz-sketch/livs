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
P={"type":"number","minimum":0,"maximum":1}
L=R('LiveRef');T=R('TimeRef');PR=R('PayloadRef')
base={"context":R('WorldContext'),"self":L,"as_of":T,"event":L}
def O(props,common=True):
 p={**(base if common else {}),**props};return {"type":"object","properties":p,"required":list(p),"additionalProperties":False}
defs={
"ObservationCore":O({"observer":L,"modality":E('sight','hearing','touch','smell','taste','instrument'),"observed_at":T,"target":N(L),"basis":PR,"result":E('none','partial','available','unknown'),"content":N(PR),"confidence":N(P)}),
"BeliefCore":O({"observer":L,"subject":N(L),"evidence":A(R('KnowledgeRef')),"status":E('unknown','tentative','believed','disputed','corrected','forgotten'),"confidence":N(P),"previous":N(L)}),
"MemoryCore":O({"owner":L,"formed_at":T,"knowledge":A(R('KnowledgeRef')),"state":E('retained','summarized','forgotten','uncertain'),"basis":PR}),
"UtteranceCore":O({"speaker":L,"channel":E('liv_voice','device_voice','player_mic'),"language":S,"content":PR,"voice_profile":N(PR),"origin":N(L),"spoken_at":T,"consent":N(L)}),
"ReceptionCore":O({"listener":L,"utterance":L,"received_at":N(T),"access":E('allowed','denied','unknown'),"perception":E('none','partial','available','unknown'),"fragment":N(PR),"understanding":E('none','partial','understood','unknown'),"observation":N(PR)}),
"LanguageAbilityCore":O({"individual":L,"language":S,"listening":N(P),"speaking":N(P),"reading":N(P),"writing":N(P),"experience_ref":PR}),
"VoiceProfileCore":O({"individual":L,"voice_asset":PR,"style_rule":PR,"body":L,"provenance":E('original_synthetic','authorized_asset','candidate')}),
"InformationPublicationCore":O({"publisher":L,"content":PR,"medium":E('speech','text','image','video','document','other'),"scope":L,"published_at":T,"correction_of":N(L)}),
"InformationDeliveryCore":O({"publication":L,"recipient":L,"sent_at":T,"received_at":N(T),"viewed_at":N(T),"state":E('pending','failed','received','viewed'),"received_content":N(PR)}),
"PresentationCore":O({"player":L,"utterance":L,"reception":L,"fragment":N(PR),"access":E('allowed','denied','unknown'),"locale":S,"status":E('silent','pending','voice_ready','temporary_text','failed'),"audio":N(PR),"subtitle":N(PR),"voice_profile":N(PR)}),
"PlayerVoiceConsentCore":O({"player":L,"purpose":E('translation','recording','publication'),"state":E('granted','withdrawn','unknown'),"effective_at":T,"scope":L}),
"GameIdentificationCore":O({"observer":L,"fictional_subject":N(L),"scope":N(L),"authorized":{"type":"boolean"},"state":E('unconfirmed','analyzing','confirmed'),"marker":E('none','pending','red'),"fictional_result":N(PR),"request_event":N(L)})
}
schema={"$schema":"https://json-schema.org/draft/2020-12/schema","$id":"urn:livs:f07:design-supplement:0.1.0","title":"F07 limited supplement envelopes, not product implementation","$defs":defs,"oneOf":[O({"kind":{"const":k},"record":{"$ref":"#/$defs/"+k}},False) for k in defs]}
def dump(path,x,pretty=True):
 Path(path).write_text(json.dumps(x,ensure_ascii=False,indent=2 if pretty else None,separators=None if pretty else (',',':'))+'\n')
dump('supplement.schema.json',schema)
expected={'world-contract.schema.json':'a87c3b55caf084c3c4673dfc04279b43cf854605','f01-f02-supplement.schema.json':'c5a718f75d6f038a61ea9e2fefee249a3cca3af0','f03-f09-supplement.schema.json':'9a672f6dfe16d12ca3040606be083d894b1eb45e','f04-supplement.schema.json':'6448612ebf5e99bbbfdae0ccb4e8ba0ccee8364a','f05-f06-f10-supplement.schema.json':'1ad2cbd70adca6284fe98622a1f13e8d1d2ce105'}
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
kn=dict(observer=ref("liv:a"),observation_ref=pr,belief_ref=pr,source_fact=None,observed_at=t(5),received_at=t(10),confidence=.5)
records={
"ObservationCore":dict(observer=ref('liv:a'),modality='hearing',observed_at=t(5),target=None,basis=pr,result='partial',content=pr,confidence=.5),
"BeliefCore":dict(observer=ref('liv:a'),subject=None,evidence=[kn],status='tentative',confidence=.5,previous=None),
"MemoryCore":dict(owner=ref('liv:a'),formed_at=t(15),knowledge=[kn],state='retained',basis=pr),
"UtteranceCore":dict(speaker=ref('liv:a'),channel='liv_voice',language='livs-local',content=pr,voice_profile=pr,origin=ref('place:a'),spoken_at=t(5),consent=None),
"ReceptionCore":dict(listener=ref('liv:b'),utterance=ref('utterance:a'),received_at=t(10),access='allowed',perception='partial',fragment=pr,understanding='partial',observation=pr),
"LanguageAbilityCore":dict(individual=ref('liv:a'),language='livs-local',listening=.5,speaking=.3,reading=None,writing=None,experience_ref=pr),
"VoiceProfileCore":dict(individual=ref('liv:a'),voice_asset=pr,style_rule=pr,body=ref('body:a'),provenance='original_synthetic'),
"InformationPublicationCore":dict(publisher=ref('liv:a'),content=pr,medium='text',scope=ref('scope:a'),published_at=t(5),correction_of=None),
"InformationDeliveryCore":dict(publication=ref('publication:a'),recipient=ref('liv:b'),sent_at=t(5),received_at=t(10),viewed_at=t(15),state='viewed',received_content=pr),
"PresentationCore":dict(player=ref('player:a'),utterance=ref('utterance:a'),reception=ref('record:a'),fragment=pr,access='allowed',locale='ja',status='voice_ready',audio=pr,subtitle=pr,voice_profile=pr),
"PlayerVoiceConsentCore":dict(player=ref('player:a'),purpose='translation',state='granted',effective_at=t(5),scope=ref('scope:a')),
"GameIdentificationCore":dict(observer=ref('liv:a'),fictional_subject=ref('liv:b'),scope=ref('scope:a'),authorized=True,state='confirmed',marker='red',fictional_result=pr,request_event=None)}
def refs(x):
 if isinstance(x,dict):
  if {'context','id','revision'}<=x.keys():yield x['context']
  for v in x.values():yield from refs(v)
 elif isinstance(x,list):
  for v in x:yield from refs(v)
def us(x):return int(x['world_time_us'])
def same(a,b):return a['context']==b['context'] and a['id']==b['id']
def knowledge_ok(k,owner,cutoff):
 return same(k['observer'],owner) and us(k['observed_at'])<=cutoff and (k['received_at'] is None or us(k['observed_at'])<=us(k['received_at'])<=cutoff)
def semantics(k,r):
 if any(c!=r['context'] for c in refs(r)):return False
 now=us(r['as_of'])
 if k=='ObservationCore':
  return us(r['observed_at'])<=now and (r['content'] is not None)==(r['result'] in ('partial','available'))
 if k=='BeliefCore':
  return all(knowledge_ok(x,r['observer'],now) for x in r['evidence']) and (r['status']=='unknown' or bool(r['evidence']))
 if k=='MemoryCore':
  return us(r['formed_at'])<=now and all(knowledge_ok(x,r['owner'],us(r['formed_at'])) for x in r['knowledge'])
 if k=='UtteranceCore':
  return us(r['spoken_at'])<=now and ((r['consent'] is not None)==(r['channel']=='player_mic'))
 if k=='ReceptionCore':
  audible=r['perception'] in ('partial','available')
  if r['access']!='allowed' and audible:return False
  if audible:return r['fragment'] is not None and r['received_at'] is not None and us(r['received_at'])<=now and r['observation'] is not None
  return r['fragment'] is None and r['understanding'] in ('none','unknown')
 if k=='InformationPublicationCore':return us(r['published_at'])<=now
 if k=='InformationDeliveryCore':
  rec=r['received_at'];view=r['viewed_at'];s=r['state']
  if us(r['sent_at'])>now:return False
  if s in ('pending','failed'):return rec is None and view is None and r['received_content'] is None
  if rec is None or not us(r['sent_at'])<=us(rec)<=now or r['received_content'] is None:return False
  return (view is None and s=='received') or (view is not None and us(rec)<=us(view)<=now and s=='viewed')
 if k=='PresentationCore':
  if r['access']!='allowed':return r['status']=='silent' and all(r[f] is None for f in ['fragment','audio','subtitle','voice_profile'])
  if r['status']=='voice_ready':return all(r[f] is not None for f in ['fragment','audio','voice_profile'])
  if r['status']=='temporary_text':return r['fragment'] is not None and r['subtitle'] is not None and r['audio'] is None
  return r['audio'] is None
 if k=='PlayerVoiceConsentCore':return us(r['effective_at'])<=now
 if k=='GameIdentificationCore':
  if not r['authorized']:return r['marker']=='none' and r['fictional_result'] is None and r['request_event'] is None
  if r['marker']=='red':return r['state']=='confirmed' and r['fictional_result'] is not None and r['fictional_subject'] is not None and r['scope'] is not None
  return r['state']!='confirmed' or r['fictional_result'] is not None
 return True
fixtures=[];results=[]
def test(k,r,stage,want,label):
 inp={'kind':k,'record':r};got=validator.is_valid(inp) and (stage=='shape' or semantics(k,r))
 fixtures.append(dict(name=label,stage=stage,expected=want,input=inp))
 results.append(dict(name=label,stage=stage,expected=want,actual=got,match=got==want))
for k,x in records.items():
 r=copy.deepcopy(b|x);test(k,r,'shape',True,k+' nominal')
 bad=copy.deepcopy(r);del bad['event'];test(k,bad,'shape',False,k+' missing event')
 bad=copy.deepcopy(r);bad['undeclared']=1;test(k,bad,'shape',False,k+' extra field')
 test(k,r,'semantics',True,k+' local contract')
 bad=copy.deepcopy(r);bad['self']['context']={**bad['self']['context'],'branch_id':'branch:other'};test(k,bad,'semantics',False,k+' cross branch')
for k,delta in [
 ('ObservationCore',{'result':'none'}),('ObservationCore',{'observed_at':t(31)}),
 ('BeliefCore',{'evidence':[]}),('MemoryCore',{'formed_at':t(4)}),
 ('UtteranceCore',{'channel':'player_mic'}),('ReceptionCore',{'access':'denied'}),
 ('ReceptionCore',{'perception':'none'}),('InformationDeliveryCore',{'viewed_at':t(2)}),
 ('InformationDeliveryCore',{'state':'pending'}),('PresentationCore',{'access':'denied'}),
 ('PresentationCore',{'audio':None}),('PlayerVoiceConsentCore',{'effective_at':t(31)}),
 ('GameIdentificationCore',{'authorized':False}),('GameIdentificationCore',{'state':'unconfirmed'})]:
 test(k,copy.deepcopy(b|records[k]|delta),'semantics',False,k+' negative '+str(next(iter(delta))))
for k,delta in [
 ('ObservationCore',{'result':'none','content':None,'confidence':None}),('ReceptionCore',{'access':'denied','perception':'none','fragment':None,'understanding':'none','observation':None,'received_at':None}),
 ('PresentationCore',{'status':'temporary_text','audio':None}),('PresentationCore',{'access':'denied','status':'silent','audio':None,'fragment':None,'subtitle':None,'voice_profile':None}),
 ('GameIdentificationCore',{'authorized':False,'state':'unconfirmed','marker':'none','fictional_result':None,'fictional_subject':None,'scope':None})]:
 test(k,copy.deepcopy(b|records[k]|delta),'semantics',True,k+' alternate '+str(next(iter(delta))))
req=list(csv.DictReader(open('requirements.tsv'),delimiter='\t'));cases=list(csv.DictReader(open('acceptance-cases.tsv'),delimiter='\t'))
assert len(req)==26 and len(cases)==56
assert len({r['要求ID'] for r in req})==26 and len({c['ケースID'] for c in cases})==56
assert {r['要求ID'] for r in req}=={c['要求ID'] for c in cases} and all(c['状態']=='未実施' for c in cases)
dump('design-fixtures.json',fixtures,False)
out=dict(source_blob_hashes=hashes,requirements=len(req),future_cases=len(cases),integration_future_cases=10,product_tests_run=0,core_types=len(defs),by_stage=dict(Counter(r['stage'] for r in results)),matches=sum(r['match'] for r in results),total=len(results),scope='artificial schema shapes and single-record local semantics; no actual audio, speech, cognition, permissions resolution, cross-record delivery, rendering, or product test',results=results)
dump('verification.json',out);print({k:v for k,v in out.items() if k!='results'});assert all(r['match'] for r in results)
