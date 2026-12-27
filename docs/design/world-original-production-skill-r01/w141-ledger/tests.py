import json,math,random,tempfile,concurrent.futures as cf,multiprocessing as mp,sqlite3,copy,hashlib
from pathlib import Path
import door_ledger as d
P=Path(__file__).resolve().parent;A,B,AYA,REN,SORA,TOMO=d.A,d.B,d.AYA,d.REN,d.SORA,d.TOMO
checks={};details={}
def ck(k,v,extra=None):
 checks[k]=bool(v)
 if extra is not None:details[k]=extra
 assert v,k
def command(rid,actor,k,p,t=0):return d.cmd(rid,actor,k,p,t)
def angle(r,actor,did,target,rev,t=0):return command(r,actor,'set_door_angle',{'door_id':did,'target_deg':target,'expected_revision':rev},t)
def lock(r,a,did,v,rev):return command(r,a,'set_door_lock',{'door_id':did,'locked':v,'expected_revision':rev})
def grant(r,a,did,g,rev,on=True):return command(r,a,'grant_door' if on else 'revoke_door',{'door_id':did,'grantee':g,'expected_revision':rev})
def obs(r,oid,x,y,rad,actor=AYA):return command(r,actor,'place_obstacle',{'obstacle_id':oid,'east_mm':x,'north_mm':y,'radius_mm':rad})
def rem(r,oid):return command(r,AYA,'remove_obstacle',{'obstacle_id':oid})
def yes(db,c):return d.submit(db,c)['status']=='accepted'
def same_denial(db,c,reason):
 b=d.verify(db);r=d.submit(db,c);a=d.verify(db)
 return r['status']=='denied' and r['reason']==reason and b['state_hash']==a['state_hash'] and a['seq']==b['seq']+1
def raises(fn,reason=None):
 try:fn()
 except d.LedgerError as e:return reason is None or reason in str(e)
 return False
def st(db):return d.verify(db)['state']['doors']
def crash(db,c,p):d.submit(db,c,crash_point=p)
def race(db,commands):
 import threading
 barrier=threading.Barrier(len(commands))
 def f(c0):barrier.wait();return d.submit(db,c0)
 with cf.ThreadPoolExecutor(max_workers=len(commands)) as ex:return list(ex.map(f,commands))
# Independent polygon distance instead of local clipping and continuous extrema.
def polygon_distance(x,y,theta):
 ca=math.cos(theta);sa=math.sin(theta)
 v=[(u*ca-v*sa,u*sa+v*ca) for u,v in ((0,-.02),(.95,-.02),(.95,.02),(0,.02))]
 inside=True;dist=10.
 for a,b in zip(v,v[1:]+v[:1]):
  dx=b[0]-a[0];dy=b[1]-a[1];px=x-a[0];py=y-a[1]
  if dx*py-dy*px<0:inside=False
  t=max(0,min(1,(dx*px+dy*py)/(dx*dx+dy*dy)))
  dist=min(dist,math.hypot(px-t*dx,py-t*dy))
 return 0. if inside else dist
def independent_oracle(x,y,r,deg0,deg1):
 a,b=sorted(map(math.radians,(deg0,deg1)));R=math.hypot(.95,.02)
 for k in range(7):
  N=max(1,math.ceil((b-a)/math.radians(1./(4**k))));step=(b-a)/N
  mn=min(polygon_distance(x,y,a+i*step) for i in range(N+1))
  if mn<=r+1e-9:return True,True,mn
  # maximum travel of any rectangle point to nearest sample <= R*step/2.
  if mn-R*step/2>r+1e-9:return False,True,mn
 return None,False,mn
def run():
 with tempfile.TemporaryDirectory(prefix='w141-door-') as td:
  T=Path(td)
  def new(n):
   f=T/(n+'.sqlite');d.create(f);return f
  db=new('normal')
  ck('D01',d.fx['id']=='FX01' and d.SEED['actors']==d.base.FIXTURE['seed']['actors'] and len(d.SEED['actors'])==8 and A!=B and d.SEED['doors'][A]['design_id']==d.SEED['doors'][B]['design_id']=='FX01')
  ck('D02',math.dist(d.marker_native(0),[.95,0,0])<1e-9 and math.dist(d.marker_native(90),[0,0,-.95])<1e-9 and math.dist(d.marker_native(45),[.95/math.sqrt(2),0,-.95/math.sqrt(2)])<1e-9 and yes(db,angle('open',AYA,A,90,0)) and st(db)[A]['angle_deg']==90 and st(db)[B]['angle_deg']==0 and yes(db,angle('close',AYA,A,0,1)) and st(db)[A]['angle_deg']==0)
  ck('D03',same_denial(db,angle('unauthB',AYA,B,90,0),'door_permission_denied') and same_denial(db,angle('unauthA',TOMO,A,90,2),'door_permission_denied') and yes(db,angle('openA2',REN,A,90,2)) and st(db)[A]['angle_deg']==90 and st(db)[B]['angle_deg']==0)
  # Preserve sample state explicitly for root static inspection.
  sample=d.verify(db);(P/'A-open-B-closed-state.json').write_text(json.dumps(sample,ensure_ascii=False,indent=2)+'\n')
  b=new('sweep')
  ok=yes(b,obs('place','block-mid',450,450,50))
  endpoints=d.min_sweep_distance(.45,.45,0,0)>.05 and d.min_sweep_distance(.45,.45,90,90)>.05
  ck('D04',ok and endpoints and same_denial(b,angle('blocked',AYA,A,90,0),'door_contact') and st(b)[A]['angle_deg']==0 and yes(b,angle('other',SORA,B,90,0)) and st(b)[B]['angle_deg']==90)
  ck('D05',yes(b,rem('remove','block-mid')) and yes(b,angle('opened',AYA,A,90,0)) and yes(b,obs('replace','block-mid',450,450,50)) and same_denial(b,angle('block-close',AYA,A,0,1),'door_contact') and yes(b,rem('remove2','block-mid')) and yes(b,angle('closed',AYA,A,0,1)))
  tangent=d.min_sweep_distance(.5,.07,0,0);outside=d.min_sweep_distance(.5,.071,0,0);thick=d.min_sweep_distance(.5,.03,0,0)
  ck('D06',abs(tangent-.05)<1e-9 and outside>.05+1e-9 and thick<.015 and .03>.015,{'tangent_m':tangent,'one_mm_outside_m':outside,'thickness_distance_m':thick})
  b=new('lock')
  ck('D07',yes(b,lock('lock',AYA,A,True,0)) and same_denial(b,angle('locked',REN,A,90,1),'door_locked') and same_denial(b,lock('unauth-unlock',REN,A,False,1),'door_owner_required') and yes(b,lock('unlock',AYA,A,False,1)) and yes(b,grant('grant',AYA,A,TOMO,2)) and yes(b,angle('granted',TOMO,A,90,3)) and yes(b,grant('revoke',AYA,A,TOMO,4,False)) and same_denial(b,angle('revoked',TOMO,A,0,5),'door_permission_denied') and same_denial(b,angle('stale',AYA,A,0,4),'stale_or_invalid_revision'))
  b=new('retry');c=angle('same',AYA,A,45,0);r=d.submit(b,c);before=d.verify(b);rr=d.submit(b,c);bad=copy.deepcopy(c);bad['payload']['target_deg']=90
  ck('D08',r==rr and before==d.verify(b) and raises(lambda:d.submit(b,bad),'idempotency_key_conflict'))
  b=new('dups');c=angle('same',AYA,A,90,0);rr=race(b,[c]*8)
  dup=len({d.base.canonical(x) for x in rr})==1 and d.verify(b)['seq']==1 and st(b)[A]['revision']==1
  b=new('race');rr=race(b,[angle('r1',AYA,A,90,0),angle('r2',REN,A,45,0)])
  ck('D09',dup and sorted(x['status'] for x in rr)==['accepted','denied'] and st(b)[A]['revision']==1 and st(b)[B]['angle_deg']==0,{'winner':next(x['request_id'] for x in rr if x['status']=='accepted')})
  b=new('two');rr=race(b,[angle('x',AYA,A,90,0),angle('y',SORA,B,45,0)])
  ck('D10',all(r['status']=='accepted' for r in rr) and st(b)[A]['angle_deg']==90 and st(b)[B]['angle_deg']==45 and st(b)[A]['revision']==st(b)[B]['revision']==1)
  death=[]
  for point,committed in [('after_append',False),('after_projection',False),('after_commit',True)]:
   b=new(point);c=angle('door-crash',AYA,A,90,0);p=mp.Process(target=crash,args=(b,c,point));p.start();p.join(10);assert not p.is_alive()
   after=d.verify(b);r=d.submit(b,c);end=d.verify(b)
   death.append(dict(point=point,exitcode=p.exitcode,after_seq=after['seq'],after_angle=after['state']['doors'][A]['angle_deg'],retry_seq=end['seq'],retry_angle=end['state']['doors'][A]['angle_deg'],result=r['status']))
   assert p.exitcode=={'after_append':71,'after_projection':72,'after_commit':73}[point]
   assert after['seq']==int(committed) and after['state']['doors'][A]['angle_deg']==(90 if committed else 0) and end['seq']==1 and end['state']['doors'][A]['angle_deg']==90 and end['state']['doors'][B]['angle_deg']==0
  ck('D11',all(x['after_seq']==0 and x['retry_seq']==1 for x in death[:2]),death[:2])
  ck('D12',death[2]['after_seq']==1 and death[2]['retry_seq']==1,death[2])
  b=new('persist');assert yes(b,grant('g',AYA,A,TOMO,0)) and yes(b,angle('a',TOMO,A,45,1)) and yes(b,obs('o','persistent',450,700,40)) and yes(b,lock('l',SORA,B,True,0))
  state=d.verify(b);anchor=d.anchor(b);sql=sqlite3.connect(b);sql.row_factory=sqlite3.Row;rows=[dict(x) for x in sql.execute('SELECT * FROM events ORDER BY seq')];sql.close()
  s=copy.deepcopy(d.SEED);prev=d.base.GENESIS;last=-1
  for i,x in enumerate(rows,1):
   c=json.loads(x['command']);result=json.loads(x['result']);s,ex=d.apply(s,c,last)
   if ex['status']=='accepted':last=c['now_min']
   ex.update(seq=i,request_id=x['request_id']);assert ex==result and x['previous_hash']==prev
   prev=d.base.event_digest(i,x['request_id'],x['cmd_hash'],prev,result,d.base.sha(s));assert prev==x['event_hash']
  ck('D13',s==state['state'] and d.base.sha(s)==state['state_hash'] and prev==anchor['head_hash'] and d.verify(b,anchor)==state and s['doors'][A]['angle_deg']==45 and s['doors'][B]['locked'] and s['obstacles']['persistent']['enabled'] and TOMO in s['doors'][A]['grants'])
  with open(P/'sample-events.jsonl','w') as f:
   for r in rows:f.write(d.base.canonical(r)+'\n')
  (P/'sample-state.json').write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n');(P/'sample-anchor.json').write_text(json.dumps(anchor,indent=2)+'\n')
  q=sqlite3.connect(b);bad=copy.deepcopy(state['state']);bad['doors'][A]['angle_deg']=0;q.execute('UPDATE projection SET state=?,state_hash=? WHERE id=1',(d.base.canonical(bad),d.base.sha(bad)));q.commit();q.close()
  ck('D14',raises(lambda:d.verify(b),'projection_replay_mismatch'))
  rng=random.Random(141950);geom=[]
  for i in range(200):
   x=rng.uniform(-.4,1.3);y=rng.uniform(-.4,1.3);rad=rng.uniform(.005,.12);a=rng.randrange(91);b=rng.randrange(91)
   actual=d.min_sweep_distance(x,y,a,b)<=rad+1e-9
   expected,certified,mn=independent_oracle(x,y,rad,a,b)
   assert certified and expected==actual,(i,x,y,rad,a,b,actual,expected)
   geom.append(dict(case=i,x=x,y=y,radius=rad,from_deg=a,to_deg=b,analytic_blocked=actual,polygon_oracle_blocked=expected,certified=certified,sample_min_distance=mn))
  ck('D15',len(geom)==200 and all(x['certified'] for x in geom),{'blocked':sum(x['analytic_blocked'] for x in geom),'clear':sum(not x['analytic_blocked'] for x in geom),'unresolved':0})
  import csv
  with open(P/'geometry-heldout.csv','w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(geom[0]));w.writeheader();w.writerows(geom)
  b=new('legacy');asset=next(iter(d.SEED['assets']));lot=next(iter(d.SEED['lots']));before=st(b)
  ck('D16',yes(b,command('legacy-res',AYA,'reserve',{'reservation_id':'legacy','asset_id':asset,'start':10,'end':20})) and yes(b,command('legacy-eat',AYA,'consume',{'lot_id':lot,'owner':SORA,'quantity':10})) and st(b)==before and d.verify(b)['state']['lots'][lot]['consumed']==10)
  b=new('invalid')
  ck('D17',same_denial(b,angle('bad-angle',AYA,A,90.0,0),'invalid_angle') and same_denial(b,angle('bad-rev',AYA,A,90,True),'stale_or_invalid_revision') and same_denial(b,angle('bad-id',AYA,'unknown',90,0),'unknown_door_id') and same_denial(b,obs('penetration','bad',500,0,10),'obstacle_on_current_leaf') and not d.verify(b)['state']['obstacles'])
  x=angle('wrongworld',AYA,A,90,0);x['world_id']='wrong';w=same_denial(b,x,'scope_mismatch');x=angle('wrongbranch',AYA,A,90,0);x['branch_id']='wrong';br=same_denial(b,x,'scope_mismatch')
  ck('D18',w and br and same_denial(b,angle('futuredenied',TOMO,A,90,0,99999),'door_permission_denied') and yes(b,angle('earlier-valid',AYA,A,90,0,1)) and d.verify(b)['last_now_min']==1)
  b=new('heldout');rng=random.Random(14105);expected=copy.deepcopy(d.SEED['doors']);hh=[]
  for i in range(80):
   did=rng.choice([A,B]);a=rng.choice([AYA,REN,SORA,TOMO]);v=expected[did];r='h'+str(i);rev=v['revision'] if rng.random()>.22 else v['revision']+1
   op=rng.choice(['angle','lock','grant','revoke'])
   if op=='angle':
    target=rng.choice([0,15,45,90,91]);c=angle(r,a,did,target,rev)
    ok=(a==v['owner'] or a in v['grants']) and rev==v['revision'] and target<=90 and not v['locked']
    if ok and target!=v['angle_deg']:v['angle_deg']=target;v['revision']+=1
   elif op=='lock':
    value=rng.choice([True,False]);c=lock(r,a,did,value,rev)
    ok=a==v['owner'] and rev==v['revision'] and (value==v['locked'] or not value or v['angle_deg']==0)
    if ok and value!=v['locked']:v['locked']=value;v['revision']+=1
   else:
    g=rng.choice([REN,TOMO]);c=grant(r,a,did,g,rev,op=='grant')
    ok=a==v['owner'] and rev==v['revision']
    if ok:
     before=set(v['grants']);gr=set(before);gr.add(g) if op=='grant' else gr.discard(g)
     if gr!=before:v['grants']=sorted(gr);v['revision']+=1
   actual=d.submit(b,c);assert (actual['status']=='accepted')==ok and st(b)==expected,(i,op,actual,ok)
   hh.append(dict(case=i,door_id=did,op=op,expected_accepted=ok,actual=actual['status']))
  ck('D19',len(hh)==80,{'accepted':sum(x['expected_accepted'] for x in hh),'denied':sum(not x['expected_accepted'] for x in hh)})
  with open(P/'state-heldout.csv','w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(hh[0]));w.writeheader();w.writerows(hh)
  ck('D20',d.submit is d.base.submit and d.verify is d.base.verify and d.create is d.base.create and hashlib.sha256((P/'source/ledger.py').read_bytes()).hexdigest()=='e85736e1f0a246e6784e8ece7d84bc6a192b49173a483c417bbaed853defec2d')
  sha=hashlib.sha256((P/'acceptance.json').read_bytes()).hexdigest();assert sha==(P/'predeclared-sha256.txt').read_text().split()[0]
  assert len(checks)==20 and all(checks.values())
  (P/'results.json').write_text(json.dumps({'scope':'small local fixture, not game physics or static model state','predeclared_sha256':sha,'source_sha256':{'W140 ledger':hashlib.sha256((P/'source/ledger.py').read_bytes()).hexdigest(),'W131 FX01 source':hashlib.sha256((P/'source/w131-fixtures.json').read_bytes()).hexdigest()},'checks':checks,'details':details,'all_pass':True},ensure_ascii=False,indent=2)+'\n')
  print('PASS',len(checks),details['D15'],details['D19'])
if __name__=='__main__':run()
