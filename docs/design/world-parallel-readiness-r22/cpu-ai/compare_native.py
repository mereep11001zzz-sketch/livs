"""Matched controls, actual-route vs endpoint-only, and native restored suffix comparison."""
import pathlib,json,math
from verify_frontier_r22 import jwrite
from plan_oracle import ray
from audit_native import audit,fixture
H=pathlib.Path(__file__).resolve().parent;P=H.parent/'contract';E=P/'evidence'
def rows(c):return [json.loads(x) for x in (E/c/'trace.jsonl').read_text().splitlines()]
def main():
 tests=[];split={}
 def ck(n,x):tests.append({'test':n,'pass':bool(x)})
 for c in ['calibration','heldout-blocked','heldout-hidden','heldout-open','new-session','no-consent','no-contact','withdraw']:
  for f in ['trace.jsonl','physical.bin','sync.bin','grasp.bin']:
   ck(c+' initial equals canonical '+f,(E/('initial-'+c)/f).read_bytes()==(E/(c+'22')/f).read_bytes())
 o,b,h=[rows(c+'22') for c in ['heldout-open','heldout-blocked','heldout-hidden']]
 po,pb,ph=[json.loads((E/(c+'22')/'plan-22001.json').read_text()) for c in ['heldout-open','heldout-blocked','heldout-hidden']]
 com,start,points,rects=fixture(E/'heldout-blocked22'/'fixture.txt')
 a=(start[0]/1000,start[1]/1000);goal=(points[pb['choice'][0]]/1000,-.35)
 ck('heldout obstacle endpoint clear but direct swept line blocked',not any(ray(a,a,r,.15) or ray(goal,goal,r,.15) for r in rects) and any(ray(a,goal,r,.15) for r in rects))
 ck('heldout observed detour different from open first route',po['paths'][0]!=pb['paths'][0] and pb['paths'][0][-1]==po['paths'][0][-1] and pb['paths'][0][0][0]==start[0] and po['paths'][0][0][0]!=start[0])
 ck('blocked detour path all swept segments actual obstacle clear',all(not any(ray(x,y,r,.15) for r in rects) for x,y in zip([a]+[(q[0]/1000,q[1]/1000) for q in pb['paths'][0][:-1]],[(q[0]/1000,q[1]/1000) for q in pb['paths'][0]])))
 ck('same heldout geometry demand and selected 45/75N',po['reaction_mN']==pb['reaction_mN']==[45000,75000])
 ck('open and actual detour success physical outcome',all(r[-1]['sessions'][0]['group'][7]==220050 and r[-1]['actual_state'][5:9]==[45,75,0,0] for r in [o,b]))
 ck('hidden path honest defer no physical support',ph['rc']==1 and ph['choice']==[-1,-1] and not any(x['cmd'][5] or x['cmd'][11] for x in h) and h[-1]['sessions'][0]['group'][7]==0)
 for c in ['no-consent','no-contact','wrong-authority']:
  r=rows(c+'22');ck(c+' no authorized cap/outcome',not any(x['cmd'][5] or x['cmd'][11] for x in r) and all(x['group'][7]==0 for x in r[-1]['sessions']))
 w=rows('withdraw22');ck('withdraw shares same actual physical prefix through t900',[x['actual_state'] for x in o if x['advanced']]==[x['actual_state'] for x in w if x['advanced'] and x['tick']<=900])
 w0=next(x for x in w if x['tick']==900 and x['advanced']);ck('withdraw preserves prior accumulated synchronized credit but no current/whole outcome',w[-1]['sessions'][0]['progress'][0]==0 and w[-1]['sessions'][0]['progress'][2]==w0['sessions'][0]['progress'][2] and w[-1]['sessions'][0]['group'][7]==0)
 s=rows('new-session22');ss=s[-1]['sessions'];ck('same object actual current pose new baseline',ss[-1]['baseline_y']==next(x for x in s if x['tick']==900 and x['advanced'])['actual_state'][1] and ss[-1]['baseline_theta']==next(x for x in s if x['tick']==900 and x['advanced'])['actual_state'][2])
 ck('new session does not borrow old support credit',ss[0]['group'][7]==220050 and ss[1]['group'][7]==220060 and ss[1]['progress'][2]<=240 and ss[1]['baseline']!=ss[0]['baseline'])
 ck('actual stale old contact denied new session',any(x['action']=='X' and x['rc']<0 for x in s if x['tick']==900))
 # Optional exact split suites supplied by D, explicit target mapping.
 labels={'pending-consent':'heldout-open','post-plan':'heldout-open','mid-approach':'heldout-open','approach':'heldout-open','contact':'heldout-open','pre-support':'heldout-open','physical-support':'heldout-open','support':'heldout-open','one-contribution':'heldout-open','withdrawal':'withdraw','new-session':'new-session','renewal':'new-session','new-contact':'new-session'}
 for d in sorted(E.glob('r22-split-*')):
  label=d.name.removeprefix('r22-split-');j=E/('r22-join-'+label);prefix=P/'input'/('r22-prefix-'+label+'.txt')
  if not j.is_dir() or not prefix.is_file():continue
  # Determine target via exact combined trace, not label guess.
  joined=(d/'trace.jsonl').read_bytes()+(j/'trace.jsonl').read_bytes();matches=[x for x in ['heldout-open','heldout-blocked','heldout-hidden','calibration','withdraw','new-session','no-consent','no-contact','wrong-authority'] if joined==(E/(x+'22')/'trace.jsonl').read_bytes()]
  ck(label+' concatenated exact trace matches one canonical',len(matches)==1)
  if len(matches)!=1:continue
  target=matches[0];c=E/(target+'22')
  for f in ['physical.bin','sync.bin','grasp.bin','state.txt','state.txt.sha256']:ck(label+' final '+f+' exact',(j/f).read_bytes()==(c/f).read_bytes())
  x=audit(d,prefix,H/'liblivs_route_r22.so');ck(label+' independent prefix replay',not x['failures']);split[label]={'target':target,'checks':x['checks'],'grasp_sha256':x['grasp_sha256'],'sync_sha256':x['sync_sha256']}
 jwrite(H/'NATIVE-MATCHED.json',{'checks':len(tests),'failures':[x for x in tests if not x['pass']],'tests':tests,'split_prefixes':split,'prefix_independent_checks':sum(x['checks'] for x in split.values())})
 print([x for x in tests if not x['pass']]);return int(any(not x['pass'] for x in tests))
if __name__=='__main__':raise SystemExit(main())
