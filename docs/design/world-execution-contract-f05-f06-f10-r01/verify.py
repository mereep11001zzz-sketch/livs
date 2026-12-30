import json,hashlib,csv,copy
from pathlib import Path
from jsonschema import Draft202012Validator
from referencing import Registry,Resource
p=Path('.')
load=lambda x:json.loads(Path(x).read_text())
expected={
 'world-contract.schema.json':'a87c3b55caf084c3c4673dfc04279b43cf854605',
 'f01-f02-supplement.schema.json':'c5a718f75d6f038a61ea9e2fefee249a3cca3af0',
 'f03-f09-supplement.schema.json':'9a672f6dfe16d12ca3040606be083d894b1eb45e',
 'f04-supplement.schema.json':'6448612ebf5e99bbbfdae0ccb4e8ba0ccee8364a'}
registry=Registry(); hashes={}
for n,h in expected.items():
 f=p/'reference'/n;b=f.read_bytes();sha=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest();hashes[n]={"actual":sha,"expected":h,"match":sha==h};assert sha==h
 a=load(f);registry=registry.with_resource(a['$id'],Resource.from_contents(a))
schema=load('supplement.schema.json');Draft202012Validator.check_schema(schema);validator=Draft202012Validator(schema,registry=registry)
ctx={"world_id":"world:test","branch_id":"branch:test","schema_version":"0.1.0"}
ref=lambda i:{"context":ctx,"id":i,"revision":"1"}
t=lambda v:{"world_time_us":str(v),"world_min":"0","tick_id":"1"}
pr={"contract":"fictional-fixture","record_id":"rule:test","version":"0.1.0","revision":"1"}
base={"context":ctx,"self":ref("record:test"),"as_of":t(10),"event":ref("event:test")}
cases={
 'BodyStateCore':dict(individual=ref('liv:a'),anatomy=pr,regions=[dict(id='region:left',mass_kg=2,fatigue=.2)],systemic_ref=pr,bio_clock=dict(individual=ref('liv:a'),bio_time_us='10',action_seconds=1,rate_rule=pr),status='alive'),
 'DerivedBodyCore':dict(body=ref('body:a'),geometry=pr,contact=pr,mass_projection=pr,capability=pr,render=pr,evidence='candidate'),
 'HealthEpisodeCore':dict(individual=ref('liv:a'),baseline_function=pr,progress=.5,clinician=None,skill_snapshot=None,service_event=None,status='pending',rate_rule=pr),
 'EnvironmentSnapshotCore':dict(region=ref('region:a'),clock_rule=pr,temperature_K=None,water_kg=5,origin='unknown',quality_ref=pr),
 'NaturalStockCore':dict(region=ref('region:a'),material=pr,total=7,extractable=2,unit='kg',renewal_rule=None),
 'EnvironmentalFluxCore':dict(source=ref('region:a'),sink=ref('region:b'),amount=2,unit='kg',start=t(0),end=t(10),boundary='internal',basis=pr),
 'AllocationCore':dict(reservation=ref('reservation:a'),claim=dict(resource=ref('resource:a'),kind='seat',start_us='0',end_us='10',quantity=1,unit='item',compatibility_rule=None),allocated=1,used=0,released=0,status='held'),
 'FulfillmentCore':dict(reservation=ref('reservation:a'),target=10,committed=7,remaining=3,unit='item',state='partial'),
 'SupplyReceiptCore':dict(source_port=ref('port:a'),sink_port=ref('port:b'),start=t(0),end=t(10),unit='L',requested=4,allocated=3,delivered=2,loss=1,returned=0,unused=0,limit=3)}
def semantic(k,r):
 def refs(obj):
  if isinstance(obj,dict):
   if set(['context','id','revision'])<=obj.keys():yield obj['context']
   for x in obj.values():yield from refs(x)
  elif isinstance(obj,list):
   for x in obj:yield from refs(x)
 if any(c!=r['context'] for c in refs(r)):return False
 if k=='NaturalStockCore':return (r['total'] is None or r['extractable'] is None or r['extractable']<=r['total'])
 if k=='EnvironmentalFluxCore':
  combo={'internal':(True,True),'external_in':(False,True),'external_out':(True,False)}
  return int(r['start']['world_time_us'])<int(r['end']['world_time_us']) and combo[r['boundary']]==(r['source'] is not None,r['sink'] is not None)
 if k=='AllocationCore':
  c=r['claim'];return int(c['start_us'])<int(c['end_us']) and r['used']+r['released']<=r['allocated']<=c['quantity'] and (c['unit']!='item' or all(float(n).is_integer() for n in (c['quantity'],r['allocated'],r['used'],r['released'])))
 if k=='FulfillmentCore':return abs(r['target']-r['committed']-r['remaining'])<1e-9 and r['committed']<=r['target'] and (r['state']!='complete' or r['remaining']==0)
 if k=='SupplyReceiptCore':return int(r['start']['world_time_us'])<int(r['end']['world_time_us']) and r['allocated']<=min(r['requested'],r['limit']) and abs(r['allocated']-sum(r[n] for n in ['delivered','loss','returned','unused']))<1e-9
 if k=='HealthEpisodeCore':return r['status']!='complete' or r['progress']==1
 if k=='BodyStateCore':return r['bio_clock']['individual']==r['individual'] and len({i['id'] for i in r['regions']})==len(r['regions'])
 return True
fixtures=[]; results=[]
def test(k,r,stage,want,label):
 inp={'kind':k,'record':r}
 actual=validator.is_valid(inp) and (stage=='shape' or semantic(k,r))
 fixtures.append(dict(label=label,stage=stage,expected=want,input=inp));results.append(dict(label=label,stage=stage,expected=want,actual=actual,match=actual==want))
for k,r0 in cases.items():
 r=copy.deepcopy(base|r0);test(k,r,'shape',True,k+' nominal')
 bad=copy.deepcopy(r);del bad['event'];test(k,bad,'shape',False,k+' missing event')
 bad=copy.deepcopy(r);bad['extra']=1;test(k,bad,'shape',False,k+' unknown property')
 test(k,r,'semantics',True,k+' local meaning')
 bad=copy.deepcopy(r);bad['self']['context']={**bad['self']['context'],'branch_id':'branch:other'};test(k,bad,'semantics',False,k+' cross branch')
for k,field,val in [('NaturalStockCore','extractable',9),('FulfillmentCore','remaining',4),('SupplyReceiptCore','delivered',4),('AllocationCore','used',2),('HealthEpisodeCore','status','complete'),('EnvironmentalFluxCore','source',None)]:
 r=copy.deepcopy(base|cases[k]);r[field]=val;test(k,r,'semantics',False,k+' invalid '+field)
def arithmetic(label,want,got):results.append(dict(label=label,stage='nominal arithmetic',expected=want,actual=got,match=want==got))
arithmetic('recovery delta same target',True,min(1,.2+.1*5)==.7 and min(1,.2+.2*5)==1)
arithmetic('paused recovery',True,.2+.1*0==.2)
arithmetic('water phase transfer',True,8+2==6+4)
arithmetic('bad extraction remainder',False,2-3>=0)
arithmetic('stock reserved release',True,6-2==4 and 4-2-2==0)
arithmetic('stock overreserve',False,5<=4)
arithmetic('half open adjacent',True,10<=10)
arithmetic('overlap',False,11<=10)
for n in ['requirements.tsv','acceptance-cases.tsv']:
 assert len(list(csv.DictReader(open(n),delimiter='\t')))==(53 if n=='requirements.tsv' else 112)
rs=list(csv.DictReader(open('requirements.tsv'),delimiter='\t'));ac=list(csv.DictReader(open('acceptance-cases.tsv'),delimiter='\t'))
assert len({r['要求ID'] for r in rs})==53 and len({r['ケースID'] for r in ac})==112
assert {r['要求ID'] for r in rs}=={r['要求ID'] for r in ac}
assert all(r['状態']=='未実施' for r in ac)
Path('design-fixtures.json').write_text(json.dumps(fixtures,ensure_ascii=False,indent=2)+'\n')
from collections import Counter
out=dict(source_hashes=hashes,requirements=53,future_cases=112,integrated_future_cases=10,product_tests_run=0,supplement_core_types=len(cases),by_stage=dict(Counter(x['stage'] for x in results)),expected_matches=sum(x['match'] for x in results),total=len(results),results=results,scope='artificial schema/limited local semantics/nominal arithmetic only')
Path('verification.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in out.items() if k!='results'},ensure_ascii=False));assert all(x['match'] for x in results)
