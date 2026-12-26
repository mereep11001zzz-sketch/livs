import json,gzip,hashlib,sys
from pathlib import Path
from jsonschema import Draft202012Validator
# A design-only bridge across C and D; no runtime records generated.
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path('/tmp/livs-w101-integration/country-source')
country=Path(sys.argv[2]) if len(sys.argv)>2 else Path('/tmp/livs-w101-country/country-ledger.json.gz')
schema=Path(sys.argv[3]) if len(sys.argv)>3 else Path('/tmp/livs-w101-contract/world-contract.schema.json')
out=Path(sys.argv[4]) if len(sys.argv)>4 else Path(__file__).parent
ledger=json.load(gzip.open(country,'rt'));catalog=ledger['sources']; rows=ledger['rows']
def get(k):
 p=root/catalog[k]['path']; b=p.read_bytes()
 h=hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest();assert h==catalog[k]['blob_sha']
 return json.loads(b)
zones=get('zones');house={x['zone_id']:x for x in get('households')};utilities={x['zone_id']:x for x in get('utility')}
refs=[]; agg=[]
def ref(k,raw,status='candidate'):
 x=catalog[k]
 return {'commit':x['commit'],'path':x['path'],'raw_key':raw,'catalog_version':'1.0.0','status':status,'blob_sha':x['blob_sha']}
def add(source,scope,metric,period,unit,value,scenario='source_candidate',derived=None,reason=None):
 assert value is not None or reason
 agg.append({'record_type':'DesignAggregate','record':{'source':source,'zone_ref':scope,'metric':metric,'scenario':scenario,'period':period,'unit':unit,'denominator_ref':None,'status':'estimated' if value is not None else 'unknown','value':value,'unknown_reason':reason,'derivation_refs':derived or []}})
for v in rows:
 cid=v['country_id'];r=ref('pop','id='+cid)
 refs.append({'record_type':'DesignRef','record':r})
 # Country totals retained as country-scope design refs; no fictitious zone or runtime IDs.
 for metric,val in v['economy']['demand_14d'].items():
  units={'grocery':'meal_equivalent','diner':'meal_equivalent','transit':'trip_request_equivalent','clinic':'clinic_request_equivalent','repair':'repair_request_equivalent','clothes':'clothing_demand_unit','leisure':'leisure_demand_unit'}
  add(ref('demand','country_id='+cid),r,metric,'14_world_days',units[metric],val,'W79_national_envelope')
 h=v['service_envelopes']['health']
 add(ref('health','country_id='+cid),r,'clinic','14_world_days','clinic_request_equivalent',h['W95_clinic_components'],'W95_zone_allocated_aggregate')
 add(ref('health','country_id='+cid,'unknown'),r,'actual_health_facility_count','initial_world','facility',None,'unverified_actual',reason='No actual facilities or person IDs have been generated; candidate demand is not capacity.')
for z in zones:
 k=z['zone_id'];r=ref('zones','zone_id='+k);refs.append({'record_type':'DesignRef','record':r})
 add(r,r,'population','initial_world','candidate_person',z['population'])
 add(ref('households','zone_id='+k),r,'households','initial_world','candidate_household',house[k]['household_count_candidate'])
 add(ref('utility','zone_id='+k),r,'possible_simultaneous_connections','design_snapshot','candidate_connection_envelope',utilities[k]['simultaneous_connection_envelope'])
records=refs+agg
v=Draft202012Validator(json.loads(schema.read_text()))
errors=[(i,str(e.message)) for i,x in enumerate(records) for e in v.iter_errors(x)]
assert not errors, errors[:5]
assert len(refs)==700
assert len(zones)==528 and sum(z['population'] for z in zones)==500000000
assert len(rows)==172
# Alternative W79/W95 clinic estimates separately sum to 50m; never add.
clinic={s:sum(x['record']['value'] for x in agg if x['record']['metric']=='clinic' and x['record']['scenario']==s) for s in ['W79_national_envelope','W95_zone_allocated_aggregate']}
assert clinic=={'W79_national_envelope':50000000,'W95_zone_allocated_aggregate':50000000}
assert sum(x['record']['value'] for x in agg if x['record']['metric']=='households')==236058650
assert sum(x['record']['value'] for x in agg if x['record']['metric']=='possible_simultaneous_connections')==135000000
data=(json.dumps({'catalog_version':'1.0.0','catalog_version_basis':'adapter over WORLD101-C-v1 only, not runtime version','records':records},ensure_ascii=False,separators=(',',':'))+'\n').encode()
(out/'country-contract-bridge.json.gz').write_bytes(gzip.compress(data,mtime=0))
q={'status':'actual candidate ledger to candidate schema bridge; runtime not generated','scope_country_refs':172,'scope_zone_refs':528,'design_refs':len(refs),'design_aggregates':len(agg),'schema_validated':len(records),'schema_errors':len(errors),'clinic_scenarios_separate':clinic,'unknown_facility_counts':sum(x['record']['status']=='unknown' for x in agg),'runtime_records':0,'uncompressed_sha256':hashlib.sha256(data).hexdigest(),'compressed_sha256':hashlib.sha256((out/'country-contract-bridge.json.gz').read_bytes()).hexdigest()}
(out/'bridge-validation.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n')
print(q)
