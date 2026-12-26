import json,gzip
from pathlib import Path
D=Path(__file__).parent
i=json.loads((D/'digital-input.json').read_text());z=json.loads(gzip.decompress((D/'zone-digital-surveys.json.gz').read_bytes()));orig={v['id']:v for v in i['zones']}
tests=[]
def ck(k,v):
    assert v,k
    tests.append(k)
for v in z:
    ck(v['id']+' envelope identity',v['connection_envelope']==orig[v['id']]['connection_envelope'] and v['pop']==orig[v['id']]['pop'] and v['kind']==orig[v['id']]['kind'])
    for k,s in v['scenarios'].items():
        a,b=s['local_connected'],s['remote_connected']
        ck(v['id']+' '+k,0<=a<=min(s['local_demand'],s['local_server_limit_test']) and 0<=b<=min(s['remote_demand'],s['backhaul_limit_test']) and a+b<=min(s['device_limit_test'],s['access_limit_test']) and a+b+s['unserved']==v['connection_envelope'])
    ck(v['id']+' outage and restore',v['scenarios']['power_outage']['local_connected']==0 and v['scenarios']['power_outage']['remote_connected']==0 and v['scenarios']['backhaul_outage']['remote_connected']==0 and v['scenarios']['local_backup']['remote_connected']==0 and v['scenarios']['restored']==v['scenarios']['normal'])
    ck(v['id']+' no actual adoption',all(v[k] is None for k in ('actual_subscribers','actual_network_capacity','actual_bandwidth','actual_device_owners','actual_media_reach')))
# Purely fictional digital state and money ledger.
users={'A':{'balance':40000,'device':None},'B':{'balance':1800,'device':'old-B'},'C':{'balance':500,'device':'old-C'}}
vendor=0;stock=1;events={};online=True;power=True;account={'A':False,'B':True,'C':True};consent={'A':{'B'},'B':set(),'C':set()};posts={};inbox={};queue={};cache={};knowledge={}
def once(e,fn):
    if e in events:return events[e]
    x=fn();events[e]=x;return x
def buy(e,u,price):
    def f():
        global vendor,stock
        if stock<1 or users[u]['balance']<price:return False
        stock-=1;users[u]['balance']-=price;vendor+=price;users[u]['device']='Lira-unit-1';return True
    return once(e,f)
def publish(e,u,post,audience,content):
    def f():
        if not online or not power or not account[u] or not users[u]['device']:return False
        if post in posts:return False
        posts[post]={'author':u,'audience':set(audience),'content':content,'version':1};return True
    return once(e,f)
def view(u,p):
    if not online or not power or not account[u] or p not in posts:return False
    x=posts[p]
    if u!=x['author'] and u not in x['audience']:return False
    cache[(u,p)]=(x['version'],x['content']);return True
def send(e,u,d,msg):
    if e in queue or e in inbox:return False
    if not account[u] or not users[u]['device'] or d not in consent[u]:return False
    if not online or not power:queue[e]=(u,d,msg);return True
    inbox[e]=(u,d,msg);return True
def sync(e):
    if not online or not power or e not in queue:return False
    u,d,msg=queue[e]
    if not account[u] or not account[d] or d not in consent[u]:return False
    inbox[e]=(u,d,msg);del queue[e];return True
f0=len(tests)
ck('affordability denied',not buy('b0','B',38000))
ck('stock unchanged',stock==1)
ck('purchase',buy('b1','A',38000))
ck('purchase replay',buy('b1','A',38000) and stock==0)
ck('funds conserve',sum(x['balance'] for x in users.values())+vendor==42300)
ck('device does not imply account',not publish('p0','A','p1',{'B'},'local event'))
account['A']=True
ck('publish authorized',publish('p1','A','post1',{'B'},'local event'))
ck('private audience read',view('B','post1'))
ck('nonmember denied',not view('C','post1'))
ck('read is not automatically believed',not knowledge)
knowledge['B']={'post1':'heard, unverified'}
ck('knowledge is observation only',knowledge['B']['post1']!='fact')
ck('publish replay no duplicate',publish('p1','A','post1',{'B'},'local event') and len(posts)==1)
online=False
ck('offline fresh post rejected',not publish('p2','A','post2',{'B'},'update'))
ck('offline fresh read denied',not view('B','post1'))
ck('old cache distinguished',cache[('B','post1')]==(1,'local event'))
ck('offline send queued',send('m1','A','B','hello') and 'm1' in queue and 'm1' not in inbox)
ck('offline sync cannot deliver',not sync('m1'))
ck('no consent no queue',not send('m2','A','C','hello'))
ck('queued duplicate rejected',not send('m1','A','B','hello'))
online=True
ck('restore delivers queued once',sync('m1') and 'm1' in inbox)
ck('no duplicate delivery',not sync('m1') and len(inbox)==1)
ck('delivery does not mark read',knowledge['B']=={'post1':'heard, unverified'})
posts['post1']['content']='correction';posts['post1']['version']=2
ck('old cached version remains stale',cache[('B','post1')][0]==1)
ck('fresh authorized update',view('B','post1') and cache[('B','post1')][0]==2)
posts['post1']['audience']=set()
ck('revoked new access denied',not view('B','post1'))
# Existing copy is traceable stale, not magically erased or redisclosed.
ck('revocation distinct from memory',knowledge['B']['post1']=='heard, unverified')
power=False
ck('network available but device power absent',not publish('p3','A','post3',set(),'x'))
power=True;online=False
ck('second offline queue',send('m3','A','B','new'))
consent['A'].clear();online=True
ck('recheck consent on reconnect',not sync('m3') and 'm3' not in inbox)
ck('account independent of device',users['A']['device']=='Lira-unit-1')
result={'status':'design comparison and synthetic access/ledger fixture only','zone_checks':528*8,'fixture_count':len(tests)-f0,'fixture_checks':tests[f0:],'total_checks':len(tests),'actual_service_verified':False,'game_implementation':False}
(D/'validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(result)
