"""WORLD89 design-only seeded comparison profiles. Not legal or actual titles."""
import json, hashlib, sys
from pathlib import Path
from collections import Counter
D=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent.parent
out=Path(__file__).parent
land=json.loads((D/'world-land-use-r01/country-land-use-candidates.json').read_text())
gov=json.loads((out/'governance-input.json').read_text())
G={r['country_id']:r for r in gov}
profiles={
 'M':('混合型','個人・法人所有と賃貸','所有農・借地農・共同管理','公共・民間・共同保全'),
 'P':('民間所有中心型','民間所有・市場賃貸','所有農・借地農','公共保全・民有地保全契約'),
 'L':('長期利用権型','公共/共同所有・期限付き利用権・私有','長期借地・共同生産','公共・地域管理'),
 'C':('地域共同管理型','個人所有・共同区画・利用権','共同農地・個人/法人借地','共同保全・公有指定'),
 'S':('公有・民間並存型','公有住宅/民間所有・賃貸','公有貸付・私有農地','公有保全・民有地保全')}
ids=list(profiles)
rows=[]
for r in land:
 i=r['country_id'];g=G[i]
 # Candidate seed, deliberately not inferred from actual world law/history.
 p='M' if i=='N08' else ids[int(hashlib.sha256(('WORLD89-profile:'+i).encode()).hexdigest()[:8],16)%len(ids)]
 name,homes,farms,conservation=profiles[p]
 gov_scope={'F':'連邦基本法＋構成地域と自治体の権限','D':'国の基本法＋地方の委任/保障権限','U':'中央基本法＋委任された地方登記・許可','S':'小規模共同事務・地域分担'}[g['territorial_form_id']]
 a=r['areas_km2']
 rows.append(dict(country_id=i,country_ja=r['country_ja'],population=r['population'],territory_km2=r['territory_km2'],profile_id=p,profile_ja=name,authority_candidate=gov_scope,territorial_form_id=g['territorial_form_id'],housing_candidates=homes,farm_candidates=farms,conservation_candidates=conservation,public_corridors='公共/民間の通行地役権・公共管理を独立定義',water_resource_rights='取水・航行・保全は土地所有権と別に許可',commercial_candidates='個人/法人/公共の所有、営業・建築・賃貸を別管理',cross_border='購入・居住・事業・長期賃貸条件を別設定; 未決',land_use_context_km2=a,history_basis='WORLD88歴史近接候補のみ。実際の権利史未確定',assignment_basis='比較用の再現可能な試験割付（N08は混合型候補）',actual_parcel_titles_verified=False,actual_occupancy_verified=False,actual_law_adopted=False))
assert len(rows)==len(G)==172 and len({r['country_id'] for r in rows})==172
assert sum(r['population'] for r in rows)==500000000
assert all(abs(sum(r['land_use_context_km2'].values())-r['territory_km2'])<.001 for r in rows)
(out/'country-land-rights-candidates.json').write_text(json.dumps(rows,ensure_ascii=False,separators=(',',':'))+'\n')
profile_counts=Counter(r['profile_id'] for r in rows)
(out/'land-rights-review.json').write_text(json.dumps(dict(status='design comparison only',countries=len(rows),profile_counts=profile_counts,profiles=profiles,land_use_source_sha256=hashlib.sha256((D/'world-land-use-r01/country-land-use-candidates.json').read_bytes()).hexdigest(),population=sum(r['population'] for r in rows),actual_titles_assigned=0,actual_laws_adopted=0,actual_occupancy_assigned=0,missing_nature_sources='WORLD88: full original terrain, climate, hydrology, soil and forest-potential grids remain unrecovered'),ensure_ascii=False,indent=2)+'\n')
print(profile_counts)
