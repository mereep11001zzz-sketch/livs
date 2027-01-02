from model import *
from scipy.integrate import solve_ivp
# finite pulse, named initial volumes & source schedule relative to known saddle capacities.
def specs(name):
 S=CASES[name][2];vl=v_exact(name,0,S);vr=v_exact(name,1,S)
 return [('isolated_below',np.array([.6*vl,0.]),0.,False),('cross_saddle',np.array([1.5*vl,0.]),.2*vl,False),('reverse_cross',np.array([0.,1.5*vr]),0.,False),('outlet_overflow',np.array([3.5*vl,0.]),.6*vl,True),('empty',np.zeros(2),0.,True)]
T=800.;pulse=200.;checkpoints=np.arange(0,T+1,100.)
def reference(name,case,initial,input_total,opened):
 # Direct continuous volume inversion and continuous saddle quadrature, independent adaptive ODE.
 def RHS(t,v,rate):
  h=np.array([h_exact(name,i,max(0.,v[i])) for i in (0,1)])
  q=q_exact(name,h[0],h[1]) if h[0]>=h[1] else -q_exact(name,h[1],h[0]);d=q_exact(name,h[1],-1e9) if opened else 0.
  return np.array([rate-q,q-d,d])
 v=np.r_[initial,0.];rr=[]
 for t0,t1,rate in [(0,pulse,input_total/pulse),(pulse,T,0.)]:
  tt=checkpoints[(checkpoints>=t0)&(checkpoints<=t1)]
  sol=solve_ivp(lambda t,x:RHS(t,x,rate),(t0,t1),v,t_eval=tt,atol=1e-8,rtol=1e-9,max_step=5.)
  assert sol.success;rr.extend(sol.y.T.tolist() if not rr else sol.y.T.tolist()[1:]);v=sol.y[:,-1]
 vals=np.asarray(rr);supply=initial.sum()+input_total*np.minimum(checkpoints/pulse,1.)
 error=np.max(abs(vals.sum(axis=1)-supply));assert error/max(1.,supply[-1])<1e-10
 return dict(terrain=name,scenario=case,initial_m3=initial.tolist(),finite_input_m3=input_total,open_boundary=opened,checkpoint_s=checkpoints.tolist(),state_m3=rr,mass_max_abs_error_m3=float(error),actual_qualified=False)
def discrete(name,case,initial,input_total,opened,n,conn,dt,known_faces=False,knots=1024):
 z=mesh(name,n);lab,roots=watershed(z,conn);order=np.argsort(roots%n);mapping=np.empty_like(order);mapping[order]=np.arange(2);lab=mapping[lab];assert len(roots)==2
 cur=capacity_curves(z,lab,n,knots);fs=shared_sections(lab,z,name if known_faces else None)[(0,1)]
 u=(np.arange(n)+.5)/n
 # right external boundary known at x=1, or observed center-only candidate extrapolation.
 boundary=np.column_stack([z_known(name,np.ones(n),u) if known_faces else z[:,-1],np.full(n,L/n)])
 V=initial.copy();out=0.;input_=0.;maxerr=0.;minvol=0.;lim=0;states=[[*V,0.]]
 def flow(hi,lo,f):return float(K*np.sum(f[:,1]*np.maximum(hi-np.maximum(lo,f[:,0]),0)**1.5))
 for i in range(round(T/dt)):
  t=i*dt;add=input_total/pulse*max(0.,min(t+dt,pulse)-min(t,pulse));V[0]+=add;input_+=add
  Hh=inv(V,cur);don=int(Hh[1]>Hh[0]);rec=1-don
  q=flow(Hh[don],Hh[rec],fs)*dt if V[don]>0 else 0.
  d=flow(Hh[1],-1e9,boundary)*dt if opened and V[1]>0 else 0.
  # same stock could request both downstream and exterior. Scale jointly, conserve.
  req=np.zeros(2);req[don]+=q;req[1]+=d
  fac=np.ones(2);pos=req>0;fac[pos]=np.minimum(1,V[pos]/req[pos]);lim+=int((fac<1-1e-12).sum())
  q*=fac[don];d*=fac[1];V[don]-=q;V[rec]+=q;V[1]-=d;out+=d
  minvol=min(minvol,float(V.min()));assert minvol>-1e-8
  V=np.maximum(0,V);maxerr=max(maxerr,abs(V.sum()+out-initial.sum()-input_)/max(1.,initial.sum()+input_))
  if (i+1)*dt%100<1e-8:states.append([*V,out])
 assert maxerr<1e-10 and (opened or out==0)
 return dict(terrain=name,scenario=case,n=n,connectivity=f'D{conn}',dt_s=dt,knots=knots,known_face_samples=known_faces,initial_m3=initial.tolist(),finite_input_m3=input_total,open_boundary=opened,checkpoint_s=checkpoints.tolist(),state_m3=states,mass_max_relative_error=float(maxerr),min_storage_m3=minvol,limited_steps=lim,actual_qualified=False)
if __name__=='__main__':
 ref=[];out=[]
 for name in CASES:
  for case,ini,inflow,opened in specs(name):
   print(name,case,flush=True)
   reference_case=reference(name,case,ini,inflow,opened);ref.append(reference_case);dump('CONTINUOUS-REFERENCE.json',ref)
   for n,conn,dt,known,k in [(24,4,1,False,512),(48,4,1,False,512),(96,4,1,False,512),(96,8,1,False,512),(96,4,.5,False,512),(96,4,.5,True,512),(96,4,.5,True,1024),(192,4,.5,True,1024)]:
    x=discrete(name,case,ini,inflow,opened,n,conn,dt,known,k);v=np.asarray(x['state_m3']);r=np.asarray(reference_case['state_m3']);total=ini.sum()+inflow;err=float(abs(v-r).sum(axis=1).max()/max(1.,total));x['max_checkpoint_L1_relative']=err;out.append(x)
   dump('DISCRETE-DYNAMICS.json',out)
