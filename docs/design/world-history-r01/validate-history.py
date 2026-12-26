from pathlib import Path
import json,hashlib,copy
P=Path(__file__).resolve().parent
src=P.parent/'world-civilization-r01/civilization-review.json'
a=json.loads((P/'history-review.json').read_text());s=json.loads(src.read_text())
assert hashlib.sha256(src.read_bytes()).hexdigest()==a['source_sha256']
n={x['id']:x for x in s['nodes']};regs=a['regions'];assert len(regs)==len(n)==17 and {x['region_id'] for x in regs}==set(n)
assert all(x['source_basin_id']==n[x['region_id']]['basin_id'] for x in regs)
def validate(a):
    es=a['events']+a['exchange_events']
    m={e['event_id']:e for e in es};assert len(m)==len(es)
    for e in es:
        assert e['status']=='draft' and e['time_relative_world_year']<=0
        for x in e['parents']:assert x in m and m[x]['time_relative_world_year']<e['time_relative_world_year']
    for r in a['regions']:
        assert len(r['event_ids'])==4 and all(m[e]['region_id']==r['region_id'] for e in r['event_ids'])
        ts=[m[e]['time_relative_world_year'] for e in r['event_ids']]
        assert ts==sorted(set(ts))
    first=min(e['time_relative_world_year'] for e in a['events'] if e['category']=='都市・地域制度')
    assert first==a['candidate_first_urban_year'] and a['approved_urban_history_world_year_range'][0]<=-first<=a['approved_urban_history_world_year_range'][1]
    assert a['calendar_days_per_world_year']==56 and a['absolute_calendar_epoch'] is None
    assert len(a['exchange_events'])==len(s['routes'])
    for e,k in zip(a['exchange_events'],s['routes']):
        assert e['regions']==[k['a'],k['b']] and e['grid_route_length_km']==k['length_km'] and not e['conditions_verified']
    p=a['periods']
    assert all(u['span'][1]==v['span'][0] for u,v in zip(p,p[1:])) and p[-1]['span'][1]==0
validate(a)
neg=[]
for label,modify in [('交流が両方の地域成立より先',lambda z:z['exchange_events'][0].update(time_relative_world_year=-7500)),('存在しない原因',lambda z:z['events'][1].update(parents=['MISSING'])),('採用済み扱い',lambda z:z['events'][0].update(status='adopted')),('通年暦の変更',lambda z:z.update(calendar_days_per_world_year=365)),('候補期間外の最初の都市',lambda z:z.update(candidate_first_urban_year=-10000)),('未検証交流の成立扱い',lambda z:z['exchange_events'][0].update(conditions_verified=True))]:
    b=copy.deepcopy(a);modify(b)
    try:validate(b)
    except AssertionError:neg.append(label)
    else:raise AssertionError('negative accepted: '+label)
r=dict(status='date and dependency design validation only',regions=len(regs),regional_events=len(a['events']),exchange_milestones=len(a['exchange_events']),first_urban_candidate_relative_world_year=a['candidate_first_urban_year'],approved_range=a['approved_urban_history_world_year_range'],negative_cases_rejected=neg,image_sha256=hashlib.sha256((P/'LIVS-WORLD-HISTORY-01.png').read_bytes()).hexdigest(),historical_facts_or_gameplay_verified=False)
(P/'validation.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(r)
