"""Actual W141 SQLite verified pose snapshot -> native load/start render.
It only imports two door angles/revisions. Native actor/errand seed and request cache are fixture-only; no live synchronization or writeback.
"""
from pathlib import Path
import sys,json,hashlib,tempfile,subprocess
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'w141-ledger'));import door_ledger as d
PIN='55405bf51596f536e8d10d1feb876ea454d08bc05eb7ef7cf1aec0964be1d217'
eng=ROOT/'w142-engine'
def canon(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
def snapshot_to_fixture(r):
 s=r['state']; assert hashlib.sha256(canon(s)).hexdigest()==r['state_hash']
 assert (s['world_id'],s['branch_id'],s['door_contract_sha256'])==('world:w131-fixture','branch:main','612c17718f0521342c9c007ddb5c4a3ece2687eb5974c6dbc5bed1b29706313e')
 assert set(s['doors'])=={d.A,d.B} and not s['obstacles']
 lines=['LIVS-BLOCK 1',PIN,'1 liv:w131-aya -1000 1100 liv:w131-ren -1000 1800 0 0 0 0']
 for key,x,owner,code in [(d.A,0,d.AYA,'aya'),(d.B,3000,d.SORA,'sora')]:
  v=s['doors'][key]
  assert v['design_id']=='FX01' and v['hinge_mm']==[x,0] and v['owner']==owner and v['grants']==[d.REN] and v['locked'] is False
  assert type(v['angle_deg']) is int and 0<=v['angle_deg']<=90 and type(v['revision']) is int and v['revision']>=0
  lines.append(f"{key} {x} 0 {v['angle_deg']} {v['revision']} {code} ren")
 return '\n'.join(lines+['1','native-import-37 A:37:aya:0 accepted_changed',''])
with tempfile.TemporaryDirectory() as td:
 td=Path(td); f=td/'ledger.sqlite';d.create(f);result=d.submit(f,d.cmd('native-import-37',d.AYA,'set_door_angle',{'door_id':d.A,'target_deg':37,'expected_revision':0},0));assert result['status']=='accepted'
 snap=d.verify(f); state=snapshot_to_fixture(snap)
 target=ROOT/'w142-root/snapshot-native-37';target.mkdir(exist_ok=True)
 input=td/'state.txt';input.write_text(state);Path(str(input)+'.sha256').write_text(hashlib.sha256(state.encode()).hexdigest()+'\n');cmd=td/'empty.txt';cmd.write_text('')
 output=td/'native'
 run=subprocess.run([str(eng/'build/livs_block'),str(eng/'FX01-original.glb'),'--run',str(cmd),str(input),str(output),'0','1'],capture_output=True,text=True)
 if run.returncode: raise RuntimeError(run.stderr)
 assert (output/'state.txt').read_text()==state
 pose=json.loads((output/'render-first.json').read_text());geo=json.loads((output/'geometry.json').read_text())
 assert pose['tick']==1 and pose['A']['angle']==37 and pose['B']['angle']==0 and pose['A']['revision']==1
 assert all(x['corner_error_m']<1e-6 for x in geo['final_state_mesh'])
 for name in ['state.txt','state.txt.sha256','render-first.ppm','render-first.json','geometry.json','run.json']:
  (target/name).write_bytes((output/name).read_bytes())
 (target/'w141-verified-source.json').write_text(json.dumps(snap,indent=2)+'\n')
 (target/'binding.json').write_text(json.dumps({'scope':'Verified W141 SQLite pose fields imported into native fixture; accepted event and native fixture tick 1; source world state and native runtime separate, no ledger writeback or actor transfer; native source and exact mesh pin verified.','source_state_hash':snap['state_hash'],'source_head_hash':snap['head_hash'],'native_state_sha256':hashlib.sha256(state.encode()).hexdigest(),'native_binary_sha256':hashlib.sha256((eng/'build/livs_block').read_bytes()).hexdigest(),'asset_sha256':PIN,'PASS':True},indent=2)+'\n')
 print('actual verified snapshot->native id/angle/rev->render at unchanged fixture tick 1; A37/B0')
