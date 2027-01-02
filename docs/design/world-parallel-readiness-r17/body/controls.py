from run import *
rows=[]
for T in [.9,1.62,1.8,3.6]:
 t=np.linspace(0,T,10001);u=t/T;analytic=30*u*u*(1-u)*(1-u)*.1/T;exactmax=1.875*.1/T
 sampled=np.array([ref(float(x),T,np.array([0.]),np.array([.1]))[1][0] for x in t]);peak=float(np.max(sampled));area=np.trapz(sampled,t) if hasattr(np,'trapz') else np.trapezoid(sampled,t);rows.append(dict(case='quintic_reference',T=T,exact_maximum_m_s=exactmax,sampled_peak_m_s=peak,integral_m=float(area),soft_tracking_cap_exceeded=exactmax>.10,pass_=abs(peak-exactmax)<1e-12 and abs(area-.1)<1e-10 and np.max(abs(sampled-analytic))<1e-12))
for n in (120,240,480):
 q=np.array(R16END[n]['endpoint']);st=childstate(q[:3],[q[6:],q[3:6]],p,pa)
 for j,o in enumerate(obs):
  lo=Q4.exact_space(st,o)[0];rows.append(dict(case='prior_geometry',n=n,seat=j,clearance_m=lo,pass_=lo>=-.001))
  q2=q.copy();q2[0]=.706;st2=childstate(q2[:3],[q2[6:],q2[3:6]],p,pa);l2=Q4.exact_space(st2,o)[0];rows.append(dict(case='table_collision',n=n,seat=j,clearance_m=l2,pass_=l2<-.001))
  q3=q.copy();q3[4]-=2e-6;st3=childstate(q3[:3],[q3[6:],q3[3:6]],p,pa);floor=min(float(a[0][1]) for a in st3['feet']);rows.append(dict(case='floor_negative',n=n,seat=j,floor_m=floor,pass_=floor<-1e-6))
(OUT17/'R17-CONTROLS.json').write_text(json.dumps(rows,indent=2,default=lambda x:x.item())+'\n');print(sum(x['pass_'] for x in rows),len(rows))
