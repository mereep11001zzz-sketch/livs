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
L=R('LiveRef');T=R('TimeRef');PR=R('PayloadRef');C=R('Counter')
base={"context":R('WorldContext'),"self":L,"as_of":T,"event":L}
def O(props,common=True):
 p={**(base if common else {}),**props};return {"type":"object","properties":p,"required":list(p),"additionalProperties":False}
check=E('allowed','blocked','unknown','not_applicable')
unit=E('item','kg','L','m','m3','J','kWh')
defs={
'ProductDesignVersionCore':O(dict(design=PR,prior=N(PR),purpose=PR,shape=PR,material=PR,function=PR,provenance=PR,licence=E('verified','unknown','restricted'),status=E('candidate','approved','retired'))),
'MaterialRequirementCore':O(dict(design=PR,material=PR,quantity=P,unit=unit,kind=E('required','substitute'),basis=PR,state=E('estimate','confirmed_need'))),
'CompatibilityAssessmentCore':O(dict(host=L,part=L,basis=PR,dimensions=check,interface=check,function=check,condition=check,permission=check,result=E('eligible','blocked','unknown'))),
'WorkProgressCore':O(dict(order=L,stage=PR,outcome=N(L),actual_inputs=A(PR),actual_outputs=A(L),loss_refs=A(PR),committed_qty=P,remaining_qty=P,unit=unit,state=E('pending','working','partial','complete','interrupted'))),
'ProductBirthCore':O(dict(product=L,design=PR,origin_inputs=A(PR),outcome=L,quantity={"type":"number","exclusiveMinimum":0},scope=E('individual','lot'),unit=unit,condition=PR)),
'QualityAssessmentCore':O(dict(subject=L,design=PR,criterion=PR,aspect=E('appearance','dimension','fit','function','durability','use','other'),evidence=N(PR),verdict=E('unknown','limited','pass','fail'))),
'RepairRecordCore':O(dict(target=L,before=PR,after=N(PR),outcome=N(L),removed=A(L),installed=A(L),consumed=A(PR),state=E('pending','partial','complete','failed','interrupted'),remaining=N(PR))),
'VehicleStateCore':O(dict(vehicle=L,model=PR,parts=A(L),position=PR,condition=PR,energy=PR,state=E('ready','stored','operating','maintenance','unavailable','retired'),odometer_m=N(P))),
'OccupancyCore':O(dict(vehicle=L,occupant=L,role=E('driver','passenger','cargo','crew'),position=N(PR),allocation=N(L),state=E('proposed','boarded','in_transit','alighted'),board_event=N(L),alight_event=N(L))),
'TripProgressCore':O(dict(actor=L,journey=L,vehicle=N(L),departed=N(T),arrived=N(T),location=PR,distance_m=P,elapsed_world_us=C,state=E('proposed','in_progress','partial','arrived','interrupted','cancelled'),outcomes=A(L),remaining=N(PR))),
'ServiceRunCore':O(dict(operator=L,route=PR,timetable=PR,vehicle=N(L),crew_allocations=A(L),forecast_arrival=N(T),actual_arrival=N(T),dispatch=N(L),actual_result=N(L),state=E('planned','held','dispatched','in_service','partial','complete','interrupted','cancelled'))),
'EnergyTransferCore':O(dict(vehicle=L,source=L,port=PR,unit=unit,quantity=P,allocation=N(L),receipt=N(L),actual_delivery=P,state=E('held','partial','delivered','interrupted'))),
'MobilityCompatibilityCore':O(dict(vehicle=L,candidate_part=L,basis=PR,dimensions=check,interface=check,function=check,condition=check,result=E('compatible','blocked','unknown'),install_event=N(L))),
'TransportDeliveryCore':O(dict(journey=L,vehicle=N(L),cargo=L,source=L,destination=L,movement=N(L),receipt=N(L),state=E('planned','in_transit','partial','received','interrupted')))
}
schema={"$schema":"https://json-schema.org/draft/2020-12/schema","$id":"urn:livs:f12-f13:design-supplement:0.1.0","title":"S09 limited core supplement envelopes; not executable product","$defs":defs,"oneOf":[O({"kind":{"const":k},"record":{"$ref":"#/$defs/"+k}},False) for k in defs]}
def dump(path,x,pretty=True):
 Path(path).write_text(json.dumps(x,ensure_ascii=False,indent=2 if pretty else None,separators=None if pretty else (',',':'))+'\n')
dump('supplement.schema.json',schema)
expected={'world-contract.schema.json':'a87c3b55caf084c3c4673dfc04279b43cf854605','f01-f02-supplement.schema.json':'c5a718f75d6f038a61ea9e2fefee249a3cca3af0','f03-f09-supplement.schema.json':'9a672f6dfe16d12ca3040606be083d894b1eb45e','f04-supplement.schema.json':'6448612ebf5e99bbbfdae0ccb4e8ba0ccee8364a','f05-f06-f10-supplement.schema.json':'1ad2cbd70adca6284fe98622a1f13e8d1d2ce105','f07-supplement.schema.json':'246370dbf221c2a109061965afd7e79996a075a8','f08-supplement.schema.json':'d2008d2acbb50268c9c5920e58ccb2b1b786f0dd','f11-f14-f17-supplement.schema.json':'d586245ed202de25594fdf4fbfd77b9672f93a50'}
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
records={
'ProductDesignVersionCore':dict(design=pr,prior=None,purpose=pr,shape=pr,material=pr,function=pr,provenance=pr,licence='verified',status='approved'),
'MaterialRequirementCore':dict(design=pr,material=pr,quantity=2,unit='item',kind='required',basis=pr,state='confirmed_need'),
'CompatibilityAssessmentCore':dict(host=ref('object:a'),part=ref('object:b'),basis=pr,dimensions='allowed',interface='allowed',function='allowed',condition='allowed',permission='allowed',result='eligible'),
'WorkProgressCore':dict(order=ref('order:a'),stage=pr,outcome=ref('outcome:a'),actual_inputs=[pr],actual_outputs=[ref('object:a')],loss_refs=[],committed_qty=2,remaining_qty=1,unit='item',state='partial'),
'ProductBirthCore':dict(product=ref('object:a'),design=pr,origin_inputs=[pr],outcome=ref('outcome:a'),quantity=1,scope='individual',unit='item',condition=pr),
'QualityAssessmentCore':dict(subject=ref('object:a'),design=pr,criterion=pr,aspect='appearance',evidence=pr,verdict='limited'),
'RepairRecordCore':dict(target=ref('object:a'),before=pr,after=pr,outcome=ref('outcome:a'),removed=[ref('part:a')],installed=[ref('part:b')],consumed=[pr],state='complete',remaining=None),
'VehicleStateCore':dict(vehicle=ref('vehicle:a'),model=pr,parts=[ref('part:a')],position=pr,condition=pr,energy=pr,state='ready',odometer_m=None),
'OccupancyCore':dict(vehicle=ref('vehicle:a'),occupant=ref('liv:a'),role='passenger',position=pr,allocation=ref('reservation:a'),state='boarded',board_event=ref('event:board'),alight_event=None),
'TripProgressCore':dict(actor=ref('liv:a'),journey=ref('journey:a'),vehicle=ref('vehicle:a'),departed=t(5),arrived=t(15),location=pr,distance_m=2,elapsed_world_us='10',state='arrived',outcomes=[ref('outcome:a')],remaining=None),
'ServiceRunCore':dict(operator=ref('org:a'),route=pr,timetable=pr,vehicle=ref('vehicle:a'),crew_allocations=[ref('reservation:a')],forecast_arrival=t(20),actual_arrival=t(25),dispatch=ref('event:dispatch'),actual_result=ref('outcome:a'),state='complete'),
'EnergyTransferCore':dict(vehicle=ref('vehicle:a'),source=ref('port:a'),port=pr,unit='kWh',quantity=3,allocation=ref('reservation:a'),receipt=ref('receipt:a'),actual_delivery=2,state='partial'),
'MobilityCompatibilityCore':dict(vehicle=ref('vehicle:a'),candidate_part=ref('part:a'),basis=pr,dimensions='allowed',interface='allowed',function='allowed',condition='allowed',result='compatible',install_event=None),
'TransportDeliveryCore':dict(journey=ref('journey:a'),vehicle=ref('vehicle:a'),cargo=ref('lot:a'),source=ref('place:a'),destination=ref('place:b'),movement=ref('movement:a'),receipt=ref('receipt:a'),state='received')}
def refs(x):
 if isinstance(x,dict):
  if 'context' in x:yield x['context']
  for v in x.values():yield from refs(v)
 elif isinstance(x,list):
  for v in x:yield from refs(v)
def us(x):return int(x['world_time_us'])
def same(a,b):return a['context']==b['context'] and a['id']==b['id']
def integer_qty(n,u):return u!='item' or float(n).is_integer()
def semantics(k,r):
 if any(c!=r['context'] for c in refs(r)):return False
 now=us(r['as_of'])
 if k=='ProductDesignVersionCore':return r['status']!='approved' or r['licence']=='verified'
 if k=='MaterialRequirementCore':return integer_qty(r['quantity'],r['unit'])
 if k=='CompatibilityAssessmentCore':
  return r['result']!='eligible' or all(r[f] in ('allowed','not_applicable') for f in ['dimensions','interface','function','condition','permission'])
 if k=='WorkProgressCore':
  q=r['committed_qty'];remain=r['remaining_qty'];st=r['state']
  if not all(integer_qty(x,r['unit']) for x in [q,remain]):return False
  if st=='pending':return q==0 and not r['actual_inputs'] and not r['actual_outputs'] and r['outcome'] is None
  if st=='complete':return q>0 and remain==0 and bool(r['actual_outputs']) and r['outcome'] is not None
  if st=='partial':return q>0 and remain>0 and bool(r['actual_outputs']) and r['outcome'] is not None
  return True
 if k=='ProductBirthCore':return integer_qty(r['quantity'],r['unit']) and (r['scope']!='individual' or r['quantity']==1 and r['unit']=='item')
 if k=='QualityAssessmentCore':return r['verdict'] not in ('limited','pass','fail') or r['evidence'] is not None
 if k=='RepairRecordCore':
  if set(x['id'] for x in r['removed']) & set(x['id'] for x in r['installed']):return False
  if r['state']=='complete':return r['after'] is not None and r['outcome'] is not None and r['remaining'] is None
  if r['state']=='partial':return r['outcome'] is not None and r['remaining'] is not None
  return True
 if k=='OccupancyCore':
  if r['state']=='proposed':return r['board_event'] is None and r['alight_event'] is None
  if r['state'] in ('boarded','in_transit'):return r['position'] is not None and r['allocation'] is not None and r['board_event'] is not None and r['alight_event'] is None
  return r['board_event'] is not None and r['alight_event'] is not None
 if k=='TripProgressCore':
  d=r['departed'];a=r['arrived'];st=r['state']
  if st=='proposed':return d is None and a is None and r['distance_m']==0 and not r['outcomes']
  if d is not None and us(d)>now:return False
  if st=='arrived':return d is not None and a is not None and us(d)<=us(a)<=now and bool(r['outcomes']) and r['remaining'] is None and int(r['elapsed_world_us'])==us(a)-us(d)
  if st in ('in_progress','partial'):return d is not None and a is None and int(r['elapsed_world_us'])<=now-us(d)
  return a is None
 if k=='ServiceRunCore':
  st=r['state']
  if st in ('planned','held'):return r['dispatch'] is None and r['actual_arrival'] is None and r['actual_result'] is None
  if st=='complete':return r['vehicle'] is not None and bool(r['crew_allocations']) and r['dispatch'] is not None and r['actual_arrival'] is not None and us(r['actual_arrival'])<=now and r['actual_result'] is not None
  return True
 if k=='EnergyTransferCore':
  q=r['quantity'];a=r['actual_delivery'];st=r['state']
  if a>q or not all(integer_qty(x,r['unit']) for x in [q,a]):return False
  if st=='held':return a==0 and r['receipt'] is None
  if st=='partial':return 0<a<q and r['receipt'] is not None and r['allocation'] is not None
  if st=='delivered':return a==q and a>0 and r['receipt'] is not None and r['allocation'] is not None
  return True
 if k=='MobilityCompatibilityCore':
  good=all(r[f] in ('allowed','not_applicable') for f in ['dimensions','interface','function','condition'])
  return (r['result']!='compatible' or good) and (r['install_event'] is None or r['result']=='compatible' and good)
 if k=='TransportDeliveryCore':
  if r['state']=='planned':return r['movement'] is None and r['receipt'] is None
  if r['state']=='received':return r['movement'] is not None and r['receipt'] is not None
  if r['state']=='in_transit':return r['vehicle'] is not None and r['movement'] is not None and r['receipt'] is None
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
 ('ProductDesignVersionCore',{'licence':'unknown'}),('MaterialRequirementCore',{'quantity':1.5}),
 ('CompatibilityAssessmentCore',{'interface':'unknown'}),('CompatibilityAssessmentCore',{'permission':'blocked'}),
 ('WorkProgressCore',{'remaining_qty':0}),('WorkProgressCore',{'state':'pending'}),('ProductBirthCore',{'quantity':2}),
 ('QualityAssessmentCore',{'evidence':None,'verdict':'pass'}),('RepairRecordCore',{'installed':[ref('part:a')]}),
 ('VehicleStateCore',{'odometer_m':-1}),('OccupancyCore',{'allocation':None}),('OccupancyCore',{'alight_event':ref('event:out')}),
 ('TripProgressCore',{'arrived':None}),('TripProgressCore',{'arrived':t(3)}),
 ('ServiceRunCore',{'state':'planned'}),('ServiceRunCore',{'actual_arrival':None}),
 ('EnergyTransferCore',{'actual_delivery':4}),('EnergyTransferCore',{'receipt':None}),
 ('MobilityCompatibilityCore',{'interface':'unknown'}),('MobilityCompatibilityCore',{'result':'unknown','install_event':ref('event:install')}),
 ('TransportDeliveryCore',{'receipt':None})]:
 test(k,copy.deepcopy(b|records[k]|delta),'semantics',False,k+' negative '+next(iter(delta)))
for k,delta in [
 ('ProductDesignVersionCore',{'status':'candidate','licence':'unknown'}),
 ('CompatibilityAssessmentCore',{'dimensions':'unknown','result':'unknown'}),
 ('WorkProgressCore',{'state':'complete','remaining_qty':0}),
 ('RepairRecordCore',{'state':'partial','remaining':pr}),
 ('OccupancyCore',{'state':'alighted','alight_event':ref('event:out')}),
 ('TripProgressCore',{'state':'in_progress','arrived':None,'remaining':pr}),
 ('EnergyTransferCore',{'state':'delivered','actual_delivery':3}),
 ('TransportDeliveryCore',{'state':'in_transit','receipt':None})]:
 test(k,copy.deepcopy(b|records[k]|delta),'semantics',True,k+' alternate '+next(iter(delta)))
req=list(csv.DictReader(open('requirements.tsv'),delimiter='\t'));cases=list(csv.DictReader(open('acceptance-cases.tsv'),delimiter='\t'))
assert len(req)==48 and len(cases)==96
assert len({r['要求ID'] for r in req})==48 and len({x['ケースID'] for x in cases})==96
assert {r['要求ID'] for r in req}=={c['要求ID'] for c in cases} and all(c['状態']=='未実施' for c in cases)
Path('fixtures').mkdir(exist_ok=True)
for k in defs:dump('fixtures/'+k+'.json',[x for x in fixtures if x['input']['kind']==k],False)
out=dict(source_blob_hashes=hashes,requirements=len(req),future_cases=len(cases),integration_future_cases=12,product_tests_run=0,core_types=len(defs),by_stage=dict(Counter(r['stage'] for r in results)),matches=sum(r['match'] for r in results),total=len(results),scope='artificial shapes and single-record local semantics; no actual manufacture, material balance across records, vehicle physics, traffic, real equipment, authorization, or Win/FPS test',results=results)
dump('verification.json',out);print({k:v for k,v in out.items() if k!='results'});assert all(r['match'] for r in results)
