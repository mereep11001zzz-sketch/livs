#!/usr/bin/env python3
"""WORLD67 authored design timeline, not simulation or adopted historical events."""
from pathlib import Path
import json,hashlib
P=Path(__file__).resolve().parent
source=P.parent/'world-civilization-r01/civilization-review.json'
src=json.loads(source.read_text())
# Relative to modern starting year 0; negative world years, NOT official epoch or actual Earth dates.
# Earliest urban institution ~7200 world years before present. Community and seasonal mobility may predate this.
# 17 illustrative regional lineages, not all countries nor all societies. All times provisional.
rows=[
# id, living context year, urban/organized regional institution year, regional political network year, industry arrival year, life, institutions, network, industry, modern direction
('CV01',-7900,-7200,-4850,-340,'山麓の水場と季節移動の生活','水場と市場の共同管理から都市と周辺集落が成立','峠の交易都市・異なる地域制度が協約を結ぶ','工房から素材加工・広域輸送へ','内陸の交易・産業国群'),
('CV02',-7700,-6800,-4600,-230,'河川と低地の耕作・漁労','分水・農地管理の都市が複数成立','河川沿いの連合と後の分立','水利設備・鉄道・加工業の発展','複数の水利・農業・都市国'),
('CV03',-7600,-6550,-4150,-280,'季節雨と水辺の集落・独自の栽培','記録・市場・地域ごとの儀礼が発達','平野内の都市間協定と内陸交易','繊維・食品工業と交通網','高密度の農業・商工都市圏'),
('CV04',-7300,-5700,-3600,-190,'季節雨・山麓・河川の暮らし','河口と山間の市がそれぞれ成立','河川と沿岸の商業連携・地域分立','港湾物流・地域製造業','内陸と沿岸の多言語地域'),
('CV05',-7500,-6200,-4300,-310,'広域河川沿いの多様な生活','河川交通・市場・記録のある都市','複数の地域政体と都市間の交流拡大','機械産業・交通・教育拡大','工業・商業の複数主要圏'),
('CV06',-7200,-4800,-3350,-440,'河川・山地・近海を使う生活','小規模都市と自治的な市場','内海交易・都市連合と独立制度','港湾工業と製造技術の普及','港市・工業・金融などの国群'),
('CV07',-7400,-5950,-3900,-350,'内海沿岸と季節水の利用','交易港と内陸集落の制度','海上・陸上交易の協定・都市国家','港湾交通・産業の再編','海峡・内海の多文化国群'),
('CV08',-7800,-6950,-4700,-210,'河川季節変動と周辺の移動生活','大河の複数拠点で水利・記録・市場','上中下流の政治連携と分立','水・農産加工・交通を整備','河川都市圏と異なる地域政体'),
('CV09',-6800,-4100,-2700,-150,'高地と沿岸につながる生活圏','高地・湖・河川・海の市場が形成','地形ごとの諸地域が交易・協定','交通・電力・地域加工業','高地・港・中小国の多様な圏'),
('CV10',-7000,-4500,-2900,-175,'森林・川・草地の交換と生活','地域内の市場・工芸・自治社会','内陸と海岸を結ぶ交換圏','森林管理・加工業・港湾交通','農林業・商工業の複数地域'),
('CV11',-7000,-5200,-3500,-360,'平原・河川・季節移動の生活','河川網の地域集落と市場が発達','広域の地域連携・移住と分立','運輸・農業機械・都市製造業','大河流域の都市・農業・産業圏'),
('CV12',-6500,-3900,-2450,-290,'東部河川・沿岸の共同体','沿岸の市と内陸の交換拠点','複数港市と地域の協定','港湾・商業・工業化','沿岸都市と移住・交易の社会'),
('CV13',-7000,-5100,-3200,-180,'大河と森林の生業・移動','水辺都市と分散集落・交易','河川交流圏と地域政治の多様化','水上輸送・農林加工・教育','大河・森林・都市の多様な国群'),
('CV14',-6500,-4200,-2600,-240,'平原へつながる農耕・牧畜候補','河川と草原の交換市場','地域間の移住・自治・連合','農業・物流・都市加工','平原・沿岸の複数産業圏'),
('CV15',-6800,-2750,-1450,-220,'季節河川の生活、移動と定住の併存','水利・季節交換に関わる自治拠点','内陸と沿岸の地域協約','交通・電力・地域産業','内陸・沿岸の自治制度と企業'),
('CV16',-6400,-3200,-1800,-190,'北部沿岸の漁労・採集・耕作候補','沿岸集落・工芸・地域の交換','海岸市場・内陸との連携','港湾・地域産業と通信','沿岸国・海洋交流圏'),
('CV17',-6300,-3650,-2200,-260,'島内の水辺生活と近海交流','島内各地域の市場・異なる制度','島間連携と対外交流・地域統合','交通・工房・近代製造業へ','独自の島国、複数地域・都市・文化'),
]
nodes={n['id']:n for n in src['nodes']}
phases=['生活圏','都市・地域制度','広域連携','工業・技術']
events=[];regions=[]
for id,life,city,net,tech,a,b,c,d,modern in rows:
    assert id in nodes
    years=[life,city,net,tech];desc=[a,b,c,d]
    identities=[id+'-E'+str(i+1) for i in range(4)]
    for i,(ev,t,k,s) in enumerate(zip(identities,years,phases,desc)):
        events.append(dict(event_id=ev,region_id=id,time_relative_world_year=t,category=k,description=s,parents=identities[i-1:i],status='draft',evidence='fictional historical hypothesis; geographic reference only',physical_and_social_prerequisites_verified=False))
    regions.append(dict(region_id=id,source_basin_id=nodes[id]['basin_id'],label=nodes[id]['label'],modern_direction=modern,event_ids=identities))
# Exchange windows: hypothetical later contact, not simply geometric possibility. Timestamp is comparison
# milestone after both regional institutions; conditions may be satisfied by intermediary communities, not direct journeys.
# Local interactions can exist long before these milestones. These dates are NOT first contact proof.
contact_years=[-4400,-4600,-3500,-2800,-3000,-2300,-2800,-2300,-2400,-1900,-2200,-1400,-1500,-1100]
lookup={e['event_id']:e for e in events}
contacts=[]
for i,(r,t) in enumerate(zip(src['routes'],contact_years),1):
    assert r['status']=='geometric candidate'
    ids=[r['a']+'-E2',r['b']+'-E2']
    assert all(lookup[x]['time_relative_world_year']<t for x in ids),(r,t,ids)
    contacts.append(dict(event_id='EX%02d'%i,regions=[r['a'],r['b']],time_relative_world_year=t,parents=ids,route_mode=r['mode'],grid_route_length_km=r['length_km'],sea_cells=r['sea_cells'],description='中継地域を含んだ広域交流の比較時点（実際の初接触は未定）',required=['中継集落・実際の資源需要・双方の意思','成立する移動手段・季節・安全','海路はその時代の船舶・港・航行条件'] if r['sea_cells'] else ['中継集落・実際の資源需要・双方の意思','陸上経路・季節の水・移動条件'],conditions_verified=False,status='draft'))
# Global historical bands are comparison windows, not global stage locks.
periods=[dict(id='H0',span=[-8000,-7200],label='先史・地域生活'),dict(id='H1',span=[-7200,-5200],label='古代文明の成立'),dict(id='H2',span=[-5200,-3200],label='都市・地域制度'),dict(id='H3',span=[-3200,-1300],label='広域交流・政治変化'),dict(id='H4',span=[-1300,-450],label='海洋・交易の拡大'),dict(id='H5',span=[-450,-110],label='工業・交通の変革'),dict(id='H6',span=[-110,0],label='現代社会の形成')]
r=dict(status='authored working chronology; approved duration range only; other dates, names, events provisional',source_commit='7ce36fd04d54c8f82b702aaea89562ad20571987',source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),approved_urban_history_world_year_range=[6000,8000],candidate_first_urban_year=-7200,modern_relative_year=0,calendar_days_per_world_year=56,absolute_calendar_epoch=None,prehistory_before_chart=True,periods=periods,regions=regions,events=events,exchange_events=contacts)
(P/'history-review.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
print(len(regions),len(events),len(contacts))
