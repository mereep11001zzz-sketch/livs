"""Use actual sectional kernel and independent closed-form constant kernel moments."""
import numpy as np,json,math
from sectional import coag,deposit,setup,group_mass,MIN,MAX,G,TR,LF,CPD,CPV,CPL,CPI,ent,temp
rows=[];series={}
for B in [32,48,64,96]:
 m,D,V=setup(B)
 for dt in [.5,2.]:
  for frag in [0.,1.]:
   N=np.zeros((2,1,B));ov=np.zeros((2,1,2));N0=1e6;m0=1e-10;deposit(N[0,0],ov[0,0],N0,m0,m)
   rho=np.array([1.225]);T=np.array([280.]);md=np.array([1.]);v=np.array([.003]);k=1e-9;L=np.zeros(13);hist=[];M0=(N[0,0]*m).sum();M20=(N[0,0]*m*m).sum()
   def out(t):
    actualN=N.sum()+ov[:,:,1].sum();target=N0/(1+(1-2*frag)*.5*k*N0*t)
    M1=(N[0,0]*m).sum()+ov[:,:,0].sum();M2=(N[0,0]*m*m).sum()
    # coagulation only second moment analytic; breakup depends fragmentation law.
    m2target=M20+k*M0*M0*t if frag==0 else None
    hist.append([t,actualN,target,M1,M2,m2target or 0.,ov[:,:,0].sum()])
   out(0.)
   for t in range(1,int(600/dt)+1):
    w=group_mass(N,m,ov,v);coag(N,ov,m,D,V,rho,T,md,w,dt,1.,0,L,False,False,k,frag)
    if t*dt%60==0:out(t*dt)
   h=np.array(hist);key=f'B{B}-dt{dt}-frag{frag}';series[key]=h
   rows.append(dict(key=key,B=B,dt=dt,forced_fragment=frag,max_number_relative=float(np.max(abs(h[:,1]-h[:,2])/h[:,2])),max_mass_relative=float(np.max(abs(h[:,3]-M0)/M0)),max_second_moment_relative=float(np.max(abs(h[:,4]-h[:,5])/h[:,5])) if frag==0 else None,initial_mass=M0,initial_M2=M20,overflow_kg=float(h[-1,-1]),ledger=L.tolist()))
# Exact individual pivot operations, same mass+count including overflow/disappearance.
pivots=[]
m,D,V=setup(48)
for mass in [m[0]/4,m[0],m[8]*1.15,m[30]*1.3,m[-1],m[-1]*1.1]:
 for count in [1.,100.,100000.]:
  a=np.zeros(len(m));ov=np.zeros(2);lost=deposit(a,ov,count,mass,m)
  pivots.append(dict(mass=mass,count=count,relative_mass_error=abs((a*m).sum()+ov[0]-mass*count)/(mass*count),relative_number_error=abs(a.sum()+ov[1]+lost-count)/count,overflow_mass=ov[0],dissolved_number=lost))
# Direct cold paired collision/riming using actual kernel with forced constant K.
riming=[]
for T0 in [253.15,268.15,273.14,273.15,278.15]:
 for nliq in [1e5,1e7]:
  B=48;m,D,V=setup(B);N=np.zeros((2,1,B));ov=np.zeros((2,1,2));md=np.array([1.]);T=np.array([T0]);v=np.array([.003])
  deposit(N[0,0],ov[0,0],nliq,1e-10,m);deposit(N[1,0],ov[1,0],1e4,1e-8,m)
  w=group_mass(N,m,ov,v);H=ent(md,w,T);oldN=N.sum();L=np.zeros(13)
  coag(N,ov,m,D,V,np.array([1.225]),T,md,w,30.,1.,2,L,False,False,1e-8)
  w1=group_mass(N,m,ov,v);T1=temp(md,w1,H)
  Cold=cp_old=CPD*md[0]+CPV*w[0,0]+CPL*(w[1,0]+w[2,0])+CPI*(w[3,0]+w[4,0])
  Cnew=CPD*md[0]+CPV*w1[0,0]+CPL*(w1[1,0]+w1[2,0])+CPI*(w1[3,0]+w1[4,0])
  expected=TR+(Cold*(T0-TR)+LF*L[4])/Cnew
  riming.append(dict(T0=T0,n_liquid=nliq,rimed_kg=L[4],T1=float(T1[0]),reference_T=expected,error_T=float(abs(T1[0]-expected)),mass_abs=float(abs(w1.sum()-w.sum())),count_error=float(abs(N.sum()+ov[:,:,1].sum()-(oldN-L[2]-L[1]))),ice_count_error=float(abs(N[1].sum()+ov[1,:,1].sum()-1e4))))
json.dump(dict(boxes=rows,pivot=pivots,riming=riming),open('box-controls.json','w'),indent=2);np.savez_compressed('box-series.npz',**series)
for r in rows:print(r['key'],r['max_number_relative'],r['max_mass_relative'],r['max_second_moment_relative'],flush=True)
print('pivot/riming',len(pivots),len(riming))
