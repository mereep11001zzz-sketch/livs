"""Actual local SQLite execution; all authority and effects only in an isolated fixture."""
import sqlite3,json,hashlib, pathlib,sys
P=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(P/'prior'))
from adapter import Oracle,digest,canonical
def j(p):return json.loads((P/p).read_text())
def enc(a):return json.dumps(a,sort_keys=True,separators=(',',':'),ensure_ascii=False)
def hh(a):return hashlib.sha256(enc(a).encode()).hexdigest()
PIN=j('prior/fixture-trust-pin.json') # external to writable DB
REG=j('prior/fixture-authority-registry.json');SRC=j('prior/fixture-original-payloads.json');JOURNAL=j('prior/fixture-commit-ledger.json')
# representative plan locked separately; actual physical acceptance explicitly absent
PLAN=j('REPRESENTATIVE-INPUT.json')
SCHEMA='''
PRAGMA foreign_keys=ON;
CREATE TABLE owners(id TEXT PRIMARY KEY,payload TEXT NOT NULL);
CREATE TABLE sources(id TEXT PRIMARY KEY,payload TEXT NOT NULL);
CREATE TABLE issues(ord INTEGER PRIMARY KEY,world TEXT,branch TEXT,contract TEXT,record_id TEXT,version TEXT,revision TEXT,kind TEXT,payload TEXT NOT NULL,UNIQUE(world,branch,contract,record_id,version,revision));
CREATE TABLE civil_link(ord INTEGER PRIMARY KEY,payload TEXT NOT NULL);
CREATE TABLE prior_journal(ord INTEGER PRIMARY KEY,payload TEXT NOT NULL);
CREATE TABLE config(k TEXT PRIMARY KEY,v TEXT NOT NULL);
CREATE TABLE authority(actor TEXT PRIMARY KEY,seat TEXT NOT NULL UNIQUE,principal TEXT NOT NULL,epoch INTEGER NOT NULL);
CREATE TABLE stock(id INTEGER PRIMARY KEY CHECK(id=1),remaining INTEGER NOT NULL CHECK(remaining>=0),revision INTEGER NOT NULL CHECK(revision>=0));
CREATE TABLE state(actor TEXT PRIMARY KEY REFERENCES authority(actor),seat TEXT NOT NULL UNIQUE,status TEXT NOT NULL CHECK(status IN ('RESERVED','CANCELLED','COMPLETED')));
CREATE TABLE event(seq INTEGER PRIMARY KEY,cmd_id TEXT UNIQUE NOT NULL,prev_sha TEXT NOT NULL,event_sha TEXT UNIQUE NOT NULL,command TEXT NOT NULL,result TEXT NOT NULL);
CREATE TABLE receipt(cmd_id TEXT PRIMARY KEY,request_sha TEXT NOT NULL,event_seq INTEGER UNIQUE NOT NULL REFERENCES event(seq),result TEXT NOT NULL);
'''
WORLD='fixture:r05-test-world';BRANCH='fixture:isolated-r05';REGION='fixture:local';EPOCH=1
S=23_400_000_000;E=24_300_000_000
GENESIS='0'*64
def connect(db,timeout=5):
 c=sqlite3.connect(db,timeout=timeout,isolation_level=None);c.execute('PRAGMA foreign_keys=ON');return c
def init(db,layout='A-alt78'):
 c=connect(db);c.executescript(SCHEMA);c.execute('BEGIN IMMEDIATE')
 for k,v in REG['owners'].items():c.execute('INSERT INTO owners VALUES(?,?)',(k,enc(v)))
 for k,v in SRC.items():c.execute('INSERT INTO sources VALUES(?,?)',(k,enc(v)))
 for n,r in enumerate(REG['issues']):
  c.execute('INSERT INTO issues VALUES(?,?,?,?,?,?,?,?,?)',(n,*[r[k] for k in ('world','branch','contract','record_id','version','revision','kind')],enc(r)))
 for n,v in enumerate(REG['civil_operation_links']):c.execute('INSERT INTO civil_link VALUES(?,?)',(n,enc(v)))
 for n,v in enumerate(JOURNAL):c.execute('INSERT INTO prior_journal VALUES(?,?)',(n,enc(v)))
 for k,v in {'world':WORLD,'branch':BRANCH,'region':REGION,'layout':layout,'epoch':EPOCH,'mode':'synthetic-only','production_authorization':False}.items():c.execute('INSERT INTO config VALUES(?,?)',(k,enc(v)))
 for a,seat in PLAN['layouts'][layout].items():c.execute('INSERT INTO authority VALUES(?,?,?,?)',(a,seat,'fixture:principal:'+a,EPOCH))
 c.execute('INSERT INTO stock VALUES(1,3,0)');c.commit();return c
def load(c):
 # Rebuild from normalized database; no caller may substitute the trust pin.
 owners={k:json.loads(v) for k,v in c.execute('SELECT id,payload FROM owners ORDER BY id')}
 sources={k:json.loads(v) for k,v in c.execute('SELECT id,payload FROM sources ORDER BY id')}
 issues=[]
 for row in c.execute('SELECT world,branch,contract,record_id,version,revision,kind,payload FROM issues ORDER BY ord'):
  x=json.loads(row[-1])
  if tuple(x[k] for k in ('world','branch','contract','record_id','version','revision','kind'))!=row[:-1]:raise ValueError('INDEX_PAYLOAD_MISMATCH')
  issues.append(x)
 links=[json.loads(v) for v, in c.execute('SELECT payload FROM civil_link ORDER BY ord')]
 journal=[json.loads(v) for v, in c.execute('SELECT payload FROM prior_journal ORDER BY ord')]
 return Oracle(PIN,{'owners':owners,'issues':issues,'civil_operation_links':links},sources,journal)
def verify_fixture_authority(c):
 cfg={k:json.loads(v) for k,v in c.execute('SELECT k,v FROM config')}
 layout=cfg.get('layout')
 if layout not in PLAN['layouts']:return False
 expected={'world':WORLD,'branch':BRANCH,'region':REGION,'layout':layout,'epoch':EPOCH,'mode':'synthetic-only','production_authorization':False}
 return cfg==expected and list(c.execute('SELECT actor,seat,principal,epoch FROM authority ORDER BY actor'))==[(a,seat,'fixture:principal:'+a,EPOCH) for a,seat in sorted(PLAN['layouts'][layout].items())]
def gate(c,q,principal,*,inject=None,manage=True):
 def fail(code):return {'code':code,'production_authorization':False,'actual_gameplay':False}
 try:
  if manage:c.execute('BEGIN IMMEDIATE')
  def result(r):
   if manage:c.rollback()
   return r
  if not verify_fixture_authority(c):return result(fail('LOCAL_FIXTURE_AUTHORITY_MISMATCH'))
  if q.get('world')!=WORLD or q.get('branch')!=BRANCH or q.get('region')!=REGION:return result(fail('SCOPE_MISMATCH'))
  if q.get('actual_gameplay') is not False or q.get('production_authorization') is not False:return result(fail('PRODUCTION_UNAUTHORIZED'))
  if q.get('epoch')!=EPOCH:return result(fail('AUTHORITY_EPOCH'))
  a=q.get('actor');r=c.execute('SELECT seat,principal,epoch FROM authority WHERE actor=?',(a,)).fetchone()
  if r is None or principal!=r[1] or q.get('seat')!=r[0] or q['epoch']!=r[2]:return result(fail('LEASE_OR_SEAT_MISMATCH'))
  if not isinstance(q.get('command_id'),str) or not q['command_id']:return result(fail('INVALID_COMMAND_ID'))
  cid=q['command_id'];req=hh({'principal':principal,'command':q})
  receipt=c.execute('SELECT request_sha,result FROM receipt WHERE cmd_id=?',(cid,)).fetchone()
  if receipt:return result(json.loads(receipt[1]) if receipt[0]==req else fail('COMMAND_ID_CONFLICT'))
  remaining,rev=c.execute('SELECT remaining,revision FROM stock WHERE id=1').fetchone()
  if type(q.get('expected_revision')) is not int or rev!=q['expected_revision']:return result(fail('STALE_REVISION'))
  t=q.get('world_us')
  if type(t) is not int or not S<=t<=E:return result(fail('OUTSIDE_WINDOW'))
  prior=c.execute('SELECT command FROM event ORDER BY seq DESC LIMIT 1').fetchone()
  if prior and t<json.loads(prior[0])['world_us']:return result(fail('TIME_REGRESSION'))
  if load(c).preflight()!='OK':return result(fail('PRIOR_TRUST_MISMATCH'))
  st=c.execute('SELECT status FROM state WHERE actor=?',(a,)).fetchone()
  action=q.get('action')
  if action=='reserve':
   if t==E:return result(fail('OUTSIDE_WINDOW'))
   if st is not None:return result(fail('STATE_ALREADY_EXISTS'))
   if remaining<=c.execute("SELECT COUNT(*) FROM state WHERE status='RESERVED'").fetchone()[0]:return result(fail('NO_STOCK_AVAILABLE'))
   c.execute('INSERT INTO state VALUES(?,?,?)',(a,r[0],'RESERVED'));code='RESERVED_FIXTURE'
  elif action in ('cancel','complete'):
   if st!=('RESERVED',):return result(fail('NO_RESERVATION'))
   if action=='complete':
    # explicit synthetic marker from fixed local authority; real physical/food proof not asserted
    ev={'scope':'synthetic-only','actor':a,'seat':r[0],'body':'fixture:performed','food':'fixture:stock-issued'}
    if q.get('evidence')!=ev:return result(fail('EVIDENCE_UNRESOLVED'))
    if type(q.get('elapsed_real_us')) is not int or not 0<q['elapsed_real_us']<=115625000:return result(fail('TIME_BUDGET_INVALID'))
    if remaining<1:return result(fail('NO_STOCK_AVAILABLE'))
    c.execute("UPDATE state SET status='COMPLETED' WHERE actor=?",(a,));remaining-=1;code='COMPLETED_FIXTURE'
   else:c.execute("UPDATE state SET status='CANCELLED' WHERE actor=?",(a,));code='CANCELLED_FIXTURE'
  else:return result(fail('UNKNOWN_ACTION'))
  seq=rev+1
  c.execute('UPDATE stock SET remaining=?,revision=? WHERE id=1',(remaining,seq))
  if inject=='after_state':raise RuntimeError('INJECTED_ROLLBACK')
  prev=c.execute('SELECT event_sha FROM event ORDER BY seq DESC LIMIT 1').fetchone()
  prev=prev[0] if prev else GENESIS
  out={'code':code,'event_seq':seq,'remaining':remaining,'production_authorization':False,'actual_gameplay':False}
  eventhash=hh({'seq':seq,'prior':prev,'request_sha':req,'command':q,'result':out})
  c.execute('INSERT INTO event VALUES(?,?,?,?,?,?)',(seq,cid,prev,eventhash,enc(q),enc(out)))
  if inject=='after_event':raise RuntimeError('INJECTED_ROLLBACK')
  c.execute('INSERT INTO receipt VALUES(?,?,?,?)',(cid,req,seq,enc(out)))
  if manage:c.commit()
  return out
 except sqlite3.OperationalError as ex:
  if manage and c.in_transaction:c.rollback()
  if 'locked' in str(ex):return fail('SQLITE_BUSY')
  raise
 except BaseException:
  if manage and c.in_transaction:c.rollback()
  raise
def export(c):
 return {t:[list(x) for x in c.execute(f'SELECT * FROM {t} ORDER BY '+{'state':'actor','event':'seq','receipt':'cmd_id','stock':'id','authority':'actor','config':'k'}[t])] for t in ('config','authority','stock','state','event','receipt')}
def verify_projection(c):
 # independent chronological event replay, checked hashes/receipts and no switched seats
 assert verify_fixture_authority(c)
 ex=export(c);auth={r[0]:r[1:] for r in ex['authority']};remaining=3;states={};prev=GENESIS;prior_time=S
 for seq,cid,ps,h,cmd,rs in ex['event']:
  q=json.loads(cmd);res=json.loads(rs);actor=q['actor'];seat=q['seat']
  assert S<=q['world_us']<=E and q['world_us']>=prior_time;prior_time=q['world_us']
  assert (q['world'],q['branch'],q['region'],q['epoch'])==(WORLD,BRANCH,REGION,EPOCH)
  assert auth[actor]==[seat,'fixture:principal:'+actor,EPOCH]
  assert q['actual_gameplay'] is False and q['production_authorization'] is False
  assert res['actual_gameplay'] is False and res['production_authorization'] is False
  assert (q['expected_revision'],seq,ps)==(seq-1,seq,prev)
  if q['action']=='reserve':
   assert q['world_us']<E and res['code']=='RESERVED_FIXTURE'
   assert actor not in states and remaining>sum(v[1]=='RESERVED' for v in states.values());states[actor]=(seat,'RESERVED')
  else:
   assert states[actor]==(seat,'RESERVED')
   if q['action']=='complete':
    expected={'scope':'synthetic-only','actor':actor,'seat':seat,'body':'fixture:performed','food':'fixture:stock-issued'}
    assert q['evidence']==expected and 0<q['elapsed_real_us']<=115625000 and res['code']=='COMPLETED_FIXTURE'
    remaining-=1;states[actor]=(seat,'COMPLETED')
   else:
    assert q['action']=='cancel' and res['code']=='CANCELLED_FIXTURE'
    states[actor]=(seat,'CANCELLED')
  assert remaining>=0 and res['remaining']==remaining and res['event_seq']==seq
  principal='fixture:principal:'+actor;req=hh({'principal':principal,'command':q})
  assert hh({'seq':seq,'prior':ps,'request_sha':req,'command':q,'result':res})==h
  assert [cid,req,seq,rs] in ex['receipt'];prev=h
 assert ex['stock']==[[1,remaining,len(ex['event'])]]
 assert ex['state']==[[a,*v] for a,v in sorted(states.items())]
 assert len(ex['receipt'])==len(ex['event'])
 return {'events':len(ex['event']),'remaining':remaining,'chain_head':prev,'actual_gameplay':False}
