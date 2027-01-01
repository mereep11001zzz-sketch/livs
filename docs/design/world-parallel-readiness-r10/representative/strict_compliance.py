# Matched correction: no finite normal force at separated end-step (positive gap).
import pathlib,json
D=pathlib.Path(__file__).resolve().parent
src=(D/'compliant.py').read_text().split('\nresult=[]\n')[0]
src=src.replace('lam=max(0.,(-k*yf-damping*vf[4])/den);','lam=min(max(0.,(-k*yf-damping*vf[4])/den),max(0.,-yf/(W*h*h))) if yf<0 else 0.;')
# For normal boundary limiter, penalty law is one-sided: at zero gap a larger damper demand is inadmissible, complementarity takes priority.
src=src.replace('law=max(0.,-1e8*gap_new-25000*vn[4]);','law=max(0.,-1e8*gap_new-25000*vn[4]) if gap_new<-1e-12 else L;')
src=src.replace('forceLaw=max(0.,-1e8*gap-25000*vn[4]);','forceLaw=max(0.,-1e8*gap-25000*vn[4]) if gap<-1e-12 else lam;')
src=src.replace("if c is None or not all(g['ok'] for g in geo) or maxres>1e-6:","if c is None or not all(g['ok'] for g in geo) or maxres>1e-6 or (gap>1e-12 and lam>1e-9):")
exec(compile(src,str(D/'compliant.py'),'exec'))
results=[]
for n in [120,240]:
 r=trial(n);results.append(r);print(n,r['completed'],r['phases'][-1]['first_fail'],r['events'],flush=True)
(D/'R10-STRICT-COMPLIANCE.json').write_text(json.dumps(dict(scope='separation-aware implicit normal contact; force cap from unilateral end-step gap constraint, no coordinate projection',controls=controls,results=results),indent=2,default=lambda x:x.item())+'\n')
