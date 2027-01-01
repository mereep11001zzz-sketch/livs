"""Independent C++ candidate test using R07 authored oracle. No real body or production."""
import pathlib,json,subprocess,hashlib,sys,shutil
P=pathlib.Path(__file__).resolve().parent;W=P.parent;R=P.parents[1]/'parallel-r05'
binary=pathlib.Path(sys.argv[1]).resolve() if len(sys.argv)>1 else (W/'contract/evidence/w142_fixture').resolve()
O=json.loads((P/'CONTACT-ORACLE.json').read_text());M=json.loads((P/'FIXTURE-REGISTRY-INPUT.json').read_text());records=[];tests=[]
def ck(n,g,e):tests.append({'name':n,'observed':g,'expected':e,'passed':g==e});assert g==e,n
def H(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def run(name,mode,commands,state='-',expect=0,asset_name=None,manifest_name=None):
 root=P/'native-oracle-evidence';root.mkdir(exist_ok=True)
 out=root/(name+'-'+mode)
 if out.exists():shutil.rmtree(out)
 cp=subprocess.run([str(binary),'--fixture-registry',str(R/'root'/(asset_name or name+'.glb')),str(P/(manifest_name or name+'-fixture.tsv')),str(commands),str(state),str(out)],capture_output=True,text=True)
 (root/(name+'-'+mode+'.log')).write_text(cp.stdout+cp.stderr+'returncode='+str(cp.returncode)+'\n')
 ck(name+' '+mode+' return code',cp.returncode==0,expect==0)
 return out
def traces(d):return [json.loads(l) for l in (d/'trace.jsonl').read_text().splitlines() if l.strip()]
for v in O['variants']:
 name=v['layout'];m=next(r for r in M['variants'] if r['layout']==name);o=m['world_origin_mm'];p=P/(name+'-contact-probes.txt')
 d=run(name,'probe',p);trace=traces(d)
 ck(name+' spawn+134 read-only probes',len(trace),1+v['probe_count'])
 for i,r in enumerate(v['probes']):
  a=trace[i+1];ck(name+' probe '+str(i)+' action',a['action'],'probe');ck(name+' probe '+str(i)+' exact contact IDs',sorted(a['hits']),r['solid_contacts']);ck(name+' probe '+str(i)+' not advance clock',a['tick'],0)
  ck(name+' probe '+str(i)+' player unmodified',a['player'],[200,200])
 ck(name+' fixture probe immutable world pos',trace[-1]['player_world_mm'],[o[0]+200,o[1]+700,o[2]+200])
 path=P/(name+'-contact-walk.txt');d=run(name,'walk',path);t=traces(d)
 ck(name+' first contact step',next(r['tick'] for r in t if r['last_contact']),v['first_guarded_contact_step'])
 ck(name+' independent exact expected stop',t[-1]['player'],v['expected_stop_xz_mm'])
 ck(name+' actual contact count',t[-1]['contacts'],3)
 ck(name+' readback world origin binding',t[-1]['player_world_mm'],[o[0]+v['expected_stop_xz_mm'][0],o[1]+700,o[2]+v['expected_stop_xz_mm'][1]])
 empty=P/'resume-empty.txt';empty.write_text('')
 e=run(name,'reopen',empty,d/'state.txt')
 ck(name+' save reopened byte identity',H(d/'state.txt'),H(e/'state.txt'))
 ck(name+' save digest exact',H(d/'state.txt'),(d/'state.txt.sha256').read_text().strip())
 # same fresh output from unchanged input
 q=run(name,'walk-replay',path)
 for f in ['state.txt','trace.jsonl','registry.tsv','render-last.ppm']:ck(name+' replay '+f,H(q/f),H(d/f))
 # Deny different layout/GLB binding and same-state incompatible manifest/asset.
 other=next(x['layout'] for x in O['variants'] if x['layout']!=name)
 run(name,'wrong-asset',path,expect=1,asset_name=other+'.glb')
 run(name,'wrong-layout-state',empty,d/'state.txt',expect=1,asset_name=other+'.glb',manifest_name=other+'-fixture.tsv')
 # immutable results: keep original render-first/last only for walk/probe; duplicate PPMs are exact and entire source retained.
 records.append({'layout':name,'registered':True,'probes':v['probe_count'],'expected_contacts':v['solid_hit_count'],'walk_expected_stop_mm':v['expected_stop_xz_mm'],'first_contact_step':v['first_guarded_contact_step'],'state_sha256':H(d/'state.txt'),'actual_actor_body':False,'actual_gameplay':False})
out={'scope':'independent actual W142 CLI sphere-AABB probe and contact walk inside candidate zone; no measured body or production','records':records,'tests':tests,'passed':len(tests),'failed':0,'actual_body_actions':0,'production_authorization':False}
(P/'NATIVE-ORACLE-RESULTS.json').write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n');print('native oracle',len(tests),'checks')
