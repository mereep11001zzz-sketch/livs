"""Independent matched native controls and exact split/join replay comparison."""
import pathlib,json,math
from verify_frontier_r21 import jwrite
from audit_native import audit
H=pathlib.Path(__file__).resolve().parent;P=H.parent/'contract';E=P/'evidence'
def rows(c):return [json.loads(x) for x in (E/(c+'21')/'trace.jsonl').read_text().splitlines()]
def main():
 tests=[];splits={}
 def ck(n,x):tests.append({'test':n,'pass':bool(x)})
 normal=rows('support-normal');alt=rows('support-alt-fresh')
 def end(r):return r[-1]['sessions'][-1]
 ck('same total caps different support points',sum(end(normal)['capacity_mN'])==sum(end(alt)['capacity_mN'])==140000 and end(normal)['material_x_mm']!=end(alt)['material_x_mm'])
 ck('normal measured equilibrium 36/84N',all(abs(x-y)<1e-9 for x,y in zip(normal[-1]['actual_state'][5:7],[36.,84.])))
 ck('alternative measured equilibrium 72/48N',all(abs(x-y)<1e-9 for x,y in zip(alt[-1]['actual_state'][5:7],[72.,48.])))
 for c in ['support-swapped','support-staggered','support-no-consent','support-wrong-authority','support-early-reposition','support-late-reposition']:
  r=rows(c);ck(c+' no synchronized outcome or qualified ticks',all(x['group'][7]==0 and x['progress'][2]==0 for x in r[-1]['sessions']))
 for c in ['support-withdraw-left','support-withdraw-right','support-revoke']:
  r=rows(c);n=next(x for x in r if x['tick']==180 and x['advanced']);q=next(x for x in normal if x['tick']==180 and x['advanced']);ck(c+' matched actual physical prefix 180',[x['actual_state'] for x in r if x['advanced'] and x['tick']<=180]==[x['actual_state'] for x in normal if x['advanced'] and x['tick']<=180])
  ck(c+' prior qualified retained, streak zero, no outcome',end(r)['progress']==[0,n['sessions'][0]['progress'][1],n['sessions'][0]['progress'][2],30] and end(r)['group'][7]==0)
  ck(c+' bench actual contact but no Liv extra credit',r[-1]['actual_state'][7]+r[-1]['actual_state'][8]>0 and all(a[8]==b[8] for a,b in zip(n['sessions'][0]['members'],end(r)['members'])))
 late=rows('support-late-reposition');long=rows('support-late-recovery');ck('late recovery same physical and authority prefix through failed t420',[x for x in late if x['advanced']]==[x for x in long if x['advanced'] and x['tick']<=420])
 ck('late recovery new measured prior tilt baseline preserved',end(long)['baseline_z_m']==next(x for x in long if x['tick']==180 and x['advanced'])['actual_state'][1] and end(long)['baseline_theta']==next(x for x in long if x['tick']==180 and x['advanced'])['actual_state'][2])
 ck('late recovery 212 new qualifying, old zero',end(long)['progress']==[212,212,212,30] and long[-1]['sessions'][0]['progress'][2]==0 and end(long)['group'][7]==210060)
 for label,target in [('pending-consent','support-normal'),('physical-support','support-normal'),('one-contribution','support-normal'),('withdrawal','support-withdraw-left'),('reposition','support-early-reposition'),('late-recovery-mid','support-late-recovery')]:
  a=E/('r21-split-'+label);b=E/('r21-join-'+label);c=E/(target+'21')
  x=audit(a,P/'input'/('r21-prefix-'+label+'.txt'),H/'liblivs_route_r21.so')
  ck(label+' prefix independent physical+authority replay',not x['failures'])
  splits[label]={'prefix_checks':x['checks'],'max_abs_error':x['max_absolute_physics_error'],'prefix_sync_sha256':x['sync_sha256']}
  ck(label+' joined trace exact',(a/'trace.jsonl').read_bytes()+(b/'trace.jsonl').read_bytes()==(c/'trace.jsonl').read_bytes())
  for file in ['support.bin','sync.bin','state.txt','state.txt.sha256']:
   ck(label+' final '+file+' exact',(b/file).read_bytes()==(c/file).read_bytes())
 jwrite(H/'NATIVE-MATCHED.json',{'checks':len(tests),'failures':[x for x in tests if not x['pass']],'tests':tests,'split_prefixes':splits,'prefix_independent_checks':sum(x['prefix_checks'] for x in splits.values())})
 print([x for x in tests if not x['pass']]);return int(any(not x['pass'] for x in tests))
if __name__=='__main__':raise SystemExit(main())
