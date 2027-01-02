import csv,json,pathlib,hashlib,subprocess,shutil,sys
P=pathlib.Path(__file__).resolve().parent;I=P/'input';E=P/'evidence';T=E/'r09-audit';T.mkdir(exist_ok=True);B=P/'build/livs_w142_r09'
A='A-alt78';Z='B-full-test-room'
receipt=I/'e1/W142-A-decision.tsv';model=I/'e1/W142-A-model.json';obs=I/'e1/W142-A-observation.json';trust=I/'e1/trust.tsv'
checks=[]
def ck(name,x,detail=None):checks.append({'name':name,'pass':bool(x),'detail':detail})
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def tr(p):return [json.loads(x) for x in (p/'trace.jsonl').read_text().splitlines()]
def led(p):return list(csv.DictReader((p/'render-ledger.tsv').open(),delimiter='\t'))
def run(name,cmd,layout=A,state='-',opt=0,expected=0,files=None):
 out=T/name
 if out.exists():shutil.rmtree(out)
 c=T/(name+'.cmd');c.write_text(cmd)
 r=subprocess.run([str(B),'--r09',str(P/'w142-r09/FX01-original.glb'),str(I/(layout+'.glb')),str(I/(layout+'-fixture.tsv')),str(c),str(state),str(out),str(opt),*map(str,files or (receipt,model,obs,trust))],capture_output=True,text=True)
 (T/(name+'.log')).write_text(r.stdout+r.stderr)
 ck(name+' exit',r.returncode==expected,r.stderr.strip())
 return out
standalone={int(x['tick']):[float(x[c]) for c in ('x_mm','y_mm','z_mm','qx','qy','qz','qw')] for x in csv.DictReader((I/'E3-standalone-pose.csv').open()) if x['phase']=='continuous'}
raw=(I/(A+'-r09.txt')).read_text()
full=run('continuous',raw);r=tr(full);end=r[-1]
ck('actual learned selected step',r[0]['result']=='accepted' and r[0]['tick']==1 and r[0]['player']==[-1000,1050])
ck('duplicate no extra time action/physics',r[1]['result']=='duplicate_accepted' and all(r[1][k]==r[0][k] for k in ('tick','player','household','physics_tick')))
ck('door auth idempotent',[x['result'] for x in r[2:5]]==['accepted_changed','duplicate_accepted_changed','denied_permission'])
ck('one shared tick exact',[x['tick'] for i,x in enumerate(r) if i!=1]==list(range(1,end['tick']+1)))
ck('physics tied to all scene ticks',all(x['physics_tick']==x['tick'] for x in r))
ck('standalone actual Jolt output pose exact each tick',all(x['household']['pose']==standalone[x['tick']] for x in r))
l=led(full)
ck('authoritative render ledger tick sequence',[int(x['tick']) for x in l]==list(range(0,end['tick']+1)))
ck('render ledger actual Jolt exact each tick',all([float(x[k]) for k in ('x_mm','y_mm','z_mm','qx','qy','qz','qw')]==standalone[int(x['tick'])] for x in l))
# Renderer records committed snapshots, not guesses or duplicates.
ck('actual household moved',float(l[-1]['x_mm'])>float(l[0]['x_mm'])+1)
ck('dynamic contact exact physical OBB ID',sum(x['hits']==['object:r09-household-box'] for x in r)==3)
ck('static furniture physical contact preserved',sum(x['hits']==['cand:A-alt78:table-R01/top'] for x in r)==3)
ck('contact detour actual route endpoint',end['player']==[8800,700] and end['contacts']==6 and end['player_world_mm']==[29600,700,114150])
ck('autonomous errand concurrent exact arrival',any(x['tick']==223 and x['peer']==[4200,1800] and x['arrivals']==1 for x in r) and end['arrivals']==1)
ck('original fixture registry exact',sha(full/'registry.tsv')==sha(E/A/'registry.tsv'))
for fn in ('state.txt','state.txt.sha256','physics.bin','trace.jsonl','render-ledger.tsv','render-first.ppm','render-last.ppm','geometry.json','registry.tsv'):
 ck('fresh repeat '+fn,sha(full/fn)==sha(E/A/fn))
opt=run('optimized',raw,opt=1)
for fn in ('state.txt','physics.bin','trace.jsonl','render-ledger.tsv','render-first.ppm','render-last.ppm','geometry.json'):
 ck('meshopt candidate exact '+fn,sha(full/fn)==sha(opt/fn))
cmd=raw.splitlines()
# Reopen after accepted at tick1 (while physically moving), before household contact,
# and after household contact (different real solver states).
for cut in (1,100,142):
 a=run(f'cut{cut}-first','\n'.join(cmd[:cut])+'\n')
 b=run(f'cut{cut}-resume','\n'.join(cmd[cut:])+'\n',state=a/'state.txt')
 ck(f'cut{cut} exact trace',tr(a)+tr(b)==r)
 ck(f'cut{cut} ledger continuity',led(a)+led(b)[1:]==l)
 for fn in ('state.txt','physics.bin','render-last.ppm','geometry.json','registry.tsv'):
  ck(f'cut{cut} exact {fn}',sha(b/fn)==sha(full/fn))
 ck(f'cut{cut} initial render continuity',sha(a/'render-last.ppm')==sha(b/'render-first.ppm'))
wrong=run('wrong-layout',(I/(Z+'-r09.txt')).read_text(),layout=Z)
ck('receipt cannot jump world',tr(wrong)[0]['result']=='denied_authority' and tr(wrong)[0]['tick']==0 and tr(wrong)[-1]['receipt_accepted']==False)
stale=run('stale','wait 1\nlearned\n')
ck('stale receipt no accepted event/time',tr(stale)[-1]['result']=='denied_stale_tick' and tr(stale)[-1]['tick']==1 and tr(stale)[-1]['player']==[-1000,1100])
run('cross-layout-state','wait 1\n',layout=Z,state=full/'state.txt',expected=1)
# Model/receipt tampering, even with self-pinned changed hash, fails frozen benchmark trust.
for tag,idx in [('receipt',0),('model',1),('obs',2)]:
 files=[receipt,model,obs,trust]
 edit=T/(tag+'-mutated');edit.write_bytes(files[idx].read_bytes()+b'\n');files[idx]=edit
 run('invalid-'+tag,'learned\n',expected=1,files=files)
 pin=T/(tag+'-fake-trust.tsv');pin.write_text('LIVS_R09_TRUST_1\t'+'\t'.join(sha(p) for p in files[:3])+'\n');files[3]=pin
 run('self-pinned-'+tag,'learned\n',expected=1,files=files)
# Physics bytes modified and external digest updated; still fail exact independently replayed checkpoint.
bad=T/'bad-checkpoint';bad.mkdir(exist_ok=True)
phys=bytearray((full/'physics.bin').read_bytes());phys[-1]^=1;(bad/'physics.bin').write_bytes(phys)
state=full.joinpath('state.txt').read_text().replace(sha(full/'physics.bin'),sha(bad/'physics.bin'));(bad/'state.txt').write_text(state);(bad/'state.txt.sha256').write_text(sha(bad/'state.txt')+'\n')
run('checkpoint-semantic-tamper','wait 1\n',state=bad/'state.txt',expected=1)
bad2=T/'bad-pose';bad2.mkdir(exist_ok=True);shutil.copyfile(full/'physics.bin',bad2/'physics.bin');state=full.joinpath('state.txt').read_text().replace('6014.6622657775879','6016.6622657775879');(bad2/'state.txt').write_text(state);(bad2/'state.txt.sha256').write_text(sha(bad2/'state.txt')+'\n')
run('pose-semantic-tamper','wait 1\n',state=bad2/'state.txt',expected=1)
res={'scope':'R09 fixture native single clock; physically simulated Jolt box and CPU render + frozen learned decision, not production','PASS':sum(c['pass'] for c in checks),'FAIL':sum(not c['pass'] for c in checks),'checks':checks}
(E/'r09-results.json').write_text(json.dumps(res,indent=2)+'\n')
print(res['PASS'],res['FAIL'])
for c in checks:
 if not c['pass']:print('FAIL',c)
sys.exit(bool(res['FAIL']))
