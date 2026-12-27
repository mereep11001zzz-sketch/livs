import sqlite3,tempfile,concurrent.futures as cf,multiprocessing as mp,random,copy,json,hashlib,os,time
from pathlib import Path
import ledger as l
P=Path(__file__).resolve().parent;S=l.SEED;chair=next(iter(S['assets']));lot=next(iter(S['lots']))
AYA,REN,MIO,SORA,_,EMI,KAI,TOMO=S['actors']
checks={};details={}
def ck(k,v,extra=None):
 checks[k]=bool(v)
 if extra is not None:details[k]=extra
 assert v,k
def denies(fn,reason=None):
 try:fn()
 except (l.LedgerError,l.Denial,sqlite3.Error) as e:return reason is None or reason in str(e)
 return False
def c(r,a,k,p,t=0):return l.cmd(r,a,k,p,t)
def res(r,a,start,end,now=0):return c(r,a,'reserve',{'reservation_id':'r-'+r,'asset_id':chair,'start':start,'end':end},now)
def eat(r,a,q,owner=SORA,now=0):return c(r,a,'consume',{'lot_id':lot,'owner':owner,'quantity':q},now)
def result(db,cmd):return l.submit(db,cmd)
def denied_same(db,cmd,reason):
 before=l.verify(db);r=result(db,cmd);after=l.verify(db)
 return r['status']=='denied' and r['reason']==reason and before['state_hash']==after['state_hash'] and after['seq']==before['seq']+1
def backup(src,dst):
 a=sqlite3.connect(src);b=sqlite3.connect(dst);a.backup(b);a.close();b.close()
def crash(db,command,point):l.submit(db,command,crash_point=point)
def run():
 with tempfile.TemporaryDirectory(prefix='w140-ledger-') as td:
  T=Path(td)
  def new(n):
   p=T/(n+'.sqlite');l.create(p);return p
  db=new('normal')
  ck('I01',len(S['actors'])==8 and chair=='object:w131-chair-01' and lot=='init:FOOD_FUTURE:0:protein_chilled_g' and S['lots'][lot]['initial_quantity']==520)
  r1=res('reserve1',AYA,10,20);r2=res('reserve2',REN,20,30)
  x=result(db,r1);y=result(db,r2);z=result(db,c('cancel1',AYA,'cancel',{'reservation_id':'r-reserve1'}));g=result(db,eat('meal1',REN,80));h=result(db,c('transfer1',SORA,'transfer_lot',{'lot_id':lot,'owner':SORA,'recipient':AYA,'quantity':90}))
  v=l.verify(db)
  ck('I02',all(a['status']=='accepted' for a in (x,y,z,g,h)) and v['state']['reservations']['r-reserve1']['status']=='cancelled' and v['state']['lots'][lot]['holdings']=={SORA:350,AYA:90} and v['state']['lots'][lot]['consumed']==80)
  d1=denied_same(db,res('denied1',TOMO,30,40),'permission_denied')
  d2=denied_same(db,c('badgrant',REN,'grant_asset',{'asset_id':chair,'grantee':TOMO}),'permission_denied')
  gg=result(db,c('grant',AYA,'grant_asset',{'asset_id':chair,'grantee':TOMO}))
  ss=result(db,res('tomores',TOMO,30,40))
  rr=result(db,c('revoke',AYA,'revoke_asset',{'asset_id':chair,'grantee':TOMO}))
  d3=denied_same(db,res('afterrevoke',TOMO,40,50),'permission_denied')
  # Transfer with future active reservations fails; once owner cancels them transfer succeeds and prior rights reset.
  d4=denied_same(db,c('blocked-transfer',AYA,'transfer_asset',{'asset_id':chair,'recipient':KAI}),'reservation_conflict')
  result(db,c('cancel2',AYA,'cancel',{'reservation_id':'r-reserve2'}));result(db,c('cancel3',AYA,'cancel',{'reservation_id':'r-tomores'}))
  z=result(db,c('transfer-chair',AYA,'transfer_asset',{'asset_id':chair,'recipient':KAI}))
  d5=denied_same(db,res('old-owner',AYA,60,70),'permission_denied')
  ck('I03',d1 and d2 and d3 and d4 and d5 and gg['status']==ss['status']==rr['status']==z['status']=='accepted' and l.verify(db)['state']['assets'][chair]['owner']==KAI)
  b=new('negative')
  result(b,res('rA',AYA,10,20))
  conflict=denied_same(b,res('conflict',REN,15,25),'reservation_conflict')
  overdraw=denied_same(b,eat('too-much',AYA,521),'insufficient_inventory')
  expiry=denied_same(b,eat('expired',AYA,10,now=4320),'expiry_condition')
  disposal=result(b,c('dispose',SORA,'dispose_expired',{'lot_id':lot,'owner':SORA,'quantity':520},4320))
  ck('I04',conflict and overdraw and expiry and disposal['status']=='accepted' and l.verify(b)['state']['lots'][lot]['disposed']==520)
  b=new('batch')
  p={'reserve':{'reservation_id':'combo','asset_id':chair,'start':10,'end':20},'consume':{'lot_id':lot,'owner':SORA,'quantity':521}}
  ck('I05',denied_same(b,c('batchbad',AYA,'reserve_and_consume',p),'insufficient_inventory') and not l.verify(b)['state']['reservations'])
  p['consume']['quantity']=100;good=result(b,c('batchgood',AYA,'reserve_and_consume',p));assert good['status']=='accepted'
  before=l.verify(b);retry=c('batchgood',AYA,'reserve_and_consume',p);same=result(b,retry);changed=copy.deepcopy(retry);changed['payload']['consume']['quantity']=101
  ck('I06',same==good and denies(lambda:result(b,changed),'idempotency_key_conflict') and l.verify(b)==before)
  b=new('malformed')
  x=eat('scope',AYA,1);x['world_id']='wrong-world';wrong=denied_same(b,x,'scope_mismatch')
  x=eat('scope2',AYA,1);x['branch_id']='wrong-branch';wrong2=denied_same(b,x,'scope_mismatch')
  unknown=denied_same(b,eat('actor','liv:unknown',1),'unknown_actor')
  unknownlot=denied_same(b,c('badlot',AYA,'consume',{'lot_id':'bad','owner':SORA,'quantity':1}),'unknown_lot')
  unknownasset=denied_same(b,c('badasset',AYA,'reserve',{'asset_id':'bad','reservation_id':'bad','start':1,'end':2}),'unknown_asset')
  neg=denied_same(b,eat('negative',AYA,-1),'invalid_quantity');boolean=denied_same(b,eat('qtybool',AYA,True),'invalid_quantity')
  before=l.verify(b);x=eat('negtime',AYA,1,now=-1);m1=denies(lambda:result(b,x),'malformed_time');m2=denies(lambda:result(b,{'request_id':'x'}),'malformed_command')
  ck('I07',all((wrong,wrong2,unknown,unknownlot,unknownasset,neg,boolean,m1,m2)) and l.verify(b)==before)
  result(b,eat('later',AYA,1,now=50));late=denied_same(b,eat('earlier',AYA,1,now=49),'late_event')
  future_deny=denied_same(b,eat('future-denied',TOMO,1,now=1000000),'permission_denied')
  next_valid=result(b,eat('valid-after-denied-future',AYA,1,now=51))
  ck('I08',late and future_deny and next_valid['status']=='accepted' and l.verify(b)['last_now_min']==51)
  for key,point,committed in [('I09','after_append',False),('I10','after_projection',False),('I11','after_commit',True)]:
   p=new(key);c0=eat('crash-op',AYA,100);before=l.verify(p);proc=mp.Process(target=crash,args=(p,c0,point));proc.start();proc.join(10);assert not proc.is_alive()
   post=l.verify(p);r=result(p,c0);after=l.verify(p)
   ck(key,proc.exitcode=={'after_append':71,'after_projection':72,'after_commit':73}[point] and post['seq']==int(committed) and after['seq']==1 and after['state']['lots'][lot]['consumed']==100 and r['status']=='accepted' and (committed or post==before),{'death_exit_code':proc.exitcode,'after_death_seq':post['seq'],'after_retry_seq':after['seq']})
  def race(p,commands):
   import threading
   barrier=threading.Barrier(len(commands))
   def f(c0):barrier.wait();return result(p,c0)
   with cf.ThreadPoolExecutor(max_workers=len(commands)) as ex:return list(ex.map(f,commands))
  b=new('duprace');r=eat('same',AYA,10);rr=race(b,[r]*8)
  ck('I12',len({l.canonical(a) for a in rr})==1 and l.verify(b)['seq']==1 and l.verify(b)['state']['lots'][lot]['consumed']==10)
  b=new('resrace');rr=race(b,[res('a',AYA,10,20),res('b',REN,10,20)])
  ck('I13',sorted(a['status'] for a in rr)==['accepted','denied'] and l.verify(b)['seq']==2 and len(l.verify(b)['state']['reservations'])==1,{'winner':next(a['request_id'] for a in rr if a['status']=='accepted')})
  b=new('eatrace');rr=race(b,[eat('a',AYA,400),eat('b',REN,400)])
  ck('I14',sorted(a['status'] for a in rr)==['accepted','denied'] and l.verify(b)['state']['lots'][lot]['holdings'][SORA]==120,{'winner':next(a['request_id'] for a in rr if a['status']=='accepted')})
  b=new('tamper');result(b,eat('e1',AYA,10));trusted1=l.anchor(b);backup(b,T/'truncated-prefix.sqlite')
  result(b,eat('e2',REN,10));trusted2=l.anchor(b)
  sql=sqlite3.connect(b)
  u=denies(lambda:sql.execute("UPDATE events SET previous_hash='x' WHERE seq=1"),'immutable_event');dl=denies(lambda:sql.execute('DELETE FROM events WHERE seq=1'),'immutable_event');sql.close()
  ck('I15',u and dl)
  tamper=T/'tamper-copy.sqlite';backup(b,tamper);sql=sqlite3.connect(tamper);sql.execute('DROP TRIGGER immutable_update');sql.execute("UPDATE events SET command='{}' WHERE seq=1");sql.commit();sql.close()
  ck('I16',denies(lambda:l.verify(tamper), 'event_command_corrupt') and denies(lambda:l.verify(T/'truncated-prefix.sqlite',trusted2),'trusted_anchor_mismatch'))
  p=T/'projection-copy.sqlite';backup(b,p);sql=sqlite3.connect(p);sql.execute("UPDATE projection SET state='{}'");sql.commit();sql.close()
  s=T/'seed-copy.sqlite';backup(b,s);sql=sqlite3.connect(s);sql.execute("UPDATE metadata SET seed='{}'");sql.commit();sql.close()
  ck('I17',denies(lambda:l.verify(p),'projection_replay_mismatch') and denies(lambda:l.verify(s),'genesis_tamper'))
  bad=T/'bad.sqlite';bad.write_bytes(b'not sqlite data');tr=T/'cut.sqlite';tr.write_bytes(b.read_bytes()[:100]);missing=T/'missing.sqlite'
  ck('I18',denies(lambda:l.verify(bad)) and denies(lambda:l.submit(tr,eat('x',AYA,1))) and denies(lambda:l.submit(missing,eat('x',AYA,1))) and not missing.exists())
  # Heldout independent oracle, fixed seed, not using ledger.apply for expected decisions.
  def heldout(name):
   b=new(name);rng=random.Random(726140);qty={SORA:520,AYA:0};cons=0;reserv={};expected=[]
   for i in range(120):
    a=rng.choice([AYA,REN,MIO,TOMO,SORA]);kind=rng.choice(['reserve','consume','cancel','transfer']);rid=f'h{i}'
    if kind=='reserve':
     begin=rng.randrange(0,120);end=begin+rng.randrange(1,12);command=res(rid,a,begin,end)
     ok=a in [AYA,REN,MIO] and not any(v['status']=='reserved' and begin<v['end'] and v['start']<end for v in reserv.values())
     if ok:reserv['r-'+rid]={'actor':a,'start':begin,'end':end,'asset_id':chair,'reservation_id':'r-'+rid,'status':'reserved'}
    elif kind=='consume':
     q=rng.randrange(1,70);owner=rng.choice([SORA,AYA]);command=eat(rid,a,q,owner)
     ok=(a==owner or owner==SORA and a in [AYA,REN]) and qty[owner]>=q
     if ok:qty[owner]-=q;cons+=q
    elif kind=='cancel':
     target='r-h'+str(rng.randrange(i+1));command=c(rid,a,'cancel',{'reservation_id':target})
     ok=target in reserv and reserv[target]['status']=='reserved' and (a==AYA or a==reserv[target]['actor'])
     if ok:reserv[target]['status']='cancelled'
    else:
     owner=rng.choice([SORA,AYA]);recipient=AYA if owner==SORA else SORA;q=rng.randrange(1,45);command=c(rid,a,'transfer_lot',{'lot_id':lot,'owner':owner,'recipient':recipient,'quantity':q})
     ok=a==owner and qty[owner]>=q
     if ok:qty[owner]-=q;qty[recipient]+=q
    actual=result(b,command);assert (actual['status']=='accepted')==ok,(i,kind,actual,ok)
    expected.append({'step':i,'action':kind,'ok':ok,'status':actual['status']})
    s=l.verify(b)['state'];assert s['reservations']==reserv and {k:s['lots'][lot]['holdings'].get(k,0) for k in qty}==qty and s['lots'][lot]['consumed']==cons
   return b,expected,l.verify(b)
  h,rows,hres=heldout('heldout1')
  ck('I19',len(rows)==120,{'accepted':sum(r['ok'] for r in rows),'denied':sum(not r['ok'] for r in rows)})
  h2,rows2,hres2=heldout('heldout2')
  ck('I22',rows==rows2 and hres==hres2)
  # Snapshot equal to replay, but corrupted history on other DB leaves state bytes identical (snapshot-only blind).
  db1=sqlite3.connect(b);db2=sqlite3.connect(tamper);snap=db1.execute('SELECT state,state_hash FROM projection').fetchone();snap_bad=db2.execute('SELECT state,state_hash FROM projection').fetchone();db1.close();db2.close()
  ck('I20',json.loads(snap[0])==l.verify(b)['state'] and snap==snap_bad and denies(lambda:l.verify(tamper)))
  ck('I21',l.verify(b,trusted1)['seq']==2 and denies(lambda:l.verify(T/'truncated-prefix.sqlite',trusted2),'trusted_anchor_mismatch'))
  # Persist deterministic sample events/projected state and prefix anchor for independent replay.
  sql=sqlite3.connect(h);sql.row_factory=sqlite3.Row
  with open(P/'heldout-events.jsonl','w') as f:
   for r in sql.execute('SELECT * FROM events ORDER BY seq'):f.write(l.canonical(dict(r))+'\n')
  sql.close()
  (P/'heldout-state.json').write_text(json.dumps(hres,ensure_ascii=False,indent=2)+'\n')
  (P/'heldout-oracle.json').write_text(json.dumps(rows,indent=2)+'\n')
  (P/'trusted-anchor.json').write_text(json.dumps(l.anchor(h),indent=2)+'\n')
  acceptance_sha=hashlib.sha256((P/'acceptance.json').read_bytes()).hexdigest()
  assert acceptance_sha==(P/'predeclared-sha256.txt').read_text().split()[0]
  assert len(checks)==22 and all(checks.values())
  (P/'results.json').write_text(json.dumps({'scope':'narrow local SQLite test fixture, not game or distributed service','predeclared_file_sha256':acceptance_sha,'checks':checks,'details':details,'all_pass':True,'heldout_final_state_sha256':hres['state_hash']},indent=2)+'\n')
  print('PASS',len(checks),'heldout',details['I19'])
if __name__=='__main__':run()
