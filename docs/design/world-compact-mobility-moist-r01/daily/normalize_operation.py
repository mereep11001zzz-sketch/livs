from pathlib import Path
import json,hashlib,sys
P=Path(__file__).resolve().parent;pruned='--pruned' in sys.argv;src=P.parent/'w125-operation'/('pruned-operation-adapter.json' if pruned else 'operation-adapter.json');a=json.loads(src.read_text())
assert a['provisional'] is False
selected=['unknown_supply_gate','candidate_75pct','candidate_100pct_upper','targeted_100pct_upper','qualified_shortage_75pct','utility75_75pct','power_outage','water_outage']
if pruned:selected=['candidate_75pct','targeted_100pct_upper']
gates=[];disabled={}
for name in selected:
 v=a['scenarios'][name]
 for q in v['facility_rows']:
  assert q['actual_operating_verified'] is False
  gates.append(dict(scenario=name,hub_id=q['hub_id'],facility_id=q['facility_id'],conditional_persons_h=q['persons_h'],conditional_concurrent=q['concurrent'],staffed_open_min=q['opening_min'],reason=q['reason']))
 disabled[name]=v['disabled_power_edge_refs']
(P/('operation-pruned-adapted.json' if pruned else 'operation-adapted.json')).write_text(json.dumps({'source':str(src.relative_to(P.parent)),'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'selected_scenarios':selected,'gates':gates,'disabled_power_refs':disabled},indent=2)+'\n')
print('operation gates',len(gates),'selected',selected)
