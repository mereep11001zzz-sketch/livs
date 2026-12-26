from pathlib import Path
import json,hashlib
P=Path(__file__).resolve().parent;S=P.parent/'world-history-r01/history-review.json'
a=json.loads((P/'calendar-review.json').read_text());h=json.loads(S.read_text())
assert hashlib.sha256(S.read_bytes()).hexdigest()==a['source_sha256']
src={e['event_id']:e for e in h['events']+h['exchange_events']}
assert len(a['historical_year_conversions'])==len(src)==82
for x in a['historical_year_conversions']:
    y=x['calendar_year'];i=y['year']-1 if y['era']=='RE' else -y['year']
    assert y['year']>0 and i+a['epoch_relative_year']==x['relative_year']==src[x['event_id']]['time_relative_world_year']
    assert x['precision']=='year' and x['month'] is None and x['day'] is None
assert len(a['calendar_compatibility_fixtures'])==11 and a['round_trip_days_and_edge_seconds']==784
assert all(x['absolute_seconds']==x['round_trip'] for x in a['calendar_compatibility_fixtures'])
assert len(a['invalid_input_rejections'])==6
assert a['modern_candidate_year']=={'era':'RE','year':2301}
assert a['actual_moon_phase_epoch'] is None and a['actual_time_zones'] is None and len({x['phase_halfdays'] for x in a['moon_phase_fixture']})==5
r={'status':'reference calculation only','converted_year_only_events':82,'roundtrip_edge_seconds':784,'boundary_and_zone_fixtures':11,'invalid_rejected':6,'phase_fixture_independent':True,'date_or_phase_invention':False,'image_sha256':hashlib.sha256((P/'LIVS-WORLD-CALENDAR-01.png').read_bytes()).hexdigest(),'game_runtime_tested':False,'official_calendar_adopted':False}
(P/'validation.json').write_text(json.dumps(r,indent=2)+'\n');print(r)
