from r23 import *
from scipy.integrate import solve_ivp
# Independent continuous integration, same storage and face flux law; no donor limiter. Solve known source intervals and demand discontinuity exactly.
def continuous(g,name):
 N=len(g['z']);ini,sch,known,faces=scenario(g,name);act,_,_=reachable(g,ini,sch,known,faces);z=g['z'][act];area=g['area'][act];A,V=prep(z,area);ix=np.full(N,-1,int);ix[act]=np.arange(len(act));M=len(act);keep=(ix[g['u']]>=0)&(ix[g['v']]>=0);U=ix[g['u'][keep]];W=ix[g['v'][keep]];Hh=g['h'][keep];width=g['w'][keep];keep=ix[g['E']]>=0;E=ix[g['E'][keep]];Ez=g['Ez'][keep];Ew=g['Ew'][keep];ink=ix[g['ink']];v=np.r_[ini[act],0.,0.];states=[];nfev=0
 def lift(v):
  x=np.zeros(N+2);x[act]=v[:M];x[-2:]=v[-2:];return x
 states.append(lift(v));
 for a,b in zip(CP[:-1],CP[1:]):
  rates=np.zeros(M)
  for st,en,i,r in sch:
   if st<=a<en:rates[ix[i]]+=r
  demand=.08 if a>=2 else 0.
  def rhs(t,v):
   q=np.maximum(v[:M],0);h=stage_vector(q,z,area,A,V);u=np.where(h[U]>=h[W],U,W);w=np.where(h[U]>=h[W],W,U);p=K*width*np.maximum(h[u]-np.maximum(h[w],Hh),0.)**1.5;p=np.where(q[u]>0,p,0.);e=K*Ew*np.maximum(h[E]-Ez,0.)**1.5;e=np.where(q[E]>0,e,0.);dv=np.bincount(w,weights=p,minlength=M)-np.bincount(u,weights=p,minlength=M)-np.bincount(E,weights=e,minlength=M)+rates;sv=min(demand,1.2*max(h[ink]-INTAKE,0.)) if ink>=0 and q[ink]>0 else 0.
   if ink>=0:dv[ink]-=sv
   return np.r_[dv,e.sum(),sv]
  s=solve_ivp(rhs,(a,b),v,rtol=1e-9,atol=1e-11,max_step=.025);assert s.success;v=s.y[:,-1];states.append(lift(v));nfev+=s.nfev
 ar=np.asarray(states);sup=np.array([sum(ini)+sum(max(0.,min(t,b)-a)*r for a,b,i,r in sch) for t in CP]);mass=float(abs(ar.sum(axis=1)-sup).max()/max(1.,sup.max()));assert mass<G['mass_relative_max'] and ar.min()>-1e-7;return dict(states_m3=ar.tolist(),nfev=nfev,mass_relative=mass,actual_qualified=False)
if __name__=='__main__':
 rows=[];audit=[];refs=[]
 for n in SIZES:
  for sc in ('left','delayed'):
   if '--quick' in sys.argv and (n!=16 or sc!='left'):continue
   g=geometry(n);r=continuous(g,sc);target=np.array(r['states_m3']);refs.append(dict(size=n,scenario=sc,**r));scale=max(1.,sum(target[-1]));
   for dt in (.125,.0625,.03125,.015625):
    a,t=run(g,sc,'prune',dt);v=np.asarray(a.pop('states_m3'));e=float(abs(v-target).sum(axis=1).max());srv=float(abs(v[:,-1]-target[:,-1]).max());passed=e/scale<=G['matched_checkpoint_L1_relative_max'] and srv<=G['matched_service_checkpoint_abs_m3_max'];a.update(max_L1_m3=e,relative_L1=e/scale,service_error_m3=srv,pass_=bool(passed));rows.append(a);audit.append(dict(size=n,scenario=sc,dt_s=dt,relative_L1=e/scale,service_error_m3=srv,pass_=passed,limiters=a['donor_limit_count'],mass_relative=a['mass_relative'],actual_qualified=False));dump('CONVERGENCE.json',rows);table('CONVERGENCE-AUDIT.tsv',audit);dump('CONTINUOUS-REFERENCE.json',refs);print(n,sc,dt,e/scale,passed,flush=True)
