from model import *
from scipy.integrate import solve_ivp
K=np.sqrt(2*9.81)*(2/3)**1.5;T=40.;pulse_t=10.;demand_start=5.;CP=np.arange(0,T+1,5.)
# Known synthetic finite stock, no real capacity claims.
SCENARIOS={
 'dry_denial':dict(stock=0.,pulse=0.,demand=.35,opened=True),
 'below_intake':dict(stock=1.,pulse=0.,demand=.35,opened=False),
 'limited_demand':dict(stock=9.,pulse=3.,demand=.35,opened=True),
 'high_stock':dict(stock=55.,pulse=5.,demand=.35,opened=True),
 'closed_demand':dict(stock=9.,pulse=3.,demand=.35,opened=False),
}
INTAKE=.45;COEFF=1.2
def source_and_intake(z,name):
 if name=='single_outlet':return (2,2),(2,4)
 if name=='three_basin_saddles':return (2,1),(2,7)
 return (2,1),(2,5)
def input_field(z,name,stock):
 a=np.zeros_like(z,dtype=float);y,x=source_and_intake(z,name)[0]
 # physical initial stock point, identical across partitions; aggregation remixes only within each node.
 a[y,x]=stock;return a
def make(z,lab,name,stock):
 cur,fs,ext=partition_graph(z,lab);N=len(cur);src,ink=source_and_intake(z,name)
 src=int(lab[src]);ink=int(lab[ink]);initial=np.bincount(lab.ravel(),weights=input_field(z,name,stock).ravel(),minlength=N)
 return cur,fs,ext,src,ink,initial
def edge_arrays(fs):
 ii=[];jj=[];zz=[];ww=[]
 for (i,j),arr in sorted(fs.items()):
  for z,w in arr:ii.append(i);jj.append(j);zz.append(z);ww.append(w)
 return tuple(np.array(x,t) for x,t in zip((ii,jj,zz,ww),(int,int,float,float)))
def outlet_arrays(ext):
 i=[];z=[];w=[]
 for k,x in sorted(ext.items()):
  for a,b in x:i.append(k);z.append(a);w.append(b)
 return np.array(i,int),np.array(z,float),np.array(w,float)
def run_ode(z,lab,name,scenario,step=.2):
 conf=SCENARIOS[scenario];cur,fs,ext,src,ink,ini=make(z,lab,name,conf['stock']);N=len(cur)
 I,Jj,Z,W=edge_arrays(fs);E,EZ,EW=outlet_arrays(ext)
 def hf(v):
  # continuous positive head and finite withdrawal capacity at measured synthetic intake crest.
  h=np.array([stage(x,c) for x,c in zip(v,cur)]);return h
 def rhs(v,rate,demand):
  q=np.maximum(v[:N],0.);h=hf(q)
  if len(I):
   a=np.where(h[I]>=h[Jj],I,Jj);b=np.where(h[I]>=h[Jj],Jj,I);ratep=K*W*np.maximum(h[a]-np.maximum(h[b],Z),0.)**1.5;ratep=np.where(q[a]>0,ratep,0.)
   dv=np.bincount(b,weights=ratep,minlength=N)-np.bincount(a,weights=ratep,minlength=N)
  else:dv=np.zeros(N)
  if conf['opened']:
   ff=K*EW*np.maximum(h[E]-EZ,0.)**1.5;ff=np.where(q[E]>0,ff,0.);dv-=np.bincount(E,weights=ff,minlength=N);out=float(ff.sum())
  else:out=0.
  served=min(demand,COEFF*max(h[ink]-INTAKE,0.)) if q[ink]>0 else 0.;dv[ink]-=served;dv[src]+=rate
  return np.r_[dv,out,served]
 x=np.r_[ini,0.,0.];states=[]
 for t0,t1,rate,dem in [(0,5,conf['pulse']/pulse_t,0.),(5,10,conf['pulse']/pulse_t,conf['demand']),(10,T,0.,conf['demand'])]:
  c=CP[(CP>=t0)&(CP<=t1)]
  sol=solve_ivp(lambda t,v:rhs(v,rate,dem),(t0,t1),x,t_eval=c,rtol=1e-8,atol=1e-10,max_step=step)
  if not sol.success:raise RuntimeError(sol.message)
  states.extend(sol.y.T.tolist() if not states else sol.y.T.tolist()[1:]);x=sol.y[:,-1]
 a=np.array(states);supply=conf['stock']+conf['pulse']*np.minimum(CP/pulse_t,1.);demand=conf['demand']*np.maximum(CP-demand_start,0.)
 err=float(abs(a.sum(axis=1)-supply).max()/max(1.,supply[-1]));assert err<1e-8 and a.min()>-1e-7 and np.max(a[:,-1]-demand)<1e-7
 return dict(case=name,scenario=scenario,stock_m3=conf['stock'],finite_input_m3=conf['pulse'],demand_m3=float(demand[-1]),served_m3=float(a[-1,-1]),shortage_m3=float(demand[-1]-a[-1,-1]),outlet_m3=float(a[-1,-2]),storage_m3=float(a[-1,:N].sum()),mass_relative=err,min_storage_m3=float(a.min()),intake_node=ink,source_node=src,nodes=N,checkpoint_s=CP.tolist(),states_m3=states,actual_eligible_m3=0,actual_qualified=False)
if __name__=='__main__':
 p=J(D/'PARTITION-CANDIDATES.json');rows=[]
 # Full enumeration on the 32 partitions each (limited and high-stock); positive/negative on representatives.
 for q in p:
  name=q['case'];tag=q['partition'];z=fixtures()[name];lab=np.array(q['labels'])
  scenarios=('limited_demand','high_stock') if name in ('two_basin_flat_sill','drain_split') else ('limited_demand','high_stock')
  if tag in ('neutral','00000','11111','fixed'):scenarios+=('dry_denial','below_intake','closed_demand')
  for s in scenarios:
   x=run_ode(z,lab,name,s);x['partition']=tag;rows.append(x)
  dump('ENSEMBLE-ROUTING.json',rows)
  print(name,tag,len(rows),flush=True)
 # Independent raster reference: every physical cell has separate finite storage; same flow law, no measured PDE.
 refs=[]
 for name,z in fixtures().items():
  lab=np.arange(z.size).reshape(z.shape)
  for s in SCENARIOS:
   x=run_ode(z,lab,name,s,step=.1);x['partition']='cellwise_reference';refs.append(x);dump('CELLWISE-REFERENCE.json',refs)
