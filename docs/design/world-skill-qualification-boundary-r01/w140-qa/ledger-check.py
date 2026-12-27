from importlib.util import spec_from_file_location,module_from_spec
import tempfile,sqlite3,random,sys,concurrent.futures,copy
D=ROOT/'w140-ledger';spec=spec_from_file_location('w140independentcandidate',D/'ledger.py');m=module_from_spec(spec);spec.loader.exec_module(m)
actors=m.SEED['actors'];aya,ren,mio,sora,*_=actors;asset='object:w131-chair-01';lot='init:FOOD_FUTURE:0:protein_chilled_g'
canon=lambda x:json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False);h=lambda x:hashlib.sha256(canon(x).encode()).hexdigest()
with tempfile.TemporaryDirectory(prefix='qa140-ledger-') as td:
 p=Path(td)/'a.db';m.create(p)
 ck('ledger fixture actors 8/asset/lot source',len(actors)==8 and m.SEED['lots'][lot]['initial_quantity']==520 and m.SEED['lots'][lot]['expires_min']==4320)
 def get(p=p):return m.verify(p)
 def c(rid,actor,act,payload,t=10):return m.cmd(rid,actor,act,payload,t)
 def op(name,command,accept):
  before=get();r=m.submit(p,command);after=get();ok=(r['status']=='accepted');ck('ledger QA '+name,ok==accept and after['seq']==before['seq']+1 and (accept or after['state']==before['state']),r);return r
 r1=c('qa-r1',aya,'reserve',{'reservation_id':'qa-res1','asset_id':asset,'start':11,'end':20});r=op('reserve 11–20',r1,True)
 bef=get();r2=m.submit(p,r1);ck('ledger QA exact retry no append',r==r2 and get()==bef)
 alt=copy.deepcopy(r1);alt['payload']['end']=21
 try:m.submit(p,alt);bad=False
 except m.LedgerError:bad=True
 ck('ledger QA conflicting ID no append',bad and get()==bef)
 op('touching half-open',c('qa-r2',ren,'reserve',{'reservation_id':'qa-res2','asset_id':asset,'start':20,'end':27}),True)
 op('overlap',c('qa-r3',mio,'reserve',{'reservation_id':'qa-res3','asset_id':asset,'start':19,'end':21}),False)
 op('unauthorized',c('qa-r4',sora,'reserve',{'reservation_id':'qa-res4','asset_id':asset,'start':30,'end':40}),False)
 op('atomic reserve plus insufficient consume',c('qa-at',aya,'reserve_and_consume',{'reserve':{'reservation_id':'qa-attempt','asset_id':asset,'start':45,'end':50},'consume':{'lot_id':lot,'owner':sora,'quantity':521}}),False)
 ck('ledger QA atomic rollback absent reservation', 'qa-attempt' not in get()['state']['reservations'])
 op('authorized 31g debit',c('qa-food',ren,'consume',{'lot_id':lot,'owner':sora,'quantity':31}),True)
 op('transfer 47g owner to mio',c('qa-transfer',sora,'transfer_lot',{'lot_id':lot,'owner':sora,'recipient':mio,'quantity':47}),True)
 op('debit own 12g',c('qa-own',mio,'consume',{'lot_id':lot,'owner':mio,'quantity':12}),True)
 op('future unauthorized denial audited without clock poisoning',c('qa-future',mio,'consume',{'lot_id':lot,'owner':sora,'quantity':2},99000),False)
 ck('ledger QA future denied event does not advance accepted clock',get()['last_now_min']==10)
 op('late request rejected',c('qa-late',aya,'consume',{'lot_id':lot,'owner':sora,'quantity':1},9),False)
 op('expire exactly at boundary',c('qa-expiry',aya,'consume',{'lot_id':lot,'owner':sora,'quantity':1},4320),False)
 op('dispose expiry exactly at boundary',c('qa-dispose',sora,'dispose_expired',{'lot_id':lot,'owner':sora,'quantity':442},4320),True)
 state=get()['state']['lots'][lot];ck('ledger QA independent final mass 43 consumed 442 disposed 35 held',state['consumed']==43 and state['disposed']==442 and state['holdings']=={sora:0,mio:35})
 # Independently evaluate randomized own stock oracle with fixed seed; never call producer apply().
 rng=random.Random(1924140);seq=[];p2=Path(td)/'b.db';p3=Path(td)/'c.db';m.create(p2);m.create(p3);stock={sora:520};burn=0;t=0
 for i in range(36):
  t+=rng.randrange(0,3);owner=rng.choice([sora,mio,ren]);qty=rng.randrange(1,90);action=rng.choice(['consume','transfer_lot']);actor=owner if rng.random()<.8 else aya;data={'lot_id':lot,'owner':owner,'quantity':qty};recipient=rng.choice([mio,ren,sora]);
  if action=='transfer_lot':data['recipient']=recipient
  allowed=(actor==owner or (action=='consume' and owner==sora and actor in [aya,ren])) and (action=='consume' or owner!=recipient) and stock.get(owner,0)>=qty
  if allowed:
   stock[owner]-=qty
   if action=='consume':burn+=qty
   else:stock[recipient]=stock.get(recipient,0)+qty
  cc=c('qa-generated-'+str(i),actor,action,data,t);a=m.submit(p2,cc);b=m.submit(p3,cc);st=m.verify(p2)['state']['lots'][lot];ck('ledger QA seeded oracle step'+str(i),(a['status']=='accepted')==allowed and a==b and st['holdings']==stock and st['consumed']==burn)
 ck('ledger QA exact repeat state/head hash',m.verify(p2)==m.verify(p3))
 # Independent SQL read hash-linked immutable ledger; recompute digest from raw row fields.
 con=sqlite3.connect(p2);con.row_factory=sqlite3.Row;prev=h({'kind':'fixture-genesis-v1','seed':m.SEED});ok=True
 for i,e in enumerate(con.execute('SELECT * FROM events ORDER BY seq'),1):
  d=json.loads(e['command']);res=json.loads(e['result']);calc=h({'schema':'W140-event-v1','seq':i,'request_id':e['request_id'],'command_hash':h(d),'previous_hash':prev,'result':res,'state_hash':e['state_hash']});ok &= calc==e['event_hash'] and h(d)==e['cmd_hash'] and prev==e['previous_hash'] and i==e['seq'];prev=calc
 ck('ledger QA raw SQL chain SHA and sequence independently',ok and prev==m.verify(p2)['head_hash'])
 try:con.execute('UPDATE events SET request_id="bad" WHERE seq=1');bad=False
 except sqlite3.Error:bad=True
 ck('ledger QA trigger denies independent SQL update',bad);con.close()
 # Crash point process exit and recovery independently invoke actual candidate.
 for point,rc,committed in [('after_append',71,False),('after_projection',72,False),('after_commit',73,True)]:
  d=Path(td)/(point+'.db');m.create(d);cc=c('qa-crash',aya,'consume',{'lot_id':lot,'owner':sora,'quantity':17})
  script='import sys,json;sys.path.insert(0,sys.argv[1]);import ledger;ledger.submit(sys.argv[2],json.loads(sys.argv[3]),sys.argv[4])';r=subprocess.run([sys.executable,'-c',script,str(D),str(d),json.dumps(cc),point],capture_output=True)
  st=m.verify(d);ck('ledger QA actual process crash '+point,r.returncode==rc and st['seq']==int(committed) and st['state']['lots'][lot]['consumed']==17*int(committed));a=m.submit(d,cc);b=m.submit(d,cc);ck('ledger QA restart retry '+point,a==b and m.verify(d)['seq']==1 and m.verify(d)['state']['lots'][lot]['consumed']==17)
 # Independent contention 6 same request; call in separate threads each opens SQLite transaction.
 d=Path(td)/'concurrent.db';m.create(d);cc=c('qa-threads',aya,'consume',{'lot_id':lot,'owner':sora,'quantity':13})
 with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:rr=list(pool.map(lambda x:m.submit(d,cc),range(6)))
 ck('ledger QA six concurrent exact retries append once',len(set(map(canon,rr)))==1 and m.verify(d)['seq']==1 and m.verify(d)['state']['lots'][lot]['consumed']==13)
 anc=m.anchor(d);m.submit(d,c('qa-anchor-next',ren,'consume',{'lot_id':lot,'owner':sora,'quantity':5},11));ck('ledger QA trusted old prefix with new append',m.verify(d,anc)['seq']==2)
 # Bypass immutable trigger and mutate history; state snapshot itself remains untouched.
 db=sqlite3.connect(d);db.execute('DROP TRIGGER immutable_update');db.execute('UPDATE events SET command=? WHERE seq=1',('{}',));db.commit();db.close()
 try:m.verify(d,anc);bad=False
 except m.LedgerError:bad=True
 ck('ledger QA historical tamper detected despite unchanged projection',bad)
pending('ledger distributed consensus, malicious DB root, actual engine integration', 'single SQLite local transaction and trusted anchor; no real runtime, server/network, nutrition or permissions adoption')
