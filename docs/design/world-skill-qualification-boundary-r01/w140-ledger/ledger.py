"""Narrow E15/E16 SQLite transactional fixture; canonical projection + immutable hash-linked events."""
import sqlite3,json,hashlib,copy,os
from pathlib import Path
P=Path(__file__).resolve().parent
FIXTURE=json.load(open(P/'fixture.json'));SEED=FIXTURE['seed']
def canonical(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def sha(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
GENESIS=sha({'kind':'fixture-genesis-v1','seed':SEED})
class LedgerError(Exception):pass
class Denial(Exception):pass
def need(x,msg):
 if not x:raise Denial(msg)
def intp(x):return type(x) is int
def valid_id(x):return isinstance(x,str) and 0<len(x)<=240 and all(c.isprintable() for c in x)
def prepare(command):
 if not isinstance(command,dict) or set(command)!= {'request_id','world_id','branch_id','actor','now_min','action','payload'}:raise LedgerError('malformed_command')
 if not all(valid_id(command[k]) for k in ('request_id','world_id','branch_id','actor','action')):raise LedgerError('malformed_id')
 if not intp(command['now_min']) or command['now_min']<0 or not isinstance(command['payload'],dict):raise LedgerError('malformed_time_or_payload')
 try:body=canonical(command)
 except (ValueError,TypeError):raise LedgerError('not_canonical_json')
 if len(body.encode())>32768:raise LedgerError('command_size')
 return body,sha(command)
def cmd(rid,actor,action,payload,now=0):
 return {'request_id':rid,'world_id':SEED['world_id'],'branch_id':SEED['branch_id'],'actor':actor,'now_min':now,'action':action,'payload':payload}
def fields(p,keys):
 need(set(p)==set(keys),'payload_fields')
def actor_ok(s,a):need(a in s['actors'],'unknown_actor')
def asset(s,a):
 need(isinstance(a,str) and a in s['assets'],'unknown_asset');return s['assets'][a]
def lot(s,l):
 need(isinstance(l,str) and l in s['lots'],'unknown_lot');return s['lots'][l]
def active(r):return r['status']=='reserved'
def reserve(s,a,p,t):
 fields(p,['reservation_id','asset_id','start','end']);v=asset(s,p['asset_id'])
 rid=p['reservation_id'];need(valid_id(rid),'invalid_reservation_id')
 need(rid not in s['reservations'],'duplicate_reservation_id')
 need(a==v['owner'] or a in v['grants'],'permission_denied')
 need(intp(p['start']) and intp(p['end']) and t<=p['start']<p['end'],'invalid_interval')
 for r in s['reservations'].values():
  if active(r) and (r['asset_id']==p['asset_id'] or r['actor']==a):
   need(not(p['start']<r['end'] and r['start']<p['end']),'reservation_conflict')
 s['reservations'][rid]={**p,'actor':a,'status':'reserved'}
def debit(s,a,p,t,kind):
 keys=['lot_id','owner','quantity']+(['recipient'] if kind=='transfer_lot' else [])
 fields(p,keys);v=lot(s,p['lot_id']);owner=p['owner'];actor_ok(s,owner)
 need(intp(p['quantity']) and p['quantity']>0,'invalid_quantity');q=p['quantity']
 if kind=='consume':
  need(a==owner or a in v['grants'].get(owner,[]),'permission_denied')
 elif kind=='dispose_expired':need(a==owner,'permission_denied')
 else:need(a==owner,'permission_denied');actor_ok(s,p['recipient']);need(p['recipient']!=owner,'same_recipient')
 need((t>=v['expires_min']) if kind=='dispose_expired' else (t<v['expires_min']),'expiry_condition')
 need(v['holdings'].get(owner,0)>=q,'insufficient_inventory')
 v['holdings'][owner]-=q
 if kind=='consume':v['consumed']+=q
 elif kind=='dispose_expired':v['disposed']+=q
 else:v['holdings'][p['recipient']]=v['holdings'].get(p['recipient'],0)+q
def apply(prior,c,last_now):
 # Denial is an auditable event, with no projection mutation. Candidate state only committed on full success.
 s=copy.deepcopy(prior);a=c['actor'];p=c['payload'];t=c['now_min'];action=c['action']
 try:
  need(c['world_id']==s['world_id'] and c['branch_id']==s['branch_id'],'scope_mismatch')
  actor_ok(s,a);need(t>=last_now,'late_event')
  if action=='reserve':reserve(s,a,p,t)
  elif action=='cancel':
   fields(p,['reservation_id']);rid=p['reservation_id'];need(isinstance(rid,str) and rid in s['reservations'],'unknown_reservation')
   r=s['reservations'][rid];need(active(r),'reservation_not_active');need(t<r['end'],'reservation_ended')
   need(a==r['actor'] or a==asset(s,r['asset_id'])['owner'],'permission_denied');r['status']='cancelled'
  elif action in ('consume','transfer_lot','dispose_expired'):debit(s,a,p,t,action)
  elif action in ('grant_asset','revoke_asset'):
   fields(p,['asset_id','grantee']);v=asset(s,p['asset_id']);actor_ok(s,p['grantee']);need(a==v['owner'],'permission_denied')
   g=set(v['grants']);g.add(p['grantee']) if action=='grant_asset' else g.discard(p['grantee']);v['grants']=sorted(g)
  elif action in ('grant_lot','revoke_lot'):
   fields(p,['lot_id','owner','grantee']);v=lot(s,p['lot_id']);actor_ok(s,p['owner']);actor_ok(s,p['grantee']);need(a==p['owner'] and a in v['holdings'],'permission_denied')
   g=set(v['grants'].get(a,[]));g.add(p['grantee']) if action=='grant_lot' else g.discard(p['grantee']);v['grants'][a]=sorted(g)
  elif action=='transfer_asset':
   fields(p,['asset_id','recipient']);v=asset(s,p['asset_id']);actor_ok(s,p['recipient']);need(a==v['owner'],'permission_denied')
   need(not any(active(r) and r['asset_id']==p['asset_id'] and r['end']>t for r in s['reservations'].values()),'reservation_conflict')
   v['owner']=p['recipient'];v['grants']=[]
  elif action=='reserve_and_consume':
   fields(p,['reserve','consume']);need(isinstance(p['reserve'],dict) and isinstance(p['consume'],dict),'payload_fields')
   reserve(s,a,p['reserve'],t);debit(s,a,p['consume'],t,'consume')
  else:raise Denial('unknown_action')
  invariants(s)
  return s,{'status':'accepted','reason':'ok'}
 except (Denial,TypeError) as e:
  return prior,{'status':'denied','reason':str(e) if isinstance(e,Denial) else 'payload_type'}
def invariants(s):
 for v in s['lots'].values():
  assert all(intp(q) and q>=0 for q in v['holdings'].values())
  assert sum(v['holdings'].values())+v['consumed']+v['disposed']==v['initial_quantity']
 rs=[r for r in s['reservations'].values() if active(r)]
 for i,r in enumerate(rs):
  for q in rs[i+1:]:
   assert not ((r['asset_id']==q['asset_id'] or r['actor']==q['actor']) and r['start']<q['end'] and q['start']<r['end'])
def create(path):
 path=Path(path);need(not path.exists(),'database_exists')
 db=sqlite3.connect(path,isolation_level=None);db.execute('PRAGMA journal_mode=WAL');db.execute('PRAGMA synchronous=FULL');db.execute('BEGIN IMMEDIATE')
 try:
  db.execute('CREATE TABLE metadata (id INTEGER PRIMARY KEY CHECK(id=1), seed TEXT NOT NULL, genesis TEXT NOT NULL)')
  db.execute('CREATE TABLE projection (id INTEGER PRIMARY KEY CHECK(id=1), seq INTEGER NOT NULL, state TEXT NOT NULL, state_hash TEXT NOT NULL)')
  db.execute('CREATE TABLE events (seq INTEGER PRIMARY KEY, request_id TEXT NOT NULL UNIQUE, command TEXT NOT NULL, cmd_hash TEXT NOT NULL, previous_hash TEXT NOT NULL, event_hash TEXT NOT NULL UNIQUE, result TEXT NOT NULL, state_hash TEXT NOT NULL)')
  db.execute("CREATE TRIGGER immutable_update BEFORE UPDATE ON events BEGIN SELECT RAISE(ABORT,'immutable_event'); END")
  db.execute("CREATE TRIGGER immutable_delete BEFORE DELETE ON events BEGIN SELECT RAISE(ABORT,'immutable_event'); END")
  db.execute('INSERT INTO metadata VALUES (1,?,?)',(canonical(SEED),GENESIS))
  db.execute('INSERT INTO projection VALUES (1,0,?,?)',(canonical(SEED),sha(SEED)));db.execute('COMMIT')
 except:db.execute('ROLLBACK');raise
 finally:db.close()
def open_db(path):
 path=Path(path).resolve()
 if not path.is_file():raise LedgerError('missing_store_never_create')
 db=sqlite3.connect(path.as_uri()+'?mode=rw',uri=True,timeout=10,isolation_level=None);db.row_factory=sqlite3.Row
 db.execute('PRAGMA busy_timeout=10000');db.execute('PRAGMA synchronous=FULL');return db
def event_digest(seq,rid,ch,prev,result,sh):
 return sha({'schema':'W140-event-v1','seq':seq,'request_id':rid,'command_hash':ch,'previous_hash':prev,'result':result,'state_hash':sh})
def verify_conn(db,anchor=None,deep=True):
 # trusted genesis fixed by fixture, not by an attacker-controlled DB
 if db.execute('PRAGMA quick_check').fetchone()[0]!='ok':raise LedgerError('sqlite_integrity')
 m=db.execute('SELECT * FROM metadata WHERE id=1').fetchone()
 if m is None or m['genesis']!=GENESIS or m['seed']!=canonical(SEED):raise LedgerError('genesis_tamper')
 p=db.execute('SELECT * FROM projection WHERE id=1').fetchone()
 if p is None:raise LedgerError('missing_projection')
 if not deep:raise LedgerError('deep_verify_required')
 rows=list(db.execute('SELECT * FROM events ORDER BY seq'))
 s=copy.deepcopy(SEED);prev=GENESIS;last=-1;hashes={0:GENESIS}
 for i,r in enumerate(rows,1):
  if r['seq']!=i or r['previous_hash']!=prev:raise LedgerError('chain_sequence')
  try:c=json.loads(r['command']);result=json.loads(r['result']);text,ch=prepare(c)
  except (ValueError,LedgerError):raise LedgerError('event_command_corrupt')
  if text!=r['command'] or ch!=r['cmd_hash'] or c['request_id']!=r['request_id']:raise LedgerError('event_payload_hash')
  s,expected=apply(s,c,last)
  if expected['status']=='accepted':last=c['now_min']
  expected={**expected,'seq':i,'request_id':r['request_id']}
  if expected!=result or canonical(result)!=r['result'] or sha(s)!=r['state_hash']:raise LedgerError('event_replay_mismatch')
  h=event_digest(i,r['request_id'],ch,prev,result,sha(s))
  if h!=r['event_hash']:raise LedgerError('event_hash')
  prev=h;hashes[i]=h
 if p['seq']!=len(rows) or p['state']!=canonical(s) or p['state_hash']!=sha(s):raise LedgerError('projection_replay_mismatch')
 if anchor is not None:
  if anchor.get('genesis')!=GENESIS or anchor.get('seq') not in hashes or hashes[anchor['seq']]!=anchor.get('head_hash'):raise LedgerError('trusted_anchor_mismatch')
 return {'state':s,'seq':len(rows),'head_hash':prev,'state_hash':sha(s),'last_now_min':last,'genesis':GENESIS}
def verify(path,anchor=None):
 db=None
 try:
  db=open_db(path);db.execute('BEGIN');r=verify_conn(db,anchor);db.execute('COMMIT');return r
 except (sqlite3.Error,ValueError,KeyError,IndexError) as e:raise LedgerError('store_corrupt') from e
 finally:
  if db is not None:db.close()
def submit(path,c,crash_point=None,anchor=None):
 body,ch=prepare(c);db=None
 try:
  db=open_db(path);db.execute('BEGIN IMMEDIATE')
  before=verify_conn(db,anchor)
  prior=db.execute('SELECT cmd_hash,result FROM events WHERE request_id=?',(c['request_id'],)).fetchone()
  if prior is not None:
   if prior['cmd_hash']!=ch:raise LedgerError('idempotency_key_conflict')
   db.execute('COMMIT');return json.loads(prior['result'])
  state,result=apply(before['state'],c,before['last_now_min'])
  seq=before['seq']+1;result={**result,'seq':seq,'request_id':c['request_id']}
  sh=sha(state);ev=event_digest(seq,c['request_id'],ch,before['head_hash'],result,sh)
  db.execute('INSERT INTO events VALUES (?,?,?,?,?,?,?,?)',(seq,c['request_id'],body,ch,before['head_hash'],ev,canonical(result),sh))
  if crash_point=='after_append':os._exit(71)
  db.execute('UPDATE projection SET seq=?,state=?,state_hash=? WHERE id=1',(seq,canonical(state),sh))
  if crash_point=='after_projection':os._exit(72)
  db.execute('COMMIT')
  if crash_point=='after_commit':os._exit(73)
  return result
 except (sqlite3.Error,ValueError,KeyError,IndexError) as e:raise LedgerError('store_corrupt_or_transaction_failed') from e
 finally:
  if db is not None:
   if db.in_transaction:db.execute('ROLLBACK')
   db.close()
def anchor(path):
 v=verify(path);return {k:v[k] for k in ('seq','head_hash','genesis')}
