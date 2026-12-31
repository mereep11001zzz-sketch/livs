import json
from pathlib import Path
W='urn:livs:world101:contract:0.1.0#/$defs/'
R=lambda name:{"$ref":W+name}
E=lambda *values:{"enum":list(values)}
num={"type":"number","minimum":0}
nullable=lambda x:{"anyOf":[x,{"type":"null"}]}
s={"type":"string","minLength":1}
arr=lambda x:{"type":"array","items":x}
base={"context":R('WorldContext'),"self":R('LiveRef'),"as_of":R('TimeRef'),"event":R('LiveRef')}
def ob(props,common=True):
 p={**(base if common else {}),**props}
 return {"type":"object","properties":p,"required":list(p),"additionalProperties":False}
defs={
 'BodyStateCore':ob({"individual":R('LiveRef'),"anatomy":R('PayloadRef'),"regions":arr(ob({"id":R('LiveID'),"mass_kg":nullable(num),"fatigue":nullable({"type":"number","minimum":0,"maximum":1})},False)),"systemic_ref":R('PayloadRef'),"bio_clock":R('BioClock'),"status":E('alive','incapacitated','recovery_pending','recovering','deceased')}),
 'DerivedBodyCore':ob({"body":R('LiveRef'),"geometry":R('PayloadRef'),"contact":R('PayloadRef'),"mass_projection":R('PayloadRef'),"capability":R('PayloadRef'),"render":R('PayloadRef'),"evidence":E('unknown','candidate','limited_verified','accepted')}),
 'HealthEpisodeCore':ob({"individual":R('LiveRef'),"baseline_function":R('PayloadRef'),"progress":{"type":"number","minimum":0,"maximum":1},"clinician":nullable(R('LiveRef')),"skill_snapshot":nullable(R('PayloadRef')),"service_event":nullable(R('LiveRef')),"status":E('pending','recovering','complete','interrupted'),"rate_rule":R('PayloadRef')}),
 'EnvironmentSnapshotCore':ob({"region":R('LiveRef'),"clock_rule":R('PayloadRef'),"temperature_K":nullable(num),"water_kg":nullable(num),"origin":E('computed','estimated','observed','unknown'),"quality_ref":R('PayloadRef')}),
 'NaturalStockCore':ob({"region":R('LiveRef'),"material":R('PayloadRef'),"total":nullable(num),"extractable":nullable(num),"unit":E('kg','m3','item'),"renewal_rule":nullable(R('PayloadRef'))}),
 'EnvironmentalFluxCore':ob({"source":nullable(R('LiveRef')),"sink":nullable(R('LiveRef')),"amount":num,"unit":E('kg','m3','J','item'),"start":R('TimeRef'),"end":R('TimeRef'),"boundary":E('internal','external_in','external_out'),"basis":R('PayloadRef')}),
 'AllocationCore':ob({"reservation":R('LiveRef'),"claim":R('Claim'),"allocated":num,"used":num,"released":num,"status":E('held','active','consumed','released','expired')}),
 'FulfillmentCore':ob({"reservation":R('LiveRef'),"target":num,"committed":num,"remaining":num,"unit":E('item','kg','L','m','J','kWh','service'),"state":E('pending','partial','complete','cancelled','failed','interrupted')}),
 'SupplyReceiptCore':ob({"source_port":R('LiveRef'),"sink_port":R('LiveRef'),"start":R('TimeRef'),"end":R('TimeRef'),"unit":E('kg','L','m3','J','kWh','data_unit'),"requested":num,"allocated":num,"delivered":num,"loss":num,"returned":num,"unused":num,"limit":num}),
}
schema={"$schema":"https://json-schema.org/draft/2020-12/schema","$id":"urn:livs:f05-f06-f10:design-supplement:0.1.0","title":"LIVS S05 limited envelope contracts, not full runtime implementation","$defs":defs,"oneOf":[ob({"kind":{"const":k},"record":{"$ref":"#/$defs/"+k}},False) for k in defs]}
Path('supplement.schema.json').write_text(json.dumps(schema,ensure_ascii=False,indent=2)+'\n')
