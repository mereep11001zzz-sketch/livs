import json
from pathlib import Path
d=Path(__file__).resolve().parent; d.mkdir(exist_ok=True)
def obj(p, req=None):
 return {'type':'object','additionalProperties':False,'properties':p,'required':list(p) if req is None else req}
def ref(n):return {'$ref':'#/$defs/'+n}
def arr(n):return {'type':'array','items':ref(n)}
s={'type':'string','minLength':1}
nn={'type':'integer','minimum':0}
pos={'type':'integer','minimum':1}
nullable={'type':['integer','null'],'minimum':0}
h={'type':'string','pattern':'^[a-f0-9]{64}$'}
time={'type':'string','pattern':'^(0|[1-9][0-9]*)$'}
version={'type':'string','pattern':'^[0-9]+\\.[0-9]+\\.[0-9]+$'}
def enum(*a):return {'enum':list(a)}
D={}
D['source']=obj({'commit':{'type':'string','pattern':'^[0-9a-f]{40}$'},'path':s,'key':s,'version':s})
D['country']=obj({'country_key':s,'territory':ref('source'),'population_source':{'anyOf':[ref('source'),{'type':'null'}]},'population':nullable,'urban':nullable,'rural':nullable,'status':enum('candidate','unknown'),'unknown_reason':{'type':['string','null']}})
D['projection']=obj({'catalog_version':s,'scope':enum('synthetic','world-design'),'period':s,'target_population':nn,'target_urban':nn,'target_rural':nn,'countries':arr('country'),'unallocated_population':nn,'unallocated_urban':nn,'unallocated_rural':nn})
D['entity']=obj({'id':s,'kind':enum('liv','obj','place','org','account'),'authority_region':s,'epoch':nn,'revision':nn,'payload_ref':s,'lod':enum('near','far'),'location_id':{'type':['string','null']},'owner_id':{'type':['string','null']},'design_key':{'type':['string','null']},'balance_minor':nn,'body_revision':nullable,'derived_body_revision':nullable,'mass_kg':{'type':'number','minimum':0}})
D['claim']=obj({'actor_id':s,'resource_id':s,'start_us':time,'end_us':time,'quantity':pos})
D['access']=obj({'actor_id':s,'place_id':s,'physical_connected':{'type':'boolean'},'legal_permission':{'type':'boolean'},'opened':{'type':'boolean'},'fact_id':s,'observed':{'type':'boolean'},'visible_ui':{'type':'boolean'},'liv_knows':{'type':'boolean'}})
D['region']=obj({'region_id':s,'country_key':s,'frame_version':s,'terrain_version':s,'water_version':s,'climate_version':s,'social_version':{'type':['string','null']}})
D['cohort']=obj({'cohort_id':s,'region_id':s,'total':nn,'materialized_ids':{'type':'array','items':s,'uniqueItems':True},'abstract_count':nn,'source':ref('source')})
D['command']=obj({'id':s,'world_id':s,'branch_id':s,'schema_version':version,'bundle_sha256':h,'actor_id':s,'region':s,'epoch':nn,'expected_revision':nn,'expected_object_revision':nullable,'type':enum('transfer-ownership','region-transfer','materialize','reserve','rest','control'),'object_id':s,'destination':s,'value':nn,'submitted_us':time})
D['state']=obj({'world_id':s,'branch_id':s,'schema_version':version,'bundle_sha256':h,'rule_sha256':h,'world_time_us':time,'world_min':nn,'tick_id':nn,'commit_seq':nn,'action_seconds':{'type':'number','minimum':0},'bio_time_us':time,'regions':arr('region'),'entities':arr('entity'),'projection':ref('projection'),'cohorts':arr('cohort'),'claims':arr('claim'),'access':arr('access')})
schema={'$schema':'https://json-schema.org/draft/2020-12/schema','$id':'urn:livs:w130:integration-probe:1.0.0','title':'W130 integration probe, not replacement of W100 contract','$defs':D,'oneOf':[ref('state'),ref('command')]}
(d/'integration-probe.schema.json').write_text(json.dumps(schema,indent=2)+'\n')
