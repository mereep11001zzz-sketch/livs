import csv,json,pathlib
p=pathlib.Path(__file__).parent
rows=list(csv.DictReader((p/'chapter-acceptance.csv').open()))
ids={r['gate_id'] for r in rows}
f=json.loads((p/'street-fixtures.json').read_text())
assert len(ids)==len(rows)==202
assert all(set(s['gates'].split())<=ids for s in f['scenario'])
assert len({s['id'] for s in f['scenario']})==12
assert all(s["root_scene_ids"] for s in f["scenario"])
for s in f['street_candidate']['fixed_layout']:
 x,z,X,Z=s['bounds_xz_m']; assert 0<=x<X<=120 and 0<=z<Z<=100
assert all(r['game_status']=='UNTESTED' for r in rows)
print('PASS: 202 IDs, 12 scenario refs, 9 block bounds, all games untested')
