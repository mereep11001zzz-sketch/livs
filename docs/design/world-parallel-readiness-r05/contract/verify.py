import persisted as D, pathlib, tempfile, json, sys, subprocess, hashlib, shutil, os, sqlite3
P=pathlib.Path(__file__).resolve().parent;T=[]
def ck(k,a,b):
 T.append(dict(name=k,expected=b,observed=a,passed=a==b));assert a==b,(k,a,b)
J=lambda p:json.loads(p.read_text())
H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for x in J(P/'SOURCE-LOCK.json')['files']:ck('source '+x['path'],H(P/x['path']),x['sha256'])
# replay all prior tests in separate copy using locked sources
with tempfile.TemporaryDirectory() as td:
 d=pathlib.Path(td)/'prior';shutil.copytree(P/'prior',d)
 subprocess.run([sys.executable,'build_r04.py'],cwd=d,check=True,stdout=subprocess.DEVNULL)
 subprocess.run([sys.executable,'verify.py'],cwd=d,check=True,stdout=subprocess.DEVNULL)
 for l in (P/'prior/replay-before.sha256').read_text().splitlines():
  sha,n=l.split();ck('R04 replay '+n,H(d/n),sha)
coverage=J(P/'prior/COVERAGE.json')
# Independent R02 plan input source provenance; do not substitute actual body or accepted furniture.
p2=P.parents[1]/'parallel-r02'
source=D.PLAN['source_sha256']
for n,h in source.items():
 ck('R02 source '+n,H(p2/n),h)
 ck('R02 restored source '+n,H(p2/'readback/restored'/n),h)
m2=J(p2/'representative/r01-input.json')
ck('exact seat map',D.PLAN['layouts'],{v['variant_id']:{x['reference_actor']:x['entity_id'] for x in v['seats']} for v in m2['variants']})

for layout in D.PLAN['layouts']:
 db=P/f'{layout}.sqlite'
 if db.exists():db.unlink()
 c=D.init(db,layout);o=D.load(c);ck(layout+' pinned reconstruction',o.preflight(),'OK')
 for r in o.registry['issues']:
  k=r['kind'];exp='CATALOGUE_RECORD_RESOLVED_FIXTURE' if k in ['DesignRef','DesignAggregate'] else 'IDENTITY_RESOLVED_FIXTURE'
  ck(layout+' resolve '+r['source_key'],o.resolve(r)['code'],exp)
  for label,q,principal,at,expect in [('epoch',r|{'epoch':'999'},'fixture:reader',100,'REQUEST_AUTHORITY_MISMATCH'),('branch',r|{'branch':'wrong'},'fixture:reader',100,'REFERENCE_UNRESOLVED'),('access',r,'fixture:unissued',100,'ACCESS_DENIED'),('time',r,'fixture:reader',1000,'AUTHORITY_TIME')]:
   ck(layout+' '+r['source_key']+' '+label,o.resolve(q,principal,at)['code'],expect)
 ck(layout+' actual all 49 kinds',len({r['kind'] for r in o.registry['issues']}),49)
 # Three prior journal chains are evidence only; cross-chain substitution fails.
 by={r['source_key']:r for r in o.registry['issues']}
 chain=lambda name:[by[x+'-'+name+('-committed' if x=='receipt' else '-fixture')] for x in ['command','receipt','event','bundle','snapshot','checkpoint']]
 for n in ['alpha','beta','gamma']:ck(layout+' prior chain '+n,o.journal_chain(*chain(n))['code'],'JOURNAL_LINKED_FIXTURE')
 q=chain('alpha');q[2]=chain('beta')[2]
 ck(layout+' cross chain',o.journal_chain(*q)['code'],'COMMIT_CAUSALITY')
 # payload tamper is a database write deliberately rolled back, verified against pinned original.
 c.execute('BEGIN');c.execute("UPDATE sources SET payload=? WHERE id=?",('{}','clock-sample-fixture'));ck(layout+' tamper denied',D.load(c).preflight(),'TRUST_DIGEST_MISMATCH');c.rollback()
 ck(layout+' restored pin',D.load(c).preflight(),'OK')
 c.execute('BEGIN');c.execute("UPDATE issues SET record_id='tamper' WHERE ord=0")
 try:D.load(c);raise AssertionError('missing detection')
 except ValueError as e:ck(layout+' indexed tamper',str(e),'INDEX_PAYLOAD_MISMATCH')
 c.rollback()
 actors=list(D.PLAN['layouts'][layout]);a,b,d=actors
 def principal(a):return 'fixture:principal:'+a
 def cmd(a,act,idx,rev,**kw):
  seat=D.PLAN['layouts'][layout][a]
  e={'scope':'synthetic-only','actor':a,'seat':seat,'body':'fixture:performed','food':'fixture:stock-issued'}
  return dict(world=D.WORLD,branch=D.BRANCH,region=D.REGION,epoch=D.EPOCH,actor=a,seat=seat,action=act,command_id=idx,expected_revision=rev,world_us=D.S,evidence=e,elapsed_real_us=115625000,production_authorization=False,actual_gameplay=False)|kw
 def gate(q,exp,p=None,conn=c):
  out=D.gate(conn,q,p or principal(q['actor']));ck(layout+' '+q['command_id'],out['code'],exp);return out
 r=cmd(a,'reserve','a1',0)
 before=D.export(c)
 gate(r|{'world':'wrong'},'SCOPE_MISMATCH')
 gate(r|{'epoch':2},'AUTHORITY_EPOCH')
 gate(r|{'production_authorization':True},'PRODUCTION_UNAUTHORIZED')
 gate(r|{'seat':'other'},'LEASE_OR_SEAT_MISMATCH')
 gate(r,'LEASE_OR_SEAT_MISMATCH',principal(b))
 gate(r|{'world_us':D.S-1},'OUTSIDE_WINDOW')
 ck(layout+' negatives no state',D.export(c),before)
 for sql in ["UPDATE authority SET principal='tamper' WHERE actor=(SELECT MIN(actor) FROM authority)","UPDATE config SET v='true' WHERE k='production_authorization'"]:
  c.execute('BEGIN IMMEDIATE');c.execute(sql)
  ck(layout+' mutable authority tamper '+sql,D.gate(c,r,principal(a),manage=False)['code'],'LOCAL_FIXTURE_AUTHORITY_MISMATCH')
  c.rollback()
 ck(layout+' authority rollback',D.export(c),before)
 # Real transaction rollback after state or event write
 for inject in ['after_state','after_event']:
  try:D.gate(c,r,principal(a),inject=inject);raise AssertionError('expected rollback')
  except RuntimeError as e:ck(layout+' '+inject,str(e),'INJECTED_ROLLBACK')
  ck(layout+' rollback '+inject,D.export(c),before)
 # actual independent writers with separate connections: deterministic lock and stale retry
 c.execute('BEGIN IMMEDIATE');c2=D.connect(db,timeout=0)
 ck(layout+' writer busy',D.gate(c2,cmd(b,'reserve','b1',0),principal(b))['code'],'SQLITE_BUSY')
 out=D.gate(c,r,principal(a),manage=False);ck(layout+' first writer',out['code'],'RESERVED_FIXTURE');c.commit()
 ck(layout+' stale competing revision',D.gate(c2,cmd(b,'reserve','b1',0),principal(b))['code'],'STALE_REVISION')
 ck(layout+' second writer retry',D.gate(c2,cmd(b,'reserve','b1',1),principal(b))['code'],'RESERVED_FIXTURE');c2.close()
 # reopen on disk; original presence and stock remain
 c.close();c=D.connect(db);state=D.export(c);ck(layout+' replay same command after reopen',D.gate(c,r,principal(a)),out);ck(layout+' duplicate no state',D.export(c),state)
 ck(layout+' duplicate payload conflict',D.gate(c,r|{'world_us':D.S+1},principal(a))['code'],'COMMAND_ID_CONFLICT')
 # Crash after local mutation, before commit, in a separate process; SQLite recovery.
 crash="import sys,os;sys.path.insert(0,sys.argv[1]);import persisted as D;c=D.connect(sys.argv[2]);c.execute('BEGIN IMMEDIATE');c.execute('UPDATE stock SET remaining=0,revision=99');os._exit(9)"
 p=subprocess.run([sys.executable,'-c',crash,str(P),str(db)])
 ck(layout+' process death',p.returncode,9);ck(layout+' rollback after process death',D.export(c),state)
 gate(cmd(d,'reserve','d1',2),'RESERVED_FIXTURE',conn=c)
 gate(cmd(a,'complete','a-bad',3,evidence={'scope':'candidate'}),'EVIDENCE_UNRESOLVED',conn=c)
 gate(cmd(a,'complete','a-time',3,elapsed_real_us=115625001),'TIME_BUDGET_INVALID',conn=c)
 ra=cmd(a,'complete','a2',3,world_us=D.S+1000)
 gate(ra,'COMPLETED_FIXTURE',conn=c)
 gate(cmd(b,'cancel','b-regression',4,world_us=D.S+999),'TIME_REGRESSION',conn=c)
 gate(cmd(b,'cancel','b2',4,world_us=D.E),'CANCELLED_FIXTURE',conn=c)
 gate(cmd(d,'complete','d2',5,world_us=D.E),'COMPLETED_FIXTURE',conn=c)
 gate(cmd(b,'complete','b3',6,world_us=D.E),'NO_RESERVATION',conn=c)
 gate(cmd(b,'reserve','b4',6,world_us=D.E),'OUTSIDE_WINDOW',conn=c)
 final=D.export(c);projection=D.verify_projection(c);ck(layout+' final projection stock',projection['remaining'],1);ck(layout+' final projection events',projection['events'],6)
 ck(layout+' foreign keys',list(c.execute('PRAGMA foreign_key_check')),[]);ck(layout+' integrity',c.execute('PRAGMA integrity_check').fetchone()[0],'ok')
 # Corrupt projection and historical hash independently, verify replay catches.
 for sql in ['UPDATE stock SET remaining=2','UPDATE event SET event_sha=\'wrong\' WHERE seq=1']:
  c.execute('BEGIN');c.execute(sql)
  try:D.verify_projection(c);raise RuntimeError('missing detection')
  except AssertionError:ck(layout+' replay corruption detection '+sql,True,True)
  c.rollback()
 ck(layout+' restore logical state',D.export(c),final)
 c.close();c=D.connect(db);ck(layout+' separate reopened final state',D.export(c),final);ck(layout+' projection reopened',D.verify_projection(c),projection)
 c.close()
 (P/f'{layout}-ledger.json').write_text(json.dumps({'layout':layout,'logical_export':final,'projection':projection,'issuance_scope':'synthetic-only','actual_gameplay':False},ensure_ascii=False,indent=2)+'\n')
summary=dict(scope='actual SQLite transactions in isolated synthetic authority only',new_tests=len(T),new_pass=len(T),new_fail=0,old_r04_tests=681,old_r03_tests=472,old_r02_tests=396,old_boundary_tests=62,old_r04_exact=True,source_files_locked=len(J(P/'SOURCE-LOCK.json')['files']),nonself_total=49,nonself_persisted_fixture_resolved=49,catalogue_only_adapters=2,fixture_issued_rows=63,layouts_tested=2,synthetic_events_per_layout=6,actual_production_resolved=0,real_authority=False,production_authorization=False,actual_gameplay=False,actual_body_actions=0,actual_supply=False,persisted_sqlite_fixture=True)
for n,v in [('TRACK-SUMMARY.json',summary),('TESTS.json',T)]: (P/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(summary,indent=2))
