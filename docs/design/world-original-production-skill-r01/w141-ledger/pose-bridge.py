"""Read-only numerical pose mapping, not a renderer or mesh writer."""
import json,math,hashlib
from pathlib import Path
import door_ledger as d
P=Path(__file__).resolve().parent
ref=P/'source/FX01-static-pose-binding.json';static=json.load(open(ref));sample=json.load(open(P/'A-open-B-closed-state.json'))
aliases={d.A:('A','FX01-A',0),d.B:('B','FX01-B',90)}
rows=[]
for did,(alias,asset,static_angle) in aliases.items():
 b=static['binding'][alias];g=sample['state']['doors'][did]
 assert b['assetId']==asset
 observed=b['horizontal_hinge_to_latch_m'];expected=d.marker_native(static_angle)
 assert math.dist(observed,expected)<=1e-6
 hinge=[g['hinge_mm'][0]/1000,0,-g['hinge_mm'][1]/1000]
 hinge_static=static['actual_node_records'][asset+'-hinge']['position'];latch_static=static['actual_node_records'][asset+'-latch']['position']
 assert math.dist(hinge_static,hinge)<=1e-6 and abs(latch_static[1]-hinge_static[1]-1)<=1e-6
 current=d.marker_native(g['angle_deg']);world=[hinge[0]+current[0],1.0,hinge[2]+current[2]]
 rows.append({'ledger_door_id':did,'asset_alias':asset,'static_asset_angle_deg':static_angle,'ledger_angle_deg':g['angle_deg'],'ledger_revision':g['revision'],'hinge_position_native_m':hinge,'ledger_marker_horizontal_relative_native_m':current,'ledger_latch_target_native_m':world,'static_marker_measured_native_m':latch_static,'asset_float_tolerance_m':1e-6,'ledger_math_tolerance_m':1e-9})
out={'scope':'numeric read-only alias/pose comparison, static asset preview is NOT a runtime instance; no animation alteration','binding_sha256':hashlib.sha256(ref.read_bytes()).hexdigest(),'static_asset_sha256':static['asset_sha256'],'verified_ledger_sample_state_sha256':sample['state_hash'],'rows':rows}
(P/'pose-bridge.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(rows,ensure_ascii=False))
