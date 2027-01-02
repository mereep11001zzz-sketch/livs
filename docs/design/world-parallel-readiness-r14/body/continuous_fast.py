# Pathwise Lipschitz reuse: same conservative continuous geometry, fewer exact-space queries. 120 reference can be compared to midpoint audit.
import pathlib,json,numpy as np,sys
D=pathlib.Path(__file__).resolve().parent;source=(D/'continuous.py').read_text().split('\nrows=[]\n')[0];exec(compile(source,str(D/'continuous_fast.py'),'exec'))
def audit_fast(r):
 q=np.array(r['initial_q']);groups=[]
 if r['start_kind']=='center':
  rr=next(x for x in R13C['results'] if x['steps']==r['steps'] and x['plan']=='com-3' and x['correction_limit_N']==20);p0=json.load(open(B/'parallel-r10/representative/R10-COMPLIANT.json'))['baseline'];q=np.r_[p0['endpoint'],A]
  for p0 in rr['phases']:
   if p0['name'] in ['settle','hold','lower','center']:groups.append(('R13-'+p0['name'],p0['history']))
   if p0['name']=='center':break
 groups.extend((p0['name'],p0['history']) for p0 in r['phases']);res=[]
 for name,history in groups:
  bad=[];count=0;mincl=1e9;evals=0;anchors=[];acc=[]
  st=childstate(q[:3],[q[6:],q[3:6]],p,pa)
  for o in obs:anchors.append(Q4.exact_space(st,o)[0]);acc.append(0.);evals+=1
  for h in history:
   qn=np.array(h['q']);bs=[]
   for j,z in [(6,pa['lat']),(3,-pa['lat'])]:
    r0=speed_bounds(q[:3]+[0,0,z],qn[:3]+[0,0,z],q[j:j+3],qn[j:j+3],pa);bs.append(None if r0 is None else r0[0])
   L=max(*bs,float(np.linalg.norm(qn[:3]-q[:3]))) if all(x is not None for x in bs) else None
   for i,o in enumerate(obs):
    foot=swept_foot(q[3:6],qn[3:6],o)+swept_foot(q[6:9],qn[6:9],o);floor=min(q[4],qn[4],q[7],qn[7])-pa['ankle'];
    if foot or floor<-1e-6 or L is None:bad.append(dict(k=h['k'],seat=i,detail=dict(reason='sweep/floor/IK',foot=foot,floor_m=floor)));continue
    lo=anchors[i]-acc[i]-L
    if lo<-.001:
     st=childstate(q[:3],[q[6:],q[3:6]],p,pa);anchors[i]=Q4.exact_space(st,o)[0];acc[i]=0.;evals+=1;lo=anchors[i]-L
    if lo>=-.001:count+=1;mincl=min(mincl,lo);acc[i]+=L
    else:
     v=verify_step(q,qn,o)
     if not v['pass_']:bad.append(dict(k=h['k'],seat=i,detail=v))
     else:count+=v['intervals'];mincl=min(mincl,v['min_clearance_lower_m'])
     st=childstate(qn[:3],[qn[6:],qn[3:6]],p,pa);anchors[i]=Q4.exact_space(st,o)[0];acc[i]=0.;evals+=1
   q=qn
  res.append(dict(phase=name,steps=len(history),certified_subintervals=count,exact_space_anchor_evals=evals,min_clearance_lower_m=mincl if count else None,unverified_or_failed=bad,pass_=not bad))
 return dict(steps=r['steps'],case=r['case'],limit_N=r['limit_N'],terminal_hold_pass=r.get('terminal_hold_pass'),scope='continuous swept geometry of actual linear integration; cumulative certified Lipschitz anchors; forces discrete',phases=res,pass_=all(x['pass_'] for x in res))
n=int(sys.argv[1]);raw=[json.load(open(f)) for f in sorted(D.glob('R14-TRACKED-RUN-*.json'))];rr=[r for r in raw if r['steps']==n and r.get('start_kind')=='center'];r=max(rr,key=lambda z:(z.get('terminal_hold_pass',False),z['completed'],len(z['phases']),sum(p['accepted_steps'] for p in z['phases'])));family='tracked'
if n==480 and (D/'R14-SCALED-480.json').exists():
 alt=json.load(open(D/'R14-SCALED-480.json'));
 if alt['completed']:r=alt;family='scaled'
if len(sys.argv)>2 and sys.argv[2]=='normalized':r=json.load(open(D/f'R14-NORMALIZED-{n}.json'));family='normalized'
v=audit_fast(r);v['family']=family;print(n,v['pass_'],[(p['phase'],p['steps'],p['pass_'],p['exact_space_anchor_evals']) for p in v['phases']],flush=True);(D/(f'R14-CONTINUOUS-NORMALIZED-{n}.json' if family=='normalized' else f'R14-CONTINUOUS-{n}.json')).write_text(json.dumps(dict(scope='conservative Lipschitz-anchor geometry; no continuous force certificate',source_r07_sha256=sha,results=[v]),indent=2,default=lambda x:x.item())+'\n')
