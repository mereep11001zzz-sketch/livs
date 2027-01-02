from face_model import *
from scipy.integrate import solve_ivp
T=40.;pulse_t=10.;demand_start=5.;CP=np.arange(0,T+1,5.);INTAKE=.45;COEFF=1.2
SCENARIOS={'dry_denial':dict(stock=0.,pulse=0.,demand=.35,opened=True),'limited_demand':dict(stock=9.,pulse=3.,demand=.35,opened=True),'high_stock':dict(stock=55.,pulse=5.,demand=.35,opened=True),'closed_demand':dict(stock=9.,pulse=3.,demand=.35,opened=False)}
def source_and_intake(z,name):
 if name=='single_outlet':return (2,2),(2,4)
 if name=='three_basin_saddles':return (2,1),(2,7)
 return (2,1),(2,5)
def setup(name,lab,mode,segments,ref,stock):
 z=fixtures()[name];cur,_,_=prev.partition_graph(z,lab);N=len(cur);src,ink=source_and_intake(z,name);src=int(lab[src]);ink=int(lab[ink])
 initial=np.zeros(N);initial[src]=stock;I=[];Jj=[];Z=[];W=[];E=[];EZ=[];EW=[];ignored=0;ignored_critical=0;physical=physical_faces(name,z)
 for f in physical:
  a=int(lab.flat[f['a']]);b=int(lab.flat[f['b']]) if f['b']>=0 else -1
  zz,ww=quadrature(f,mode,segments,ref)
  assert abs(ww.sum()-f['width_m'])<1e-12 and np.all(ww>0)
  if a==b:
   ignored+=1;ignored_critical+=int(f['amplitude_m']>0);continue
  if b>=0:I.extend([a]*len(ww));Jj.extend([b]*len(ww));Z.extend(zz);W.extend(ww)
  else:E.extend([a]*len(ww));EZ.extend(zz);EW.extend(ww)
 arrays=tuple(np.array(x,t) for x,t in zip((I,Jj,Z,W,E,EZ,EW),(int,int,float,float,int,float,float)))
 return cur,src,ink,initial,arrays,ignored,ignored_critical
def run(name,lab,scenario,mode,n,ref=64,maxstep=.2,rtol=1e-8):
 c=SCENARIOS[scenario];cur,src,ink,ini,arrays,ignored,ignored_critical=setup(name,lab,mode,n,ref,c['stock'])
 N=len(cur);I,Jj,Z,W,E,EZ,EW=arrays
 def fn(v,rate,dem):
  q=np.maximum(v[:N],0.);h=np.array([prev.stage(x,y) for x,y in zip(q,cur)]);dv=np.zeros(N)
  if len(I):
   a=np.where(h[I]>=h[Jj],I,Jj);b=np.where(h[I]>=h[Jj],Jj,I);p=K*W*np.maximum(h[a]-np.maximum(h[b],Z),0.)**1.5;p=np.where(q[a]>0,p,0.);dv=np.bincount(b,weights=p,minlength=N)-np.bincount(a,weights=p,minlength=N)
  out=0.
  if c['opened']:
   f=K*EW*np.maximum(h[E]-EZ,0.)**1.5;f=np.where(q[E]>0,f,0.);dv-=np.bincount(E,weights=f,minlength=N);out=float(f.sum())
  served=min(dem,COEFF*max(h[ink]-INTAKE,0.)) if q[ink]>0 else 0.;dv[ink]-=served;dv[src]+=rate
  return np.r_[dv,out,served]
 v=np.r_[ini,0.,0.];records=[]
 for t0,t1,rate,dem in [(0,5,c['pulse']/pulse_t,0.),(5,10,c['pulse']/pulse_t,c['demand']),(10,T,0.,c['demand'])]:
  t=CP[(CP>=t0)&(CP<=t1)];sol=solve_ivp(lambda tt,x:fn(x,rate,dem),(t0,t1),v,t_eval=t,rtol=rtol,atol=rtol*.01,max_step=maxstep)
  assert sol.success;records.extend(sol.y.T.tolist() if not records else sol.y.T.tolist()[1:]);v=sol.y[:,-1]
 a=np.array(records);sup=c['stock']+c['pulse']*np.minimum(CP/pulse_t,1.);demand=c['demand']*np.maximum(CP-demand_start,0.)
 err=float(abs(a.sum(axis=1)-sup).max()/max(1.,sup[-1]));excess=float(np.max(a[:,-1]-demand))
 if not(err<1e-8 and a.min()>-1e-7 and excess<1e-7):
  diagnostic=dict(initial_rtol=rtol,initial_max_step_s=maxstep,mass_relative=err,min_storage_m3=float(a.min()),demand_overshoot_m3=excess)
  if rtol>1e-10:
   new=run(name,lab,scenario,mode,n,ref,maxstep/2,1e-10);new['prior_numerical_gate_fail']=diagnostic;return new
  raise AssertionError((name,scenario,mode,n,diagnostic))
 return dict(case=name,scenario=scenario,mode=mode,segments=n,truth_face_quadrature=ref,max_step_s=maxstep,rtol=rtol,stock_m3=c['stock'],finite_input_m3=c['pulse'],demand_m3=float(demand[-1]),served_m3=float(a[-1,-1]),outlet_m3=float(a[-1,-2]),storage_m3=float(a[-1,:N].sum()),unmet_m3=float(demand[-1]-a[-1,-1]),mass_relative=err,min_storage_m3=float(a.min()),ignored_internal_faces=ignored,ignored_internal_lip_faces=ignored_critical,actual_eligible_m3=0,actual_qualified=False,states_m3=records,checkpoint_s=CP.tolist())
if __name__=='__main__':
 opts=J(P/'PARTITION-CANDIDATES.json');rows=[]
 # Full 32 per two fixed representative cases: plain prior, measured n=2, n=4, n=8, truth.
 for name,sc in [('two_basin_flat_sill','limited_demand'),('drain_split','high_stock')]:
  for q in [x for x in opts if x['case']==name]:
   lab=np.array(q['labels']);tag=q['partition']
   for mode,n in [('plain',0),('linear',2),('linear',4),('linear',8),('truth',0)]:
    a=run(name,lab,sc,mode,n);a['partition']=tag;rows.append(a)
   if tag in ('00000','11111','neutral'):
    for mode,n in [('linear',16),('lower',2),('upper',2),('lower',8),('upper',8)]:
     a=run(name,lab,sc,mode,n);a['partition']=tag;rows.append(a)
   dump('ENSEMBLE-FACE-DYNAMICS.json',rows);print(name,tag,len(rows),flush=True)
 # Independent cellwise known-geometry comparison, distinct physical capacities.
 refs=[]
 for name in ('two_basin_flat_sill','drain_split','three_basin_saddles'):
  z=fixtures()[name];lab=np.arange(z.size).reshape(z.shape)
  for scen in ('limited_demand','high_stock','dry_denial','closed_demand'):
   modes=[('plain',0,64,.1),('truth',0,64,.1),('truth',0,128,.05)] if scen in ('limited_demand','high_stock') else [('plain',0,64,.1),('truth',0,128,.05)]
   if scen in ('limited_demand','high_stock'):modes += [('linear',2,64,.1),('linear',4,64,.1),('linear',8,64,.1),('linear',16,64,.1),('lower',2,64,.1),('upper',2,64,.1),('lower',8,64,.1),('upper',8,64,.1)]
   for mode,n,ref,step in modes:
    a=run(name,lab,scen,mode,n,ref,step);a['partition']='cellwise';refs.append(a)
   dump('CELLWISE-FACE-DYNAMICS.json',refs);print(name,scen,len(refs),flush=True)
