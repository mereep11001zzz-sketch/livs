import csv,json,hashlib,math
from pathlib import Path
P=Path(__file__).parent
S=P/'source'
def rows(p):
    return list(csv.DictReader(p.open(encoding='utf-8'),delimiter='\t'))
def dump(p, data):
    p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def tsv(p, data):
    with p.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(data)
def era(y):
    n=2301+y
    return ('環暦'+str(n)+'年') if n>0 else ('環暦前'+str(1-n)+'年')
def invert(n,pre=False): return (1-n if pre else n)-2301
h=json.loads((S/'events.json').read_text())
c=json.loads((S/'civilization.json').read_text())
r=rows(P/'regional-drafts.tsv');x=rows(P/'exchange-drafts.tsv');k=rows(P/'calendar-drafts.tsv');b=rows(P/'bridge-drafts.tsv')
old=h['events']+h['exchange_events']
nodes={n['id']:n for n in c['nodes']}
reg={n['id']:n for n in r};ex={n['id']:n for n in x}
protos=rows(S/'prototypes.tsv')
all_events=[]
for e in old:
    e2=dict(e)
    eid=e['event_id'];y=e['time_relative_world_year']
    e2['year_label']=era(y)
    e2['source_status']='legacy_draft_preserved'
    if eid.startswith('CV'):
        q=reg[e['region_id']]
        suffix=int(eid[-1])
        e2['draft_title']=q[['early_record','urban_institution','cooperation','industrial_turn'][suffix-1]]
    else:e2.update(draft_title=ex[eid]['name'],draft_exchange=ex[eid]['content'],draft_legacy=ex[eid]['legacy'])
    all_events.append(e2)
for z in b:
    y=int(z['proposed_relative_year'])
    all_events.append(dict(event_id=z['id'],regions=[z['from'],z['to']],time_relative_world_year=y,year_label=era(y),parents=[z['from']+'-E2',z['to']+'-E2'],draft_title=z['why'],conditions_verified=False,source_status='new_bridge_hypothesis',status='draft'))
for z in k:
    y=int(z['relative_year'])
    all_events.append(dict(event_id=z['id'],time_relative_world_year=y,year_label=era(y),parents=z['parents'].split(','),draft_title=z['name'],description=z['meaning'],required=z['prerequisite'],conditions_verified=False,source_status='new_calendar_hypothesis',status='draft'))
events={e['event_id']:e for e in all_events}
for q in r:
    n=nodes[q['id']]
    q.update(terrain=n['label'],coarse_point_lat=n['lon_lat'][1],coarse_point_lon=n['lon_lat'][0],height_m=n['height_m'],source_basin_id=n['basin_id'],direct_modern_example=';'.join(p['id']+':'+p['name_ja'] for p in protos if p['relation']=='direct' and q['id'] in p['history_context'].split(',')),context_only_example=';'.join(p['id']+':'+p['name_ja'] for p in protos if p['relation']=='context' and q['id'] in p['history_context'].split(',')),draft_dates=' / '.join(era(events[q['id']+'-E'+str(i)]['time_relative_world_year']) for i in range(1,5)),status='creative_candidate_no_political_ancestry_assertion')
tsv(P/'regional-ledger.tsv',r)
for q in x:
    e=events[q['id']]
    q.update(from_region=e['regions'][0],to_region=e['regions'][1],year=e['year_label'],length_km=e['grid_route_length_km'],sea_cells=e['sea_cells'],conditions_verified=False)
tsv(P/'exchange-ledger.tsv',x)
dump(P/'events-extended.json',all_events)
def components(edges):
    graph={n:set() for n in nodes}
    for a,b in edges:graph[a].add(b);graph[b].add(a)
    comps=[]
    while graph:
        a=next(iter(graph));todo=[a];visited=set()
        while todo:
            u=todo.pop()
            if u in visited:continue
            visited.add(u);todo.extend(graph[u]-visited)
        comps.append(sorted(visited))
        for u in visited:del graph[u]
    return sorted(comps,key=lambda x:x[0])
legacy_edges=[e['regions'] for e in h['exchange_events']]
bridges=[[z['from'],z['to']] for z in b]
before=components(legacy_edges)
after=components(legacy_edges+bridges)
# 元の比較候補の幾何距離。時間係数は仮定のみ、時代の実移動条件ではない。
trav=[]
for z in x:
    length=float(z['length_km'])
    for rate in (15,30,60):
        trav.append(dict(exchange_id=z['id'],length_km=length,assumed_effective_km_per_world_day=rate,world_days=round(length/rate,3),seasons_14d=round(length/rate/14,3),seasons_91_25d=round(length/rate/91.25,3),status='diagnostic_not_route_proof'))
tsv(P/'historic-travel-sensitivity.tsv',trav)
# 暦の再比較。日単位は歴史候補の年ラベルと分離する。
cl=[]
for d,hours in [(56,6),(56,12),(56,12.5),(56,13),(112,6),(180,4),(240,3),(365,2)]:
    cl.append(dict(world_days=d,real_hours_per_day=hours,real_days_per_world_year=round(d*hours/24,6),world_hours_per_2h_session=round(48/hours,6),world_hours_75min_trip=round(30/hours,6),real_hours_for_8_world_hour_shift=round(hours/3,6),real_days_18years=round(d*hours*18/24,6),real_days_80years=round(d*hours*80/24,6),season_world_days=d/4,annual_daily_demand_relative_to_56=round(d/56,6),daily_login_phase_change_world_hours=round(((24/hours*24+12)%24)-12,6),status='approved_previous' if (d,hours)==(56,6) else 'comparison_not_adopted'))
tsv(P/'clock-sensitivity.tsv',cl)
# year-only boundaries; no year zero, no invented date
periods=[]
for p in h['periods']:
    start,end=p['span']
    periods.append(dict(id=p['id'],label=p['label'],start_relative_year=start,end_exclusive_relative_year=end,start_label=era(start),last_year_label=era(end-1),year_count=end-start,days_56=(end-start)*56,days_365=(end-start)*365,status='legacy_draft_boundary'))
tsv(P/'periods.tsv',periods)
# Explicitly forbid inferring modern nation date from regional source
country_links=[]
for p in protos:
    country_links.append(dict(id=p['id'],name=p['name_ja'],history_context=p['history_context'],source_relation=p['relation'],present_state_founded_on='',historical_ancestors_confirmed=False,status='mapping_not_ancestry'))
tsv(P/'country-context-links.tsv',country_links)
# verification
assert len(nodes)==17 and set(reg)==set(nodes)
assert len(old)==82 and len(events)==95
assert len(before)==3 and len(after)==1
for p in h['events']+h['exchange_events']:
    assert all(events[p['event_id']][a]==v for a,v in p.items())
same_year=[]
for e in all_events:
    for pa in e['parents']:
        assert pa in events
        py=events[pa]['time_relative_world_year']; y=e['time_relative_world_year']
        assert py<=y
        if py==y:same_year.append([pa,e['event_id']])
assert same_year==[['EX06','CAL02']],same_year
# cycle check even within same year
visited=set();active=set()
def visit(a):
    assert a not in active
    if a in visited:return
    active.add(a)
    for p in events[a]['parents']:visit(p)
    active.remove(a);visited.add(a)
for a in events:visit(a)
for y in range(-8000,1):
    n=2301+y
    assert invert(n if n>0 else 1-n,pre=n<=0)==y
    assert era(y)!='環暦0年' and era(y)!='環暦前0年'
assert era(-2301)=='環暦前1年' and era(-2300)=='環暦1年' and era(-7200)=='環暦前4900年' and era(0)=='環暦2301年'
source_info={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(S.iterdir())}
index=json.loads((S/'source-index.json').read_text())
for key in ['events','civilization','prototypes','lang','internationalnotes']:
    q=next(i for i in index if i['id']==key)
    assert source_info[key+('.tsv' if key in ['prototypes','lang'] else '.json')]==q['sha256']
dump(P/'audit.json',dict(old_event_rows_preserved=82,new_calendar_events=11,new_bridge_hypotheses=2,all_events=95,region_count=17,old_routes=14,legacy_component_count=len(before),components=before,components_if_bridges_hypothetically_exist=after,actual_new_route_verified=0,year_roundtrip_cases=8001,same_year_order_without_month_day=same_year,causal_graph_acyclic=True,actual_history_verified=0,source_sha256=source_info,production_authorization=False,calendar_day_count_change_approved=False))
