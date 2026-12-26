from pathlib import Path
import json,gzip
D=Path(__file__).parent
i=json.loads((D/'culture-input.json').read_text());p={x['id']:x for x in json.loads((D/'leisure-W96-input.json').read_text())};z=json.loads(gzip.decompress((D/'zone-culture-surveys.json.gz').read_bytes()))
checks=[]
def ck(k,v):assert v,k;checks.append(k)
for x in z:
    ck(x['id']+' W96 preservation',x['pop']==p[x['id']]['pop'] and x['demand_14d']==p[x['id']]['demand'] and x['prior_W96_service_ceiling']==p[x['id']]['prior_commercial_ceiling'])
    for s,v in x['category_scenarios'].items():ck(x['id']+' '+s+' split',len(v)==6 and sum(v.values())==x['demand_14d'] and all(q>=0 for q in v.values()))
    ck(x['id']+' no invented availability',all(x[k] is None for k in ['actual_facilities','actual_visitor_count','actual_cultural_preference','actual_venue_capacity']))
for c in i['countries']:ck(c['id']+' national total',sum(x['demand_14d'] for x in z if x['country']==c['id'])==c['leisure_demand'])
# Toy event, exhibition and club. No real venue or actual artwork.
venue={'capacity':3,'confirmed':set(),'arrived':set(),'open':True,'slots':{}}
events={};wallet={'A':1200,'B':500,'C':1000,'D':700};org=0;works={};participants={}
def once(e,f):
    if e in events:return events[e]
    v=f();events[e]=v;return v
def book(e,u,fee=300,permitted=True):
    def f():
        global org
        if not permitted or not venue['open'] or u in venue['confirmed'] or wallet[u]<fee or len(venue['confirmed'])>=venue['capacity']:return False
        venue['confirmed'].add(u);wallet[u]-=fee;org+=fee;return True
    return once(e,f)
def arrival(u,route=True):
    if not route or not venue['open'] or u not in venue['confirmed'] or u in venue['arrived']:return False
    venue['arrived'].add(u);return True
def cancel(e,u,fee=300):
    def f():
        global org
        if u not in venue['confirmed'] or u in venue['arrived']:return False
        venue['confirmed'].remove(u);wallet[u]+=fee;org-=fee;return True
    return once(e,f)
def room(slot,activity):
    if slot in venue['slots']:return False
    venue['slots'][slot]=activity;return True
def create(id,author,licence):
    if id in works:return False
    works[id]={'author':author,'licence':licence,'version':1,'published':False};return True
def publish(id,author):
    if works[id]['author']!=author:return False
    works[id]['published']=True;return True
def display(id,rights):
    return works[id]['published'] and rights in works[id]['licence']
f0=len(checks)
ck('room reservation',room('evening','exhibition'))
ck('same room time conflict',not room('evening','sports'))
ck('alternate time',room('morning','sports'))
ck('ticket approval',not book('b0','A',permitted=False))
ck('ticket A',book('b1','A'))
ck('ticket replay',book('b1','A') and wallet['A']==900)
ck('ticket B',book('b2','B'))
ck('ticket C',book('b3','C'))
ck('capacity reached',not book('b4','D'))
ck('booking is not attendance',len(venue['arrived'])==0)
ck('route closed not attendance',not arrival('B',route=False))
ck('actual arrival A',arrival('A'))
ck('repeat attendance rejected',not arrival('A'))
ck('refund not for attended ticket',not cancel('c0','A'))
ck('B cancellation',cancel('c1','B') and wallet['B']==500)
ck('cancellation replay once',cancel('c1','B') and wallet['B']==500)
ck('new alternative reservation',book('b5','D'))
ck('new visitor actual attendance',arrival('D'))
ck('funds balance',sum(wallet.values())+org==3400)
ck('work identity',create('work-1','A',{'gallery','private'}))
ck('no duplicate work ID',not create('work-1','B',{'all'}))
ck('unpublished no display',not display('work-1','gallery'))
ck('non-author publication denied',not publish('work-1','B'))
ck('author publication',publish('work-1','A'))
ck('authorized display',display('work-1','gallery'))
ck('unlicensed reuse denied',not display('work-1','commercial'))
participants['A']={'sport_skill':2,'practice':0,'attended':False}
ck('watching does not grant skill',participants['A']['sport_skill']==2)
participants['A']['attended']=True;participants['A']['practice']=1
ck('practice and qualification distinct',participants['A']['practice']==1 and participants['A']['sport_skill']==2)
venue['open']=False
ck('closed venue denies arrival',not arrival('C'))
ck('attendance and reservation histories different',venue['confirmed']=={'A','C','D'} and venue['arrived']=={'A','D'})
res={'status':'design comparison and fictional event fixture only','zone_checks':528*5,'country_checks':172,'fixture_count':len(checks)-f0,'fixture_checks':checks[f0:],'total_checks':len(checks),'actual_venues_or_works':False,'game_implementation':False}
(D/'validation.json').write_text(json.dumps(res,ensure_ascii=False,indent=2)+'\n');print(res)
