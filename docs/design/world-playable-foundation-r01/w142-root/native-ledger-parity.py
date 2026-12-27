"""Independent comparison: same actual commands in native fixture and preserved W141 SQLite. Narrow unlocked/no-contact subset; separate stores, no shared runtime authority."""
import sys, pathlib, tempfile, subprocess, json, hashlib
base=pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/'w141-ledger')); import door_ledger as d
engine=base/'w142-engine'
commands=[
("A",37,"parity-001","aya",0),
("B",90,"parity-002","aya",0),
("A",37,"parity-003","ren",1),
("A",0,"parity-004","ren",0),
("B",65,"parity-005","sora",0),
("A",0,"parity-006","ren",1),
("A",0,"parity-006","ren",1),
("B",0,"parity-007","sora",1),
("B",77,"parity-008","ren",2),
("A",12,"parity-009","tomo",2)]
with tempfile.TemporaryDirectory() as td:
 t=pathlib.Path(td); source=t/'commands.txt'
 source.write_text(''.join('door %s %d %s %s %d\n'%c for c in commands))
 run=subprocess.run([str(engine/'build/livs_block'),str(engine/'FX01-original.glb'),'--run',str(source),'-',str(t/'native'),'0','1'],capture_output=True,text=True)
 if run.returncode!=0: raise RuntimeError(run.stderr)
 traces=[json.loads(x) for x in (t/'native/trace.jsonl').read_text().splitlines()]
 database=t/'ledger.sqlite';d.create(database); out=[]
 for row,c in zip(traces,commands):
  name,angle,req,who,rev=c
  actor={'aya':d.AYA,'ren':d.REN,'sora':d.SORA,'tomo':d.TOMO}[who]
  r=d.submit(database,d.cmd(req,actor,'set_door_angle',{'door_id':{'A':d.A,'B':d.B}[name],'target_deg':angle,'expected_revision':rev},0))
  l=d.verify(database)['state']['doors']; status=row['result']
  same_status=r['status']==('accepted' if ('accepted' in status) else 'denied')
  # Duplicate exact request may echo prior accepted status from both.
  same_state=all(row[k]['angle']==l[v]['angle_deg'] and row[k]['revision']==l[v]['revision'] and row[k]['id']==v for k,v in [('A',d.A),('B',d.B)])
  out.append({'command':c,'native':row,'ledger':r,'ledger_doors':l,'same_status':same_status,'same_pose_identity_revision':same_state})
 report={'scope':'actual native runtime vs actual original W141 SQLite, independent stores, unlocked/no contacts within parity fixture only. Does not attest shared storage or broad gameplay authority.','binary_sha256':hashlib.sha256((engine/'build/livs_block').read_bytes()).hexdigest(),'cases':out,'pass':len(traces)==len(commands) and all(x['same_status'] and x['same_pose_identity_revision'] for x in out)}
 (base/'w142-root/native-ledger-parity.json').write_text(json.dumps(report,indent=2)+'\n')
 print('same state/results',sum(x['same_status'] and x['same_pose_identity_revision'] for x in out),'/',len(out))
