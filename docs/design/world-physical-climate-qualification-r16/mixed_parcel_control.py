"""Independent coupled-vapor parcel comparison with continuously evolving
sphere sizes against R15 sequential and R16 symmetric phase ordering.
No collisions, freezing, activation or settling. Same continuum formula,
not a test against observations."""
import math,numpy as np,json
from scipy.integrate import solve_ivp
from moving_column import physical_grow,group,edges,joint_grow
from mixed_column import CPD,CPV,CPL,CPI,LOFF,IOFF,EPS,RD,RV,ent,temp
from vapor_physics import props,saturation
rows=[]
b=edges(48)
for T0 in (253.15,263.15):
 for rh in (.8,1.,1.03):
  for diam_ice in (20e-6,200e-6):
   p=85000.;md=np.array([1.]);e=rh*saturation(T0,False);v0=EPS*e/(p-e);mass0=np.array([.001,.00015]);dens=np.array([1000.,917.]);diam=np.array([18e-6,diam_ice]);N=mass0/(math.pi/6*dens*diam**3)
   w=np.array([[v0],[mass0[0]],[0.],[mass0[1]],[0.]])
   H=ent(md,w,np.array([T0]));water=v0+mass0.sum()
   def rhs(t,y):
    y=np.maximum(0.,np.array(y));v=water-y.sum();T=(H[0]-LOFF*v-IOFF*y[1])/(CPD+CPV*v+CPL*y[0]+CPI*y[1]);ev=p*v/(EPS+v)
    ans=[]
    for q in (0,1):
     s=ev/saturation(T,bool(q))-1.;R=props(T,p,ev,bool(q))[-1];D=(6*y[q]/(N[q]*math.pi*dens[q]))**(1/3)
     ans.append(N[q]*2*math.pi*D*s/R if y[q]>0 else 0.)
    return ans
   end=120.;ref=np.maximum(0.,solve_ivp(rhs,(0,end),mass0,rtol=1e-10,atol=1e-14,max_step=.1).y[:,-1])
   for mode in (0,1,2):
    for dt in (10.,5.,2.5,1.25):
     X=np.zeros((2,1,len(b),4));ov=np.zeros((2,1,8));L=np.zeros(17);diag=np.zeros(5);v=v0
     for q in (0,1):X[q,0,np.searchsorted(b,mass0[q]/N[q]),:2]=[N[q],mass0[q]]
     stats=np.zeros(5);diagnostics=np.zeros((5,9));ok=True
     for _ in range(round(end/dt)):
      if mode==2:
       w=group(X,ov,np.array([v]));T=temp(md,w,H);D=np.zeros(X.shape[:3]);V=D.copy()
       for q in (0,1):
        n=X[q,0,:,0];m=X[q,0,:,1]
        D[q,0]=(6*np.divide(m,n,out=np.zeros_like(m),where=n>0)/(math.pi*dens[q]))**(1/3)
       a,ok=joint_grow(X,ov,b,D,V,dt,md,w,H,np.array([p]),T,1,L,diagnostics,stats);v-=a[0]
       if not ok:break
       continue
      order=[(0,1.),(1,1.)] if mode==0 else [(0,.5),(1,1.),(0,.5)]
      for q,f in order:
       w=group(X,ov,np.array([v]));T=temp(md,w,H);D=np.zeros(X.shape[:3]);V=D.copy();n=X[q,0,:,0];m=X[q,0,:,1]
       D[q,0]=(6*np.divide(m,n,out=np.zeros_like(m),where=n>0)/(math.pi*dens[q]))**(1/3)
       a=physical_grow(X,ov,b,D,V,q,-1,dt*f,md,w,H,np.array([p]),T,1,L,diag)[0];v-=a
     final=X[:,:,:,1].sum((1,2))+ov[:,:,1].sum(1)+ov[:,:,5].sum(1)
     err=np.abs(final-ref)/mass0
     rows.append(dict(T=T0,RH=rh,ice_diameter=diam_ice,mode=mode,dt=dt,reference=ref.tolist(),final=final.tolist(),error_initial=err.tolist(),max_error=float(max(err)),water_error=abs(v+final.sum()-water),saturation_cross=diag[3],completed=bool(ok),jointstats=stats.tolist()))
json.dump(rows,open('mixed-parcel-results.json','w'),indent=2)
for mode in (0,1,2):
 for dt in (10.,5.,2.5,1.25):
  z=[r for r in rows if r['mode']==mode and r['dt']==dt]
  print(mode,dt,'max error',max(r['max_error'] for r in z),'water',max(r['water_error'] for r in z),flush=True)
