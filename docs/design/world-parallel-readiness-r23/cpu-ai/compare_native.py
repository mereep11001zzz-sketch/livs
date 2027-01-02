"""Matched actual native controls and exact split/join replay comparison."""
import pathlib,json,math
from verify_frontier_r23 import jwrite
from plan_oracle import ray_float
from audit_native import audit,fixture
H=pathlib.Path(__file__).resolve().parent;P=H.parent/'contract';E=P/'evidence'
def rows(c):return [json.loads(x) for x in (E/c/'trace.jsonl').read_text().splitlines()]
def main():
 tests=[];splits={}
 def ck(n,x):tests.append({'test':n,'pass':bool(x)})
 cases=['calibration','general-open','general-blocked','grazing-hidden','weak-body','wide-reach','insufficient-cap','wrong-authority','no-consent','new-session','withdraw']
 for c in cases:
  a=E/('initial-'+c);b=E/(c+'23')
  for f in ['physical.bin','sync.bin','grasp.bin']:ck(c+' initial canonical '+f,(a/f).read_bytes()==(b/f).read_bytes())
  aa,bb=rows('initial-'+c),rows(c+'23')
  ck(c+' initial same canonical excluding corrected diagnostic result',[{k:([{a:b for a,b in y.items() if a!='config'} for y in v] if k=='sessions' else v) for k,v in x.items() if k!='result'} for x in aa]==[{k:([{a:b for a,b in y.items() if a!='config'} for y in v] if k=='sessions' else v) for k,v in x.items() if k!='result'} for x in bb])
 o,b,w=[rows(c+'23') for c in ['general-open','general-blocked','weak-body']]
 po,pb,pw=[json.loads((E/(c+'23')/'plan-23001.json').read_text()) for c in ['general-open','general-blocked','weak-body']]
 cfg,start,points,rects=fixture(E/'general-blocked23'/'fixture.txt');L,half,com,weight,*_=cfg;rr=[[v/1000 for v in r] for r in rects]
 a=(start[0]/1000,start[1]/1000);goal=(points[pb['choice'][0]]/1000,-((half+310+49)//50)*.05)
 ck('actual variable blocked endpoint clear but direct swept line intersects',not any(ray_float(a,a,r,.15) or ray_float(goal,goal,r,.15) for r in rr) and any(ray_float(a,goal,r,.15) for r in rr))
 ck('actual observed detour differs, same endpoint',po['paths'][0]!=pb['paths'][0] and po['paths'][0][-1]==pb['paths'][0][-1])
 ck('same variable point selection and exact 49/91N prediction',po['reaction_mN']==pb['reaction_mN']==pw['reaction_mN']==[49000,91000] and po==pw)
 ck('same actual geometric hand force succeeds normal/blocked',all(r[-1]['sessions'][0]['group'][7]==230050 and abs(r[-1]['actual_state'][5]-49)<1e-7 and abs(r[-1]['actual_state'][6]-91)<1e-7 for r in [o,b]))
 op,wp=o[-1]['actual_state'],w[-1]['actual_state']
 ck('weak body same measured hand force and no beam bench',max(abs(op[i]-wp[i]) for i in range(5,9))<1e-7 and op[7]==op[8]==wp[7]==wp[8]==0)
 ck('weak body actual bumper supports deficit not Liv',op[46]==op[56]==0 and wp[46]>20 and wp[56]==0 and wp[43]<-.10 and wp[63]==0 and op[63]==1)
 ck('weak body actual geometric contact and no shared credit',wp[38]==wp[39]==1 and w[-1]['sessions'][0]['progress'][2]==0 and w[-1]['sessions'][0]['group'][7]==0)
 for c in ['grazing-hidden','wide-reach','insufficient-cap','wrong-authority','no-consent']:
  r=rows(c+'23');ck(c+' no actual cap/outcome',not any(x['cmd'][5] or x['cmd'][11] for x in r) and all(x['group'][7]==0 for x in r[-1]['sessions']))
 v=rows('withdraw23');prior=next(x for x in v[::-1] if x['advanced'] and x['mask']==3)
 ck('withdraw matched physical prefix until actual withdrawal',[x['actual_state'] for x in o if x['advanced'] and x['tick']<=prior['tick']]==[x['actual_state'] for x in v if x['advanced'] and x['tick']<=prior['tick']])
 ck('withdraw previous credit retained no new shared outcome',v[-1]['sessions'][0]['progress'][0]==0 and v[-1]['sessions'][0]['progress'][2]==prior['sessions'][0]['progress'][2] and v[-1]['sessions'][0]['group'][7]==0)
 n=rows('new-session23');ns=n[-1]['sessions'];ck('new actual session independent outcome and baseline',ns[0]['group'][7]==230050 and ns[1]['group'][7]==230060 and ns[0]['baseline']!=ns[1]['baseline'] and ns[1]['progress'][2]<=240)
 ck('new session old contact denied',any(x['action']=='X' and x['rc']<0 for x in n))
 for d in sorted(E.glob('r23-split-*')):
  label=d.name.removeprefix('r23-split-');j=E/('r23-join-'+label);prefix=P/'input'/('r23-prefix-'+label+'.txt')
  if not j.is_dir() or not prefix.is_file():continue
  joined=(d/'trace.jsonl').read_bytes()+(j/'trace.jsonl').read_bytes();matches=[x for x in cases if joined==(E/(x+'23')/'trace.jsonl').read_bytes()]
  ck(label+' exact concatenated native trace matches one canonical',len(matches)==1)
  if len(matches)!=1:continue
  target=matches[0];c=E/(target+'23')
  for f in ['physical.bin','sync.bin','grasp.bin','state.txt','state.txt.sha256']:ck(label+' final '+f+' exact',(j/f).read_bytes()==(c/f).read_bytes())
  x=audit(d,prefix,H/'liblivs_route_r23.so');ck(label+' prefix independent actual physical/authority replay',not x['failures']);splits[label]={'target':target,'checks':x['checks'],'grasp_sha256':x['grasp_sha256'],'sync_sha256':x['sync_sha256']}
 jwrite(H/'NATIVE-MATCHED.json',{'checks':len(tests),'failures':[x for x in tests if not x['pass']],'tests':tests,'split_prefixes':splits,'prefix_independent_checks':sum(x['checks'] for x in splits.values())})
 print([x for x in tests if not x['pass']]);return int(any(not x['pass'] for x in tests))
if __name__=='__main__':raise SystemExit(main())
