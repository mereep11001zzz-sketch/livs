from pathlib import Path
import json,numpy as np,hashlib
base=Path(__file__).resolve().parent.parent
P=base/'w121-recovered'
hubs={h['hub_id']:h for h in json.load(open(P/'routes-source/hubs.json'))}
nations={h['country_id']:h for h in json.load(open(base/'w123-common/country-ledger-177.json'))}
pop=np.load(P/'population/population-candidate.npz');u=pop['urban_population'].ravel();r=pop['rural_population'].ravel()
cat=np.load(P/'population/catchment-maps.npz')['new_hub_index'].ravel()
k=np.fromfile(P/'terrain-base/K5-z.bin',dtype='<i2');hs=np.fromfile(P/'terrain-base/Hstrict-z.bin',dtype='<i2')
site={x['hub_id']:x['site_cell_id'] for x in json.load(open(base/'w121-sites/selected-site-mapping.json'))}
cases=[('N08-U01','日本','島国・主拠点'),('N15-U01','リビア','乾燥地参考'),('N18-U04','コンゴ民主共和国','熱帯流域参考'),('N21-U05','米国','大国・局所サービス候補'),('N25-U02','ペルー','山地参考'),('N02-U05','アフガニスタン／イラン','狭小な未解決割当')]
rows=[]
for i,ref,why in cases:
 h=hubs[i];n=nations[h['country_id']];c=h['cell_id'];s=site.get(i);assert u[c]==h['urban_at_cell'] and cat[c]==h['map_index']
 rows.append(dict(hub_id=i,country_id=h['country_id'],country_name_ja=n['name_ja'],country_reference_names_ja=ref,country_reference_codes=n['reference_codes'],pilot_selection_reason=why,city_name=None,city_history=None,old_anchor_cell_id=c,anchor_lon_lat=[h['longitude'],h['latitude']],old_anchor_urban=int(u[c]),old_anchor_rural_excluded=int(r[c]),catchment_urban_excluded_except_anchor=int(h['land_connected_catchment_urban']-u[c]),K5_anchor_m=int(k[c]),Hstrict_anchor_m=int(hs[c]),alt_candidate_cell_id=s,alt_candidate_urban_not_in_pilot=int(u[s]) if s is not None else None,alt_candidate_rural_not_in_pilot=int(r[s]) if s is not None else None,source_status='W105 population, W108 country ledger, W121 candidate terrain, W122 design; no final site or historical name adopted'))
assert len(set(x['old_anchor_cell_id'] for x in rows))==6
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
d=dict(pilots=rows,urban_total_in_test=sum(x['old_anchor_urban'] for x in rows),rural_total_excluded=sum(x['old_anchor_rural_excluded'] for x in rows),global_population_frozen=[int(u.sum()),int(r.sum())],goals=['same exact six anchors','old urban population only; no projection to all urban catchment','ALT not transferred','use same geometry, assumptions & departures for comparisons','network geometry vs service capacity vs actual operation separated'],source_sha256={str(p.relative_to(base)):sha(p) for p in [P/'routes-source/hubs.json',P/'population/population-candidate.npz',P/'population/catchment-maps.npz',P/'terrain-base/K5-z.bin',P/'terrain-base/Hstrict-z.bin',base/'w123-common/country-ledger-177.json',base/'w121-sites/selected-site-mapping.json']})
(base/'w123-common/pilot-manifest.json').write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n')
print(json.dumps(d,indent=1,ensure_ascii=False))
