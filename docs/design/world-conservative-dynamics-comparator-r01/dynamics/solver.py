"""Independent LIVS W117 conservative dynamics prototype. Isothermal single integrated column; no GCM claim."""
import numpy as np
G=9.80665;RD=287.05;T0=288.;C2=RD*T0;C=np.sqrt(C2);P0=101325.;M0=P0/G;CFL=.4;R=1250000.
def state(m,u=0.,v=0.,q=.008):
 m,u,v,q=np.broadcast_arrays(np.asarray(m,float),np.asarray(u,float),np.asarray(v,float),np.asarray(q,float))
 if np.any(m<=0) or np.any(q<0)or np.any(q>=1):raise ValueError("invalid state")
 return np.stack([m,m*u,m*v,m*q])
def hydrostatic(phi):return M0*np.exp(-np.asarray(phi)/C2)
def pressure(U):return G*U[0]
def primitives(U):m=U[0];return m,U[1]/m,U[2]/m,U[3]/m
def flux(U,axis):
 m,u,v,q=primitives(U)
 if axis==2:return np.stack([m*u,m*u*u+C2*m,m*u*v,m*u*q])
 if axis==1:return np.stack([m*v,m*u*v,m*v*v+C2*m,m*v*q])
 raise ValueError("axis")
def face_flux(U,phi,axis):
 """One shared positive-coordinate mass/tracer flux, two source-balanced momentum fluxes."""
 Rr=np.roll(U,-1,axis=axis);pr=np.roll(phi,-1,axis=axis-1)
 face=np.maximum(phi,pr);ml=np.exp(-(face-phi)/C2);mr=np.exp(-(face-pr)/C2)
 Ls=U*ml[None,...];Rs=Rr*mr[None,...]
 un=1 if axis==2 else 2
 a=np.maximum(np.abs(U[un]/U[0]),np.abs(Rr[un]/Rr[0]))+C
 f=.5*(flux(Ls,axis)+flux(Rs,axis))-.5*a[None,...]*(Rs-Ls)
 left=f.copy();right=f.copy()
 left[un]+=C2*(U[0]-Ls[0]);right[un]+=C2*(Rr[0]-Rs[0])
 return left,right,f[0],f[3]
def max_dt(U,dx,dy,cfl=CFL):
 m,u,v,q=primitives(U)
 return cfl/((np.max(np.abs(u))+C)/dx+(np.max(np.abs(v))+C)/dy)
def rotate(U,dt,f):
 V=U.copy();c=np.cos(f*dt);s=np.sin(f*dt)
 V[1]=c*U[1]+s*U[2];V[2]=-s*U[1]+c*U[2];return V
def step(U,phi,dx,dy,dt,f=0.):
 if dt>max_dt(U,dx,dy)*(1+1e-12):raise ValueError("CFL limit")
 V=rotate(U,dt/2,f)
 l,r,mx,qx=face_flux(V,phi,2);dxF=l-np.roll(r,1,axis=2)
 l,r,my,qy=face_flux(V,phi,1);dyF=l-np.roll(r,1,axis=1)
 Vn=V-dt/dx*dxF-dt/dy*dyF
 Vn=rotate(Vn,dt/2,f)
 if np.any(Vn[0]<=0) or np.any(Vn[3]<-1e-12) or np.any(Vn[3]>Vn[0]+1e-12) or not np.isfinite(Vn).all():raise ValueError("nonpositive state")
 rm=Vn[0]-U[0]+dt/dx*(mx-np.roll(mx,1,axis=1))+dt/dy*(my-np.roll(my,1,axis=0))
 rq=Vn[3]-U[3]+dt/dx*(qx-np.roll(qx,1,axis=1))+dt/dy*(qy-np.roll(qy,1,axis=0))
 return Vn,{'local_mass_residual':float(np.abs(rm).max()),'local_tracer_residual':float(np.abs(rq).max()),'cfl_fraction':float(dt/max_dt(U,dx,dy)*CFL)}
def evolve(U,phi,dx,dy,end,f=0.,factor=1.,snapshots=()):
 t=0.;steps=0;orig=U.copy();maxr=maxq=maxc=0.;minimum=float(U[0].min());qmin=float((U[3]/U[0]).min());qmax=float((U[3]/U[0]).max());records=[];snapshots=list(sorted(set(snapshots)|{0.,float(end)}));si=0;frames=[]
 while si<len(snapshots) and snapshots[si]==0:frames.append(U.copy());si+=1
 while t<end-1e-10:
  stop=snapshots[si] if si<len(snapshots) else end
  dt=min(max_dt(U,dx,dy)*factor,end-t,stop-t)
  if dt<=1e-10:
   t=stop;frames.append(U.copy());si+=1;continue
  U,d=step(U,phi,dx,dy,dt,f);t+=dt;steps+=1
  maxr=max(maxr,d['local_mass_residual']);maxq=max(maxq,d['local_tracer_residual']);maxc=max(maxc,d['cfl_fraction'])
  m,u,v,q=primitives(U);minimum=min(minimum,float(m.min()));qmin=min(qmin,float(q.min()));qmax=max(qmax,float(q.max()))
  if abs(t-stop)<1e-8:frames.append(U.copy());si+=1
  if steps%max(1,50)==0 or abs(t-end)<1e-8:records.append([t,float(np.sum(m)),float(np.sum(U[3])),float(np.max(np.hypot(u,v)))])
 report={'steps':steps,'seconds':t,'initial_mass':float(orig[0].sum()),'final_mass':float(U[0].sum()),'initial_vapour':float(orig[3].sum()),'final_vapour':float(U[3].sum()),'mass_rel_delta':float((U[0].sum()-orig[0].sum())/orig[0].sum()),'tracer_rel_delta':float((U[3].sum()-orig[3].sum())/max(orig[3].sum(),1e-30)),'max_local_mass_residual_kg_m2':maxr,'max_local_tracer_residual_kg_m2':maxq,'max_CFL':maxc,'minimum_mass':minimum,'q_min':qmin,'q_max':qmax,'records':records,'snapshot_seconds':snapshots}
 return U,report,np.stack(frames)

# Spherical mass/tracer transport operator only: physical prescribed FACE velocity, mass is prognostic.
# mu=sin latitude ascending from south to north, equal-area cells; one east flux and one north flux per shared face.
def spherical_geometry(H,W):
 mu=np.linspace(-1,1,H+1);lat=np.arcsin(mu);dlon=2*np.pi/W
 area=4*np.pi*R*R/(H*W);east_len=R*np.diff(lat)[:,None];north_len=R*np.cos(lat)[:,None]*dlon;north_len[[0,-1]]=0
 return area,east_len,north_len
def sphere_flow(H,W,convergent=False):
 area,el,nl=spherical_geometry(H,W);mu=np.linspace(-1,1,H+1);lon=np.arange(W)*2*np.pi/W
 # vertex streamfunction (m²/s). Shared face volume fluxes have exactly zero discrete divergence.
 psi=6*R*(1-mu[:,None]**2)*np.sin(lon[None,:])
 ve=(np.roll(psi,-1,axis=1)[1:]-np.roll(psi,-1,axis=1)[:-1])
 vn=-(np.roll(psi,-1,axis=1)-psi);vn[[0,-1]]=0
 if convergent:
  lc=(np.arange(W)+1)*2*np.pi/W
  ve+=el*5*np.sin(lc[None,:])
  vn[1:-1]+=nl[1:-1]*3*mu[1:-1,None]
 # Divide only by nonzero lengths; polar faces physically closed.
 u=ve/el;v=np.divide(vn,nl,out=np.zeros_like(vn),where=nl>0)
 return u,v
def sphere_flux(m,q,u,v):
 H,W=m.shape;area,el,nl=spherical_geometry(H,W)
 ue=u*el;vn=v*nl;vn[[0,-1]]=0
 east_donor=np.where(ue>=0,m,np.roll(m,-1,1));fe=ue*east_donor;te=fe*np.where(ue>=0,q,np.roll(q,-1,1))
 fn=np.zeros((H+1,W));tn=fn.copy();fn[1:-1]=vn[1:-1]*np.where(vn[1:-1]>=0,m[:-1],m[1:]);tn[1:-1]=fn[1:-1]*np.where(vn[1:-1]>=0,q[:-1],q[1:])
 out=(np.maximum(ue,0)+np.maximum(-np.roll(ue,1,1),0)+np.maximum(vn[1:],0)+np.maximum(-vn[:-1],0))/area
 return fe,fn,te,tn,area,out
def sphere_step(m,w,u,v,dt):
 q=w/m;fe,fn,te,tn,A,out=sphere_flux(m,q,u,v)
 if dt*out.max()>CFL*(1+1e-12):raise ValueError("CFL limit")
 dm=dt/A*(fe-np.roll(fe,1,1)+fn[1:]-fn[:-1]);dw=dt/A*(te-np.roll(te,1,1)+tn[1:]-tn[:-1])
 n=m-dm;z=w-dw
 assert np.min(n)>0 and np.min(z)>=-1e-12 and np.max(z/n)<1 and np.all(fn[0]==0) and np.all(fn[-1]==0)
 return n,z,{'mass_cell_residual':float(np.max(abs(n-m+dm))),'tracer_cell_residual':float(np.max(abs(z-w+dw))),'north_south_pole_flux':float(max(abs(fn[0]).max(),abs(fn[-1]).max())),'CFL':float(dt*out.max()),'global_flux_divergence_kg_s':float((fe-np.roll(fe,1,1)+fn[1:]-fn[:-1]).sum())}
