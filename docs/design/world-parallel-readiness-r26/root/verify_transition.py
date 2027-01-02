from pathlib import Path
import json,math
P=Path(__file__).resolve().parent;R=P.parent/'engine/evidence'
names=['main26','diagonal26','protect26','withdraw26','no-consent26','hold-only26','protect-no-command26','blocked26','weak26','early-recontact26','strict-onset26']
def rows(name):return [json.loads(x)for x in (R/name/'trace.jsonl').open()]
def outcome(r):return r[-1]['sessions'][-1]['group'][6]
def states(r):return [x for x in r if x['advanced']]
checks=[]
def ck(n,ok,d=None):checks.append(dict(name=n,passed=bool(ok),detail=d))
cases={n:rows(n)for n in names}
print({n:outcome(r)for n,r in cases.items()})
for n in ['main26','diagonal26','protect26']:ck(n+' valid outcome',outcome(cases[n])==260050)
for n in ['withdraw26','no-consent26','hold-only26','protect-no-command26','blocked26','weak26','strict-onset26']:ck(n+' no invalid outcome',outcome(cases[n])==0)
# Early recontact may be a successful later requalification, not the denied early request; inspect instead of assuming no entire outcome.
r=cases['protect26'];p=states(r);s={x['tick']:x for x in p}
pre=[x for x in p if 1120<x['tick']<=1600]
active=[x for x in pre if x['mode']==1]
lower=[x for x in pre if x['mode']==3];brake=[x for x in pre if x['mode']==2]
ck('no active before fresh revision',not active)
ck('brake then controlled lower',len(brake)==8 and len(lower)==406 and max(x['actual_state'][102]for x in pre)<=.12 and max(x['actual_state'][128]for x in pre)<=260,[len(brake),len(lower)])
ck('actual zero contact before recontact',s[1600]['actual_state'][124:126]==[0,0] and s[1600]['actual_state'][5:7]==[0,0])
q=next(x for x in p if x['tick']>1600 and min(x['actual_state'][110:112])>0)
ck('new raw force epochs after fresh revision',q['observed_route']==0 and q['sessions'][-1]['route'][0]==3 and q['tick']>1600,q['tick'])
# Continuous qualifying evidence immediately before first active movement.
first=next(x for x in p if x['tick']>1600 and x['mode']==1 and x['actual_state'][93]>0)
i=p.index(first);window=p[i-30:i]
ck('30 physically loaded ticks before resumed active travel',len(window)==30 and all(x['actual_state'][124:126]==[1,1] and abs(sum(x['actual_state'][112:114])*60-140)<=1 and sum(x['actual_state'][122:124])*60<=.1 and x['actual_state'][1]>.90 and abs(x['actual_state'][3])<.001 and abs(x['actual_state'][4])<.005 for x in window),[window[0]['tick'],window[-1]['tick'],first['tick']])
ck('final same object reaches x=.4',abs(p[-1]['actual_state'][64]-.4)<.005 and abs(p[-1]['actual_state'][66])<.001,p[-1]['actual_state'][64:68])
# Early request after release must wait until the actual body/beam settled.
early=states(cases['early-recontact26']);i=next(i for i,x in enumerate(early)if x['tick']>1600 and x['mode']==1 and x['actual_state'][93]>0);e=early[i];v=early[i-1]['actual_state'];w=early[i-30:i]
ck('early request deferred until physically settled',len(w)==30 and all(x['actual_state'][1]>.90 and abs(x['actual_state'][3])<.001 and abs(x['actual_state'][4])<.005 and x['actual_state'][124:126]==[1,1] for x in w) and outcome(cases['early-recontact26'])==260050,[e['tick'],v[1],v[3],v[4]])
old=states(rows('third-early-recontact26'));i=next(i for i,x in enumerate(old)if x['tick']>1600 and x['mode']==1 and x['actual_state'][93]>0);v=old[i-1]['actual_state']
ck('third early motion failure retained',v[1]<.90 and abs(v[3])>.001 and outcome(rows('third-early-recontact26'))==0,[old[i]['tick'],v[1],v[3],v[4]])
# Earlier failures not hidden.
historical={}
for n in ['initial-protect26','second-protect26','protect26']:
 r=rows(n);a=states(r);H=[x for x in a if 1120<x['tick']<=1600];b=max(x['actual_state'][128]for x in H);v=max(x['actual_state'][102]for x in H);onset=max(max(x['actual_state'][129:131])for x in H)
 historical[n]=dict(peak_bench_N=b,max_abs_vertical_m_s=v,bench_onset_m_s=onset,final_x=a[-1]['actual_state'][64],outcome=outcome(r))
ck('initial unsafe fall retained',historical['initial-protect26']['peak_bench_N']>1000 and historical['initial-protect26']['outcome']==0)
ck('second physical lower without authorization retained',historical['second-protect26']['max_abs_vertical_m_s']<.12 and historical['second-protect26']['outcome']==0)
out=dict(scope='independent R26 actual trace semantic subset; not human safety',checks=checks,passed=sum(x['passed']for x in checks),failed=sum(not x['passed']for x in checks),historical=historical,early_outcome=outcome(cases['early-recontact26']))
(P/'TRANSITION.json').write_text(json.dumps(out,indent=2)+'\n');print(out)
assert out['failed']==0
