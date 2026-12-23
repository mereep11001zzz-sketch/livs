"""Artificial action/state contract fixture; not a game engine or human physiology model."""
from copy import deepcopy
from pathlib import Path
import json,hashlib,csv
P=Path(__file__).parent
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def req(ok,reason):
    if not ok:raise ValueError(reason)
def initial():
    return {'world_min':0,'motion_s':0,'participants':2,'actors':{
        'A':{'force_n':100,'grip_mm':100,'fatigue':0,'caution':0,'knowledge':{},'memory':[]},
        'B':{'force_n':40,'grip_mm':100,'fatigue':0,'caution':0,'knowledge':{},'memory':[]},
        'C':{'force_n':100,'grip_mm':100,'fatigue':0,'caution':1,'knowledge':{},'memory':[]}},
        'objects':{'box':{'mass_kg':8,'grip_mm':70,'rolling_n':20,'location':'floor','visible_to':['A','B','C']},
                   'unseen-vase':{'mass_kg':8,'grip_mm':70,'rolling_n':20,'location':'floor','visible_to':['A','B','C']},
                   'concealed':{'mass_kg':3,'grip_mm':55,'rolling_n':10,'location':'closet','visible_to':[]}},
        'actions':{},'cart_lock':None,'object_locks':{},'alerts':[]}
def capacity(a):return a['force_n']*max(0,1-a['fatigue']/100)
# Only synthetic scalar force and grip constraints, not a calibrated force/pose/transport model.
def allowed(a,o,path):
    if path not in ('carry','cart'):return False
    return o['grip_mm']<=a['grip_mm'] and (o['mass_kg']*9.81 if path=='carry' else o['rolling_n'])<=capacity(a)
def choose(s,actor,obj):
    a=s['actors'][actor];o=a['knowledge'].get(obj)
    if not o:return 'observe'
    if a['caution']:order=('cart','carry')
    else:order=('carry','cart')
    for path in order:
        if allowed(a,o,path) and (path!='cart' or s['cart_lock'] is None):return path
    return 'alternative'
shape={'carry':({'hands','legs'},35,3,4),'cart':({'hands','legs'},30,4,1),'talk':({'mouth'},30,2,0),'inspect':({'eyes'},70,2,0),'grasp':({'hands'},10,1,0)}
def can_start(s,actor,kind):
    parts,attention,_,_=shape[kind]
    existing=[a for a in s['actions'].values() if a['actor']==actor]
    req(not any(parts.intersection(shape[x['kind']][0]) for x in existing),'body-part conflict')
    req(attention+sum(shape[x['kind']][1] for x in existing)<=100,'attention conflict')
def release(s,aid):
    a=s['actions'].pop(aid)
    if a['kind'] in ('carry','cart'):
        del s['object_locks'][a['object']]
        if a['kind']=='cart':s['cart_lock']=None
    return a
def step(s):
    req(s['participants']>0,'world paused')
    s['world_min']+=1;s['motion_s']+=5
    for aid in sorted(list(s['actions'])):
        a=s['actions'][aid];who=s['actors'][a['actor']];kind=a['kind']
        if kind in ('carry','cart') and not allowed(who,s['objects'][a['object']],kind):
            release(s,aid);who['memory'].append({'event':'capacity_failed','action':aid});continue
        _,_,_,fat=shape[kind];who['fatigue']=min(100,who['fatigue']+fat);a['elapsed']+=1
        if a['elapsed']>=shape[kind][2]:
            if kind in ('carry','cart'):
                s['objects'][a['object']]['location']=a['destination']
                who['memory'].append({'event':'completed','object':a['object'],'destination':a['destination']})
            release(s,aid)
def apply(s,c):
    k=c['kind']
    if k=='observe':
        a=s['actors'][c['actor']];o=s['objects'][c['object']]
        req(c['actor'] in o['visible_to'],'not perceived')
        a['knowledge'][c['object']]={i:o[i] for i in ('mass_kg','grip_mm','rolling_n','location')}
        a['memory'].append({'event':'observed','object':c['object']})
    elif k=='begin':
        a=c['actor'];kind=c['action'];aid=c['id_action'];req(aid not in s['actions'],'active ID');req(c['mode'] in ('direct','delegated'),'mode')
        can_start(s,a,kind)
        row={'actor':a,'kind':kind,'elapsed':0}
        if kind in ('carry','cart'):
            o=c['object'];req(o not in s['object_locks'],'object reserved')
            req(a in s['objects'][o]['visible_to'],'not perceived')
            req(allowed(s['actors'][a],s['objects'][o],kind),'physical constraint')
            req(kind!='cart' or s['cart_lock'] is None,'cart reserved')
            req(c['destination'] in ('shelf','table'),'destination not supported')
            s['object_locks'][o]=aid
            if kind=='cart':s['cart_lock']=aid
            row.update(object=o,destination=c['destination'])
        s['actions'][aid]=row
    elif k=='cancel':
        req(c['actor']==s['actions'][c['id_action']]['actor'],'ownership')
        release(s,c['id_action']);s['actors'][c['actor']]['memory'].append({'event':'cancelled','action':c['id_action']})
    elif k=='tick':step(s)
    elif k=='skip':
        req(c['consented']==s['participants'] and s['participants']>0,'skip consent')
        req(1<=c['ticks']<=100,'ticks')
        for _ in range(c['ticks']):
            if c.get('important_boundary') is not None and s['world_min']+1>=c['important_boundary']:
                s['alerts'].append('important boundary');break
            step(s)
    elif k=='participants':req(0<=c['count']<=2,'participants');s['participants']=c['count']
    else:raise ValueError('unknown command')
class Ledger:
    def __init__(self,s=None):self.initial=deepcopy(s if s is not None else initial());self.state=deepcopy(self.initial);self.log=[];self.seen={}
    def execute(self,cmd_id,rev,c):
        key=digest(c)
        if cmd_id in self.seen:
            req(self.seen[cmd_id]==key,'same ID different intent');return 'duplicate'
        req(rev==len(self.log),'stale revision')
        trial=deepcopy(self.state);apply(trial,c)
        self.state=trial;self.seen[cmd_id]=key;self.log.append({'id':cmd_id,'seq':rev+1,'intent':deepcopy(c),'after':digest(trial)})
        return 'committed'
    def do(self,c):return self.execute('e'+str(len(self.log)+1),len(self.log),c)
    def snapshot(self):return {'initial':self.initial,'state':self.state,'log':self.log,'seen':self.seen}
    @staticmethod
    def load(data):
        r=Ledger(data['initial'])
        for rec in data['log']:
            r.execute(rec['id'],rec['seq']-1,rec['intent'])
            req(r.log[-1]['after']==rec['after'],'replay mismatch')
        req(r.state==data['state'] and r.seen==data['seen'],'snapshot inconsistent')
        return r
def obs(x,a='A',o='box'):x.do({'kind':'observe','actor':a,'object':o})
def start(x,a='A',path='carry',o='box',id='act',mode='direct'):
    x.do({'kind':'begin','actor':a,'action':path,'object':o,'id_action':id,'mode':mode,'destination':'shelf'})
def ticks(x,n):
    for _ in range(n):x.do({'kind':'tick'})
def reject(x,c,reason):
    before=digest(x.snapshot())
    try:x.do(c)
    except ValueError as e:
        assert reason in str(e),(e,reason)
        assert digest(x.snapshot())==before
        return True
    raise AssertionError(reason)
checks=[];cases=[]
def check(id,condition,desc):
    assert bool(condition),id
    checks.append({'id':id,'pass':True,'evidence':desc})
# same object, three individuals
x=Ledger()
for a in ['A','B','C']:obs(x,a)
for a in ['A','B','C']:
    cases.append({'case':a,'force_n':x.state['actors'][a]['force_n'],'caution':x.state['actors'][a]['caution'],'choice':choose(x.state,a,'box')})
check('AC01',[r['choice'] for r in cases]==['carry','cart','cart'],'same object, body difference and preference difference')
check('AC02',choose(x.state,'A','unseen-vase')=='observe','unknown identity requires observation')
obs(x,'A','unseen-vase');check('AC03',choose(x.state,'A','unseen-vase')=='carry','new object with same known affordances reuses same action')
check('AC04',reject(x,{'kind':'observe','actor':'A','object':'concealed'},'not perceived') and choose(x.state,'A','concealed')=='observe','no omniscient observation')
check('AC05',reject(x,{'kind':'begin','actor':'B','action':'carry','object':'box','id_action':'b','mode':'direct','destination':'shelf'},'physical constraint'),'direct input cannot override physical constraint')
start(x);check('AC06',reject(x,{'kind':'begin','actor':'B','action':'cart','object':'box','id_action':'b','mode':'delegated','destination':'shelf'},'object reserved'),'one object reserved at once')
check('AC07',reject(x,{'kind':'begin','actor':'A','action':'grasp','id_action':'gr','mode':'direct'},'body-part conflict'),'same hand resource cannot be reserved')
check('AC08',reject(x,{'kind':'begin','actor':'A','action':'inspect','id_action':'i','mode':'direct'},'attention conflict'),'excess attention blocks concurrency')
start(x,path='talk',id='t');check('AC09',len(x.state['actions'])==2,'carry+talk compatible')
ticks(x,2);check('AC10',x.state['world_min']==2 and x.state['motion_s']==10,'two actions advance world clock once')
check('AC11',x.state['objects']['box']['location']=='floor' and 't' not in x.state['actions'],'no completion until required steps')
ticks(x,1);check('AC12',x.state['objects']['box']['location']=='shelf' and not x.state['object_locks'] and not x.state['actions'],'one object changes location and reservation releases')
check('AC13',not any(a.get('object')=='box' for a in x.state['actors']['B']['memory'] if a['event']=='completed'),'other actor not given completed-event knowledge')
trace=x.snapshot()
y=Ledger();start(y);ticks(y,1);fat=y.state['actors']['A']['fatigue'];y.do({'kind':'cancel','actor':'A','id_action':'act'})
check('AC14',fat==4 and y.state['actors']['A']['fatigue']==fat and y.state['objects']['box']['location']=='floor' and not y.state['object_locks'],'interruption retains work already spent and releases reservation')
d=Ledger();start(d,mode='direct');ticks(d,3);e=Ledger();start(e,mode='delegated');ticks(e,3)
check('AC15',d.state==e.state,'same physical rules for direct/delegated')
# stale observation gives a failed attempt, not a secretly successful action
s=initial();s['actors']['B']['knowledge']['box']={'mass_kg':3,'grip_mm':70,'rolling_n':20,'location':'floor'}
z=Ledger(s);check('AC16',choose(z.state,'B','box')=='carry','stale knowledge can select infeasible plan')
check('AC17',reject(z,{'kind':'begin','actor':'B','action':'carry','object':'box','id_action':'act','mode':'delegated','destination':'shelf'},'physical constraint'),'actual state must reject stale plan')
obs(z,'B');check('AC18',choose(z.state,'B','box')=='cart','observing leads to alternative plan')
start(z,'B','cart',id='cart1');check('AC19',reject(z,{'kind':'begin','actor':'C','action':'cart','object':'unseen-vase','id_action':'cart2','mode':'delegated','destination':'table'},'cart reserved'),'shared cart cannot be used twice')
ticks(z,4);check('AC20',z.state['objects']['box']['location']=='shelf' and z.state['cart_lock'] is None,'cart adapts to body; releases lock')
u=Ledger();check('AC21',reject(u,{'kind':'skip','consented':1,'ticks':3},'skip consent'),'multiplayer skip requires all participants')
start(u);u.do({'kind':'skip','consented':2,'ticks':3});v=Ledger();start(v);ticks(v,3);
check('AC22',u.state==v.state,'same ticks/skip aggregate state')
w=Ledger();start(w);w.do({'kind':'skip','consented':2,'ticks':4,'important_boundary':2})
check('AC23',w.state['world_min']==1 and w.state['alerts'] and w.state['objects']['box']['location']=='floor','important event breaks skip before boundary')
w.do({'kind':'participants','count':0});check('AC24',reject(w,{'kind':'tick'},'world paused'),'world paused when nobody playing')
snap=json.loads(json.dumps(w.snapshot()));reopened=Ledger.load(snap)
check('AC25',digest(reopened.snapshot())==digest(snap),'reopen/replay with active action and paused clock')
cmd={'kind':'participants','count':2};rev=len(w.log);w.execute('rejoin',rev,cmd);before=digest(w.snapshot())
check('AC26',w.execute('rejoin',rev,cmd)=='duplicate' and digest(w.snapshot())==before,'duplicate command ignored')
try:w.execute('rejoin',rev,{'kind':'participants','count':1})
except ValueError as e:check('AC27','same ID different' in str(e),'same ID with different intent rejected')
else:raise AssertionError('AC27')
try:w.execute('old',rev,{'kind':'tick'})
except ValueError as e:check('AC28','stale revision' in str(e),'stale write rejected')
else:raise AssertionError('AC28')
# declining capacity after work on a marginal synthetic actor: no teleportation or erased effort
s=initial();s['actors']['A']['force_n']=81;k=Ledger(s);start(k);ticks(k,2)
check('AC29',k.state['objects']['box']['location']=='floor' and k.state['actors']['A']['fatigue']==4 and not k.state['actions'],'mid-action capacity failure preserves fatigue')
bad=deepcopy(snap);bad['state']['world_min']+=1
try:Ledger.load(bad)
except ValueError as e:check('AC30','snapshot inconsistent' in str(e),'tampered snapshot fails replay reconciliation')
else:raise AssertionError('AC30')
ticks(w,2);check('AC31',w.state['world_min']==3 and w.state['objects']['box']['location']=='shelf' and not w.state['actions'],'resume after pause completes once')
res={'scope':'Artificial action ledger; not LIVS game or AI performance','pass':len(checks),'total':len(checks),'checks':checks,'cases':cases,'example_final_state':trace['state']}
(P/'result.json').write_text(json.dumps(res,indent=2)+'\n')
(P/'sample-trace.json').write_text(json.dumps(trace,indent=2)+'\n')
(P/'paused-snapshot.json').write_text(json.dumps(snap,indent=2)+'\n')
with (P/'cases.csv').open('w') as fp:
    wr=csv.DictWriter(fp,fieldnames=cases[0]);wr.writeheader();wr.writerows(cases)
print(len(checks),'/',len(checks),'checks')
