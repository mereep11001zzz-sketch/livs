"""R06 experiment only: execute upstream W142 and journal its observed state with R05 fixture.
No meal action is enacted by the native CLI; no production authority is granted."""
import hashlib,json,pathlib,subprocess,tempfile,sys,sqlite3,shutil
P=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(P/'ledger05'))
import persisted as db
N=P/'w142'
SOURCE='3fadb6a0b528159322c16410ca8af8971d62d94c'
ACTOR='liv:w131-aya'
KEY='reqR06'
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(path,x):path.write_text(json.dumps(x,indent=2,sort_keys=True,ensure_ascii=False)+'\n')
def read(path):return path.read_bytes()
def build(tmp):
 binary=tmp/'livs_block'
 cmd=['g++','-std=c++17','-O2','-I'+str(N/'prior/engine/src'),str(N/'src/main.cpp'),str(N/'prior/engine/src/asset.cpp'),str(N/'prior/engine/src/renderer.cpp'),'-lcrypto','-o',str(binary)]
 subprocess.run(cmd,check=True,capture_output=True)
 return binary
def run(binary,out,commands,state=None,expect=0):
 ret=subprocess.run([str(binary),str(N/'FX01-original.glb'),'--input','-',str(state or '-'),str(out),'0','1'],input=commands,text=True,capture_output=True)
 assert (ret.returncode==0)==(expect==0),(ret.returncode,ret.stderr)
 return ret
def trace(out):return [json.loads(x) for x in (out/'trace.jsonl').read_text().splitlines()]
def archive(src,dst):
 dst.mkdir(parents=True)
 for f in sorted(src.iterdir()):
  if f.is_file() and f.suffix!='.ppm':shutil.copyfile(f,dst/f.name)
def witness(out):
 files={k:sha(read(out/k)) for k in ['state.txt','state.txt.sha256','trace.jsonl','geometry.json','run.json']}
 state=(out/'state.txt').read_text().splitlines()
 r=trace(out)
 assert len(r)==2 and r[0]['action']=='door_A' and r[0]['result']=='accepted_changed' and r[0]['A']['revision']==1
 assert r[1]['action']=='move' and r[1]['player']==[-950,1100]
 assert state[2].split()[1]==ACTOR and state[2].split()[2:4]==['-950','1100']
 assert state[-1]==KEY+' A:90:aya:0 accepted_changed'
 assert (out/'state.txt.sha256').read_text().strip()==files['state.txt']
 return {'scope':'native-fixture-witness-only','source_commit':SOURCE,'asset_sha256':sha(read(N/'FX01-original.glb')),'files':files,'actor':ACTOR,'native_request':KEY,'native_tick':r[-1]['tick'],'native_result':'accepted_changed','native_kind':'FX01-door-and-move','physical_meal_evidence':False}
SCHEMA='''CREATE TABLE native_witness(event_seq INTEGER PRIMARY KEY REFERENCES event(seq),
 command_id TEXT UNIQUE NOT NULL, witness_sha TEXT NOT NULL UNIQUE, witness_json TEXT NOT NULL)'''
def q(actor='liv:w131-aya',cid='R06:reserve-aya',rev=0,action='reserve',layout='A-alt78'):
 return {'world':db.WORLD,'branch':db.BRANCH,'region':db.REGION,'epoch':db.EPOCH,'actual_gameplay':False,'production_authorization':False,'actor':actor,'seat':db.PLAN['layouts'][layout][actor],'command_id':cid,'expected_revision':rev,'world_us':db.S,'action':action}
def reject(code):return {'code':code,'production_authorization':False,'actual_gameplay':False}
def projection(c):
 out=db.verify_projection(c)
 for seq,cid,h,j in c.execute('SELECT * FROM native_witness ORDER BY event_seq'):
  data=json.loads(j);cmd,=c.execute('SELECT command FROM event WHERE seq=? AND cmd_id=?',(seq,cid)).fetchone()
  query=json.loads(cmd)
  assert query['native_witness_sha']==h==db.hh(data)
  assert query['actor']==data['actor'] and query['action']=='reserve'
  assert data['physical_meal_evidence'] is False
 out['witnesses']=c.execute('SELECT COUNT(*) FROM native_witness').fetchone()[0]
 assert out['witnesses']==c.execute("SELECT COUNT(*) FROM event WHERE json_extract(command,'$.native_witness_sha') IS NOT NULL").fetchone()[0]
 return out
def gate(c,query,principal,submitted,verified,inject=False):
 # This controlled local harness is not a network trust service. 'verified' is constructed
 # exclusively from exact-source native subprocess execution and an independent replay.
 if submitted!=verified:return reject('NATIVE_WITNESS_MISMATCH')
 if query.get('actor')!=verified['actor']:return reject('NATIVE_ACTOR_MISMATCH')
 # Native door/move is never evidence of meal completion. Keep R05 fixture unchanged.
 if query.get('action')!='reserve':return reject('NATIVE_ACTION_NOT_MEAL')
 query=dict(query,native_witness_sha=db.hh(verified))
 c.execute('BEGIN IMMEDIATE')
 try:
  r=db.gate(c,query,principal,manage=False)
  if r['code']!='RESERVED_FIXTURE':c.rollback();return r
  existing=c.execute('SELECT witness_sha FROM native_witness WHERE command_id=?',(query['command_id'],)).fetchone()
  if existing is not None:
   assert existing==(db.hh(verified),)
  else:
   if c.execute('SELECT 1 FROM native_witness WHERE witness_sha=?',(db.hh(verified),)).fetchone():
    c.rollback();return reject('NATIVE_WITNESS_ALREADY_USED')
   c.execute('INSERT INTO native_witness VALUES(?,?,?,?)',(r['event_seq'],query['command_id'],db.hh(verified),db.enc(verified)))
  if inject:raise RuntimeError('INJECTED_AFTER_WITNESS')
  c.commit();return r
 except BaseException:
  c.rollback();raise
def main():
 out=P/'evidence'
 if out.exists():shutil.rmtree(out)
 out.mkdir()
 checks=[]
 def check(name,value):
  checks.append({'name':name,'pass':bool(value)})
  assert value,name
 with tempfile.TemporaryDirectory(prefix='livs-r06-w142-') as t:
  t=pathlib.Path(t);binary=build(t)
  command='door A 90 '+KEY+' aya 0\nmove 1 0\n'
  (out/'input.txt').write_text(command)
  run(binary,t/'first',command);run(binary,t/'replay',command)
  w=witness(t/'first');check('native independent rerun exact',w==witness(t/'replay'))
  check('native FX01 actual door and player movement',w['native_tick']==2)
  check('native exact asset digest',w['asset_sha256']=='55405bf51596f536e8d10d1feb876ea454d08bc05eb7ef7cf1aec0964be1d217')
  run(binary,t/'reopen','',t/'first/state.txt')
  check('native reopen state byte-identical',read(t/'reopen/state.txt')==read(t/'first/state.txt'))
  follow='door A 90 '+KEY+' aya 0\ndoor B 90 denied aya 0\ndoor A 0 '+KEY+' aya 1\n'
  (out/'follow.txt').write_text(follow)
  run(binary,t/'follow',follow,t/'first/state.txt')
  check('native duplicate permission conflict', [r['result'] for r in trace(t/'follow')]==['duplicate_accepted_changed','denied_permission','denied_request_conflict'])
  check('native door revision unchanged',trace(t/'follow')[-1]['A']['revision']==1 and trace(t/'follow')[-1]['B']['revision']==0)
  badmeal=run(binary,t/'bad-command','meal aya\n',t/'first/state.txt',expect=1)
  check('native unsupported meal action rejected','bad command: meal' in badmeal.stderr)
  dump(out/'native-negative.json',{'meal_stderr':badmeal.stderr.strip(),'meal_exit':badmeal.returncode})
  # Modify state without changing digest: exact native SHA check must reject.
  bad=t/'changed.txt';bad.write_bytes(read(t/'first/state.txt')+b'\n')
  (t/'changed.txt.sha256').write_bytes(read(t/'first/state.txt.sha256'))
  ret=run(binary,t/'bad','',bad,expect=1)
  check('native save corruption rejected','save digest mismatch' in ret.stderr)
  for folder in ['first','replay','reopen','follow']:archive(t/folder,out/folder)
  dump(out/'witness.json',w)
 for layout in db.PLAN['layouts']:
  c=db.init(out/(layout+'.sqlite'),layout);c.execute(SCHEMA)
  base=projection(c);query=q(layout=layout);principal='fixture:principal:'+ACTOR
  bad=dict(w,native_tick=99)
  check(layout+' fake witness rejected',gate(c,query,principal,bad,w)['code']=='NATIVE_WITNESS_MISMATCH')
  check(layout+' wrong actor rejected',gate(c,q('liv:w131-ren',layout=layout),principal,w,w)['code']=='NATIVE_ACTOR_MISMATCH')
  check(layout+' wrong principal rejected',gate(c,query,'none',w,w)['code']=='LEASE_OR_SEAT_MISMATCH')
  check(layout+' production unauthorized',gate(c,dict(query,production_authorization=True),principal,w,w)['code']=='PRODUCTION_UNAUTHORIZED')
  try:gate(c,query,principal,w,w,inject=True)
  except RuntimeError as e:check(layout+' injected fault rollback',str(e)=='INJECTED_AFTER_WITNESS' and projection(c)==base)
  else:raise AssertionError('no injected exception')
  result=gate(c,query,principal,w,w)
  check(layout+' genuine native witness atomic fixture reserve',result['code']=='RESERVED_FIXTURE' and projection(c)['witnesses']==1)
  c.close();c=db.connect(out/(layout+'.sqlite'))
  before=projection(c)
  check(layout+' reopened sqlite receipt replay idempotent',gate(c,query,principal,w,w)==result and projection(c)==before)
  check(layout+' changed same request rejected',gate(c,dict(query,world_us=db.S+1),principal,w,w)['code']=='COMMAND_ID_CONFLICT')
  check(layout+' native witness cannot complete meal',gate(c,q(cid='complete',rev=1,action='complete',layout=layout),principal,w,w)['code']=='NATIVE_ACTION_NOT_MEAL')
  check(layout+' R05 gate independently rejects native witness as meal evidence',db.gate(c,dict(q(cid='finish',rev=1,action='complete',layout=layout),evidence=w),principal)['code']=='EVIDENCE_UNRESOLVED')
  check(layout+' physical stock not consumed',projection(c)==before and before['remaining']==3)
  dump(out/(layout+'-ledger.json'),dict(projection=before,tables=db.export(c),native_witness=list(c.execute('SELECT * FROM native_witness'))))
  # Digest binding to event prevents undetected mutation of witness payload.
  c.execute('BEGIN IMMEDIATE');c.execute("UPDATE native_witness SET witness_json=?", (db.enc(dict(w,native_tick=999)),))
  try:projection(c)
  except AssertionError:check(layout+' witness payload tamper detected',True)
  else:raise AssertionError('tampered witness accepted')
  finally:c.rollback()
  check(layout+' SQLite integrity',c.execute('PRAGMA integrity_check').fetchone()==('ok',) and not list(c.execute('PRAGMA foreign_key_check')))
  c.close()
 dump(P/'TESTS.json',checks)
 summary={'new_tests':len(checks),'new_pass':sum(c['pass'] for c in checks),'new_fail':sum(not c['pass'] for c in checks),'actual_native_W142':True,'persisted_sqlite_fixture':True,'actual_production_resolved':0,'actual_gameplay':False,'actual_body_actions':0,'actual_supply':False,'production_authorization':False,'native_cli_witnesses':1,'separate_sqlite_fixture_layouts':2,'native_source_commit':SOURCE,'prior_r05_commit':'b62db96d7dc31963cdf2af8c50c0469c21696ab7'}
 dump(P/'TRACK-SUMMARY.json',summary);print(json.dumps(summary))
if __name__=='__main__':main()
