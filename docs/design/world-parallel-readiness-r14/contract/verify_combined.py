from pathlib import Path
import shutil,subprocess,json,hashlib,sys
P=Path(__file__).resolve().parent
I=P/'input'; E=P/'evidence'; B=P/'build/livs_w142_r08'; F=P/'w142-combined/FX01-original.glb'
T=E/'combined-audit';T.mkdir(exist_ok=True)
checks=[]
def ck(name,val,detail=None):checks.append({'name':name,'pass':bool(val),'detail':detail})
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def tr(p):return [json.loads(x) for x in (p/'trace.jsonl').read_text().splitlines()]
def run(n,name,cmd,state='-',opt=0,expected=0,manifest=None):
    out=T/(n+'-'+name)
    if out.exists():shutil.rmtree(out)
    c=T/(n+'-'+name+'.txt');c.write_text(cmd)
    r=subprocess.run([str(B),'--combined',str(F),str(I/(n+'.glb')),str(manifest or I/(n+'-fixture.tsv')),str(c),str(state),str(out),str(opt)],capture_output=True,text=True)
    (T/(n+'-'+name+'.log')).write_text(r.stdout+r.stderr)
    ck(n+' '+name+' exit',r.returncode==expected,r.stderr.strip())
    return out
oracle=json.loads((I/'CONTACT-ORACLE.json').read_text())
for v in oracle['variants']:
 n=v['layout']; raw=(I/(n+'-combined.txt')).read_text()
 baseline=run(n,'continuous',raw); r=tr(baseline);final=r[-1]
 ck(n+' door A idempotent B denied',[x['result'] for x in r[:3]]==['accepted_changed','duplicate_accepted_changed','denied_permission'])
 ck(n+' actual door probes exact',[x['hits'] for x in r[3:5]]==[['object:w141-fx01-A'],['object:w141-fx01-B']])
 advance=[x['tick'] for x in r if x['action']!='probe']
 ck(n+' one world tick sequence',advance==list(range(1,final['tick']+1)))
 ck(n+' autonomous schedule start and arrival',any(x['tick']==120 and x['peer'][0]==-950 and x['plan']==1 for x in r) and any(x['tick']==223 and x['peer'][0]==4200 and x['arrivals']==1 for x in r) and final['arrivals']==1)
 moves=[x for x in r if x['action']=='move'];cross=[x for x in moves if 4950<=x['player'][0]<=5050]
 ck(n+' contiguous seam crossing', [x['player'][0] for x in cross]==[4950,5000,5050],cross)
 ck(n+' exact retained R07 world stop',final['player']==([8800,700] if n.startswith('A') else [9350,3200]) and final['player_world_mm']==([29600,700,114150] if n.startswith('A') else [29700,700,111400]),final)
 hits=[x for x in r if x['last_contact']]
 ck(n+' real movement contact ID',len(hits)==3 and all(x['hits']==['cand:'+n+':table-R01/top'] for x in hits),len(hits))
 ck(n+' registered fixture world table exact',sha(baseline/'registry.tsv')==sha(E/n/'registry.tsv'))
 # Original root probe oracle translated to authoritative combined local frame.
 # Room boundary in prior isolated R07 is not boundary at joined seam; exclude only
 # geometry near old seam and explicitly test seam separately above.
 probes=[]; exp=[]
 for x in v['probes']:
  p=x['position_mm']; rad=x['radius_mm']; probes.append(f"probe {5000+p[0]} {p[1]} {p[2]} {rad}")
  exp.append(x['solid_contacts'])
 q=run(n,'probe-oracle','\n'.join(probes)+'\n')
 rows=tr(q)
 mism=[i for i,(a,b) in enumerate(zip(rows,exp)) if sorted(a['hits'])!=sorted(b)]
 ck(n+' all 134 imported contact oracle IDs',len(rows)==134 and not mism,mism)
 # True swept actor denial, legacy path within this same integrated world.
 deny=run(n,'door-sweep-denied','move 0 -1\n'*32+'move 1 0\n'*30+'door A 90 deny1 aya 0\n')
 ck(n+' swept door contact denied',tr(deny)[-1]['result']=='denied_contact' and tr(deny)[-1]['A']['angle']==0)
 # Reopen across seam and before peer completes. Saved authoritative block includes
 # doors, request ledger, peer and same furniture manifest.
 commands=raw.splitlines();cut=commands.index('move 1 0')+120
 a=run(n,'split-first','\n'.join(commands[:cut])+'\n');b=run(n,'split-resume','\n'.join(commands[cut:])+'\n',a/'state.txt')
 ck(n+' reopen exact full trace',tr(a)+tr(b)==r)
 for f in ('state.txt','state.txt.sha256','registry.tsv','render-last.ppm','geometry.json'):
  ck(n+' reopen exact '+f,sha(b/f)==sha(baseline/f))
 ck(n+' reopen initial image continuity',sha(a/'render-last.ppm')==sha(b/'render-first.ppm'))
 optimized=run(n,'meshopt',raw,opt=1);opt=json.loads((optimized/'meshopt.json').read_text())
 ck(n+' meshopt exact candidate geometry',opt['identity_preserved'] and opt['cache_vertices_after']<=opt['cache_vertices_before'] and opt['vertices_after']<opt['vertices_before'],opt)
 for f in ('state.txt','trace.jsonl','registry.tsv','render-first.ppm','render-last.ppm','geometry.json'):
  ck(n+' meshopt exact '+f,sha(optimized/f)==sha(baseline/f))
 # Tamper state and explicitly recalculate digest; causal revision checker should reject.
 bad=T/(n+'-semantic.state');bad.write_bytes((baseline/'state.txt').read_bytes().replace(b'90 1 aya',b'90 3 aya'))
 Path(str(bad)+'.sha256').write_text(sha(bad)+'\n');run(n,'semantic-tamper','wait 1\n',bad,expected=1)
 # Layout substitution.
 other='B-full-test-room' if n.startswith('A') else 'A-alt78'
 run(n,'reject-cross-layout','wait 1\n',E/other/'state.txt',expected=1)
 # Saved registry pin must bind manifest content, even syntactically valid reorder.
 m=T/(n+'-reordered.tsv');lines=(I/(n+'-fixture.tsv')).read_text().splitlines();m.write_text('\n'.join(lines[:4]+list(reversed(lines[4:])))+'\n')
 run(n,'reject-manifest-drift','wait 1\n',baseline/'state.txt',manifest=m,expected=1)
res={'scope':'two layout joined world, one authority Scene, CPU, meshoptimizer static candidate','PASS':sum(x['pass'] for x in checks),'FAIL':sum(not x['pass'] for x in checks),'checks':checks}
(E/'combined-results.json').write_text(json.dumps(res,indent=2)+'\n');print(res['PASS'],res['FAIL'])
for x in checks:
 if not x['pass']:print('FAIL',x)
sys.exit(bool(res['FAIL']))
