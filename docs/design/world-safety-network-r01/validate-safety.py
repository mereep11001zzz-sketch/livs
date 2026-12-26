import json,gzip,collections
from pathlib import Path
D=Path(__file__).parent
i=json.loads((D/'safety-input.json').read_text());z=json.loads(gzip.decompress((D/'zone-safety-surveys.json.gz').read_bytes()));h=json.loads((D/'emergency-W95-input.json').read_text());health={x['zone_id']:x for x in h}
routes=json.loads((D/'domestic-connectivity-review.json').read_text())
cklist=[]
def ck(k,v):
    assert v,k
    cklist.append(k)
for x in z:
    v=health[x['id']]
    ck(x['id']+' health continuity',x['medical_request_14d']==v['request_envelope']['emergency'] and x['medical_service_ceiling_W95']==v['service_ceiling']['emergency'])
    ck(x['id']+' no actual invented',all(x[k] is None for k in ['actual_fire_or_security_staff','actual_vehicles_or_facilities','actual_shelter_capacity','actual_response_time','natural_hazard_rate']) and not x['actual_operation_verified'])
    ck(x['id']+' context coverage', (x['terrain_survey_context'] is None)==(x['flags'] is None))
urban={x['hub'] for x in z if x['kind']=='urban'}
for scenario,info in routes.items():
    # Independent union-find comparison against BFS.
    p={v:v for v in urban}
    def root(a):
        while p[a]!=a:a=p[a]
        return a
    edges=[r for r in i['routes'] if scenario=='all_corridors_hypothetically_permitted' or r['domestic'] and (scenario=='domestic_road_sea' or r['mode']=='road')]
    for e in edges:p[root(e['a'])]=root(e['b'])
    groups=collections.defaultdict(set)
    for a in urban:groups[root(a)].add(a)
    actual={frozenset(g) for g in groups.values()}
    expected={frozenset(g) for g in info['groups']}
    ck(scenario+' independent components',actual==expected)
    ck(scenario+' every urban hub exactly once',sum(map(len,actual))==356)
    ck(scenario+' edge count',len(edges)==info['edge_count'])
    ck(scenario+' isolated count',sum(len(g)==1 for g in actual)==info['isolated_hubs'])
# Completely invented toy district. Model state transitions, not real emergency procedure.
events={};reports={};incidents={};crew={'A':{'district':'A','ready':True,'assignment':None},'B':{'district':'B','ready':True,'assignment':None},'C':{'district':'C','ready':True,'assignment':None}}
open_link={('A','B'):True,('A','C'):False};aid_approved={('A','B'):False};beds={'A':1,'B':1};shelter={'capacity':3,'occupants':set(),'reservations':set()};stock={'available':3,'transit':2,'used':0}
def once(eid,fn):
    if eid in events:return events[eid]
    result=fn();events[eid]=result;return result
def intake(id,incident,observed):
    if id in reports:return False
    reports[id]={'incident':incident,'observed':observed}
    incidents.setdefault(incident,{'status':'reported','crew':None,'handoff':False})
    return True
def assign(eid,case,k):
    def f():
        c=crew[k]; a=incidents[case]
        if a['crew'] or not c['ready'] or c['assignment']:return False
        if k!='A' and (not aid_approved.get(('A',k),False) or not open_link.get(('A',k),False)):return False
        c['assignment']=case;a['crew']=k;a['status']='assigned';return True
    return once(eid,f)
def arrive(case):
    a=incidents[case];k=a['crew']
    if not k or (k!='A' and not open_link.get(('A',k),False)):return False
    a['status']='arrived';return True
def handoff(eid,case,dest):
    def f():
        a=incidents[case]
        if a['status']!='arrived' or a['handoff'] or beds[dest]<=0:return False
        beds[dest]-=1;a['handoff']=True;a['status']='received';return True
    return once(eid,f)
def release(case):
    a=incidents[case]
    if not a['handoff']:return False
    crew[a['crew']]['assignment']=None;a['status']='completed';return True
def shelter_reserve(liv):
    if liv in shelter['occupants'] or liv in shelter['reservations'] or len(shelter['occupants'])+len(shelter['reservations'])>=shelter['capacity']:return False
    shelter['reservations'].add(liv);return True
def enter(liv):
    if liv not in shelter['reservations']:return False
    shelter['reservations'].remove(liv);shelter['occupants'].add(liv);return True
def supply(eid,n):
    def f():
        if n<=0 or n>stock['available']:return False
        stock['available']-=n;stock['used']+=n;return True
    return once(eid,f)
def delivery(eid,n):
    def f():
        if n<=0 or n>stock['transit']:return False
        stock['transit']-=n;stock['available']+=n;return True
    return once(eid,f)
f0=len(cklist)
ck('two reports one case 1',intake('r1','e1','witness statement'))
ck('two reports one case 2',intake('r2','e1','second statement'))
ck('not confirmed fact',len(incidents)==1 and incidents['e1']['status']=='reported')
ck('duplicate intake',not intake('r1','e1','witness statement'))
ck('another case',intake('r3','e2','request'))
ck('local crew allocated',assign('a1','e1','A'))
ck('assignment replay',assign('a1','e1','A') and crew['A']['assignment']=='e1')
ck('cannot allocate same crew twice',not assign('a2','e2','A'))
ck('no unapproved mutual aid',not assign('a3','e2','B'))
aid_approved[('A','B')]=True
ck('approved aid reserved',assign('a4','e2','B'))
ck('dispatch not arrival',incidents['e2']['status']=='assigned')
open_link[('A','B')]=False
ck('road interruption not arrival',not arrive('e2'))
ck('no receiving before arrival',not handoff('h0','e2','A'))
ck('local arrival',arrive('e1'))
ck('health acceptance',handoff('h1','e1','A'))
ck('receiving replay no duplicate bed',handoff('h1','e1','A') and beds['A']==0)
ck('crew remains busy until handoff',not release('e2'))
ck('local crew released',release('e1') and crew['A']['assignment'] is None)
open_link[('A','B')]=True
ck('reopened route allows arrival',arrive('e2'))
ck('full reception rejected',not handoff('h2','e2','A'))
ck('alternate receiving capacity',handoff('h3','e2','B') and beds['B']==0)
ck('alternative complete',release('e2'))
ck('shelter assignment',shelter_reserve('liv1'))
ck('not yet arrived',len(shelter['occupants'])==0)
ck('same individual no double allocation',not shelter_reserve('liv1'))
ck('two additional places',shelter_reserve('liv2') and shelter_reserve('liv3'))
ck('capacity rejects fourth',not shelter_reserve('liv4'))
ck('actual entry recorded',enter('liv1') and len(shelter['occupants'])==1)
ck('no unreserved entry',not enter('liv4'))
ck('in transit unavailable',not supply('s0',4))
ck('supply consumption',supply('s1',3))
ck('receipt confirmed',delivery('d1',2))
ck('receipt replay',delivery('d1',2) and stock['available']==2 and stock['transit']==0)
ck('recovery stock conservation',sum(stock.values())==5)
status={'status':'design graph and fictional state fixture only','zone_checks':528*3,'graph_checks':12,'fixture_checks':cklist[f0:],'fixture_count':len(cklist)-f0,'total_checks':len(cklist),'actual_capacity_verified':False,'game_implementation':False}
(D/'validation.json').write_text(json.dumps(status,ensure_ascii=False,indent=2)+'\n')
print(status)
