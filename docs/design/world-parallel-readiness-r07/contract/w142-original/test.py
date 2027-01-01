import hashlib, json, pathlib, subprocess, sys, tempfile, shutil
from pathlib import Path
P=Path(__file__).resolve().parent
BIN=P/'build/livs_block'; ASSET=P/'FX01-original.glb'
OUT=P/'evidence'; OUT.mkdir(exist_ok=True)
checks=[]
def gate(name,cond,detail=None):
 checks.append({'gate':name,'pass':bool(cond),'detail':detail})
 if not cond: print('FAIL',name,detail,flush=True)
def run(name,script,state='-',cadence=0,detail=1,stdin=False,asset=ASSET,expected=0):
 p=OUT/name; cmd=OUT/(name+'.commands.txt');cmd.write_text(script)
 assert not p.exists(),p
 command=[str(BIN),str(asset),'--input' if stdin else '--run','-' if stdin else str(cmd),str(state),str(p),str(cadence),str(detail)]
 r=subprocess.run(command,input=script if stdin else None,text=True,capture_output=True)
 (OUT/(name+'.stdout.txt')).write_text(r.stdout);(OUT/(name+'.stderr.txt')).write_text(r.stderr)
 gate(name+' exit',r.returncode==expected, {'returncode':r.returncode,'stderr':r.stderr})
 return p
def trace(p):return [json.loads(x) for x in (p/'trace.jsonl').read_text().splitlines()]
def state(p):return (p/'state.txt').read_bytes()
def file(p,n):return (p/n).read_bytes()
def ppm(p,n='render-last.ppm'):return file(p,n)
standard=(P/'standard.txt').read_text()
a=run('no-loop',standard); b=run('cadence60',standard,cadence=60); c=run('cadence120',standard,cadence=120); d=run('detail0',standard,cadence=60,detail=0); e=run('stdin',standard,stdin=True)
for name,p in [('60',b),('120',c),('detail',d),('stdin',e)]:
 gate('state exact '+name,state(a)==state(p));gate('equal-tick trace exact '+name,file(a,'trace.jsonl')==file(p,'trace.jsonl'))
gate('render actually changed detail',ppm(a)!=ppm(d))
gate('same detail, same render',all(ppm(a)==ppm(p) for p in (b,c,e)))
gate('initial vs final changes pixels',ppm(a,'render-first.ppm')!=ppm(a))
rows=trace(a);f=rows[-1]
gate('A opens once B untouched',(f['A']['angle'],f['A']['revision'],f['B']['angle'],f['B']['revision'])==(90,1,0,0))
gate('duplicate exact',rows[121]['result']=='duplicate_accepted_changed')
gate('idle world autonomy',rows[119]['plan']==1 and rows[119]['peer'][0]==-950 and f['plan']==2 and f['arrivals']==1)
gate('high probe real asset',f['result']=='contact')
gate('cadence counts',[json.loads((p/'run.json').read_text())['synthetic_draw_calls'] for p in (a,b,c,d)]==[0,243,486,243])
first=run('split-first','door A 90 req1 aya 0\nwait 120\n')
second=run('split-second','door A 90 req1 aya 0\nwait 120\nprobe A 0 2035 -475 5\n',state=first/'state.txt')
gate('reopen state exact',state(a)==state(second));gate('reopen full trace exact',file(a,'trace.jsonl')==file(first,'trace.jsonl')+file(second,'trace.jsonl'));gate('reopen initial render equals prev final',ppm(first)==ppm(second,'render-first.ppm'));gate('reopen last render matches full',ppm(a)==ppm(second))
held=run('heldout37','door A 37 req37 ren 0\nprobe A 379 2035 -286 5\nwait 10\ndoor B 90 req2 aya 0\ndoor A 90 req3 aya 0\ndoor A 20 req37 ren 1\n')
r=trace(held);gate('heldout independent 37',(r[0]['A']['angle'],r[-1]['A']['angle'],r[-1]['B']['angle'])==(37,37,0));gate('heldout high sphere 37',r[1]['result']=='contact');gate('invalid permission/revision/conflict',[x['result'] for x in r[-3:]]==['denied_permission','denied_revision','denied_request_conflict'])
sweep=run('swept-contact','sweep A 90 500 1000 -500 5\nprobe A 500 1000 -500 5\nsweep A 90 500 1000 500 5\n')
gate('between endpoints detected',[x['result'] for x in trace(sweep)]==['contact','clear','clear'])
# Native sphere can move to approach one door; exact coordinate ensures touching swept angle before accepting rotation.
movement=run('movement-contact','move 1 0\n'*30+'move 0 -1\n'*18+'move 0 -1\n'*10)
gate('actual movement contact',trace(movement)[-1]['contacts']>0)
# At x=500, z=-500, after moving past closed leaf around hinge, opening from closed blocked mid-sweep.
blocked=run('blocked-door','move 0 -1\n'*32+'move 1 0\n'*30+'door A 90 deny1 aya 0\n')
gate('actual swept actor sphere denies opening',trace(blocked)[-1]['result']=='denied_contact' and trace(blocked)[-1]['A']['angle']==0,trace(blocked)[-1])
for name,script in [('badangle','door A 91 bad aya 0\n'),('badtick','wait 0\n'),('badnum','move 01 0\n'),('unknown','door C 90 unkn aya 0\n')]:run(name,script,expected=1)
bad=OUT/'mutated.glb';mut=bytearray(ASSET.read_bytes());mut[-1]^=1;bad.write_bytes(mut)
run('wrong-asset','wait 1\n',asset=bad,expected=1)
invalid=OUT/'invalid-state.txt';invalid.write_bytes(state(a)+b'garbage\n');Path(str(invalid)+'.sha256').write_text(hashlib.sha256(invalid.read_bytes()).hexdigest()+'\n');run('trailing-state','wait 1\n',state=invalid,expected=1)
tampered=OUT/'bad-revision.txt';tampered.write_bytes(state(a).replace(b'90 1 aya',b'90 3 aya'));Path(str(tampered)+'.sha256').write_text(hashlib.sha256(tampered.read_bytes()).hexdigest()+'\n');run('semantic-tamper','wait 1\n',state=tampered,expected=1)
bad_digest=OUT/'bad-digest.txt';bad_digest.write_bytes(state(a));Path(str(bad_digest)+'.sha256').write_text('0'*64+'\n');run('bad-digest','wait 1\n',state=bad_digest,expected=1)
report={'passed':sum(x['pass'] for x in checks),'failed':sum(not x['pass'] for x in checks),'checks':checks,'scope':'Cloud native C++ fixture, synthetic cadence not measured FPS; no in-loop rendering at cadence 0; endpoints always actual CPU render'}
(OUT/'results.json').write_text(json.dumps(report,indent=2)+'\n')
print(report['passed'],report['failed'],flush=True)
sys.exit(bool(report['failed']))
