# import local run via alias because same name in previous15.
import importlib.util,pathlib
D16=pathlib.Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('r16run',D16/'run.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
import json,numpy as np
R=json.loads((D16/'R16-step-120.json').read_text());P=R['phases'][-1];f=P['first_fail'];q=np.array(f['q']);v=np.array(f['v']);n=120;T=P['duration_s'];dt=T/n;t=f['k']*dt
start=np.array(R['targets'][0]['q']);end=np.array(R['targets'][1]['q']);r,rv,ra=mod.ref(t,T,start,end);M,b,dat=mod.dyn9(q,v);des=ra+16*(r-q)+8*(rv-v);des[3:6]=0.;Q=M@des+b;Q[3:6]-=Q.reshape(3,3).sum(0);Q[7]-=156;Q[4]+=156;af=np.linalg.solve(M,Q-b);vfree=v+dt*af;rel=np.r_[q[:3]-q[6:]+mod.A,q[3:6]-q[6:]+mod.A];relv=np.r_[v[:3]-v[6:],v[3:6]-v[6:]];r=np.r_[r[:3]-r[6:]+mod.A,r[3:6]-r[6:]+mod.A];rv=np.r_[rv[:3]-rv[6:],rv[3:6]-rv[6:]];goal=np.clip(rv+4*(r-rel),-.10,.10);track=relv+np.clip(goal-relv,-.8*dt,.8*dt);Pn,gn=mod.foot_bounds(q,False);Po,go=mod.foot_bounds(q,True);J=np.eye(9)[3:9]
G=mod.projection14.__globals__;real=G['linprog'];logs=[]
def trace(*args,**kw):
 z=real(*args,**kw);logs.append(dict(success=bool(z.success),message=z.message,eq_resid=np.max(abs(kw['A_eq']@z.x-kw['b_eq'])) if z.success else None));return z
G['linprog']=trace
results=[]
for lim in (0,20,50,100):
 for w in (0,1500,15000):
  logs.clear();a=mod.projection14(M,af,vfree,dat,[Pn,Po],[gn,go],J,dt,lim,'auto',0,None,q,track,w);results.append(dict(limit_N=lim,weight=w,accepted=a is not None,lp=list(logs),diagnostics=a['diag'] if a else None))
G['linprog']=real
(D16/'R16-RISE-DIAGNOSIS.json').write_text(json.dumps(results,indent=2,default=lambda x:x.item())+'\n')
for r in results:print(r['limit_N'],r['weight'],r['accepted'],[z['success'] for z in r['lp']])
