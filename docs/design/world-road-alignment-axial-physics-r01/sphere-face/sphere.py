"""LIVS design-only rotating isothermal column on an icosahedral spherical mesh."""
import numpy as np
from scipy.spatial import ConvexHull
R=1_250_000.; G=9.80665; C2=287.05*285.; C=np.sqrt(C2); OMEGA=2*np.pi/86400.; M0=101100/G
def unit(x): return x/np.linalg.norm(x,axis=-1,keepdims=True)
def dot(a,b): return np.sum(a*b,axis=-1)
def pt(v,r,s): return v-(dot(v,s)/(1+dot(r,s)))[:,None]*(r+s)
def tangent(v,r): return v-dot(v,r)[:,None]*r
class Mesh:
 def __init__(self,level,radius=R):
  phi=(1+np.sqrt(5))/2
  x=unit(np.array([(0,a,b*phi) for a in [-1,1] for b in [-1,1]]+[(a,b*phi,0) for a in [-1,1] for b in [-1,1]]+[(b*phi,0,a) for a in [-1,1] for b in [-1,1]],float))
  faces=ConvexHull(x).simplices.tolist(); verts=list(x)
  for _ in range(level):
   mid={}; new=[]
   def midpoint(a,b):
    k=tuple(sorted((a,b)))
    if k not in mid: mid[k]=len(verts); verts.append(unit(verts[a]+verts[b]))
    return mid[k]
   for a,b,c in faces:
    d,e,f=midpoint(a,b),midpoint(b,c),midpoint(c,a)
    new.extend([(a,d,f),(d,b,e),(f,e,c),(d,e,f)])
   faces=new
  self.vertices=np.array(verts); self.faces=np.array(faces)
  t=self.vertices[self.faces]; self.r=unit(t.sum(axis=1))
  a,b,c=t[:,0],t[:,1],t[:,2]
  self.area=2*np.arctan2(np.abs(dot(a,np.cross(b,c))),1+dot(a,b)+dot(b,c)+dot(c,a))*radius**2
  edges={}
  for i,(a,b,c) in enumerate(faces):
   for k in [(a,b),(b,c),(c,a)]: edges.setdefault(tuple(sorted(k)),[]).append(i)
  assert all(len(v)==2 for v in edges.values())
  k=np.array(list(edges)); ij=np.array(list(edges.values())); self.i,self.j=ij.T
  a,b=self.vertices[k[:,0]],self.vertices[k[:,1]]
  self.edge=unit(a+b); n=unit(np.cross(a,b))
  n*=np.sign(dot(n,self.r[self.j]-self.r[self.i]))[:,None]; self.n=n
  self.L=radius*np.arccos(np.clip(dot(a,b),-1,1)); self.radius=radius
  self.ri=self.r[self.i]; self.rj=self.r[self.j]
  self.inv_area=1/self.area
  self.perimeter=np.bincount(self.i,self.L,len(faces))+np.bincount(self.j,self.L,len(faces))
  self.f=2*OMEGA*self.r[:,2]
 def accumulate(self,i,value):
  return np.column_stack([np.bincount(i,value[:,k],len(self.r)) for k in range(value.shape[1])])
 def rhs(self,U,z):
  m=U[:,0]; v=U[:,1:4]/m[:,None]; q=U[:,4]/m
  i,j=self.i,self.j; vi=pt(v[i],self.ri,self.edge); vj=pt(v[j],self.rj,self.edge)
  hi=np.maximum(z[i],z[j]); ml=m[i]*np.exp(-G*(hi-z[i])/C2); mr=m[j]*np.exp(-G*(hi-z[j])/C2)
  ni,nj=dot(vi,self.n),dot(vj,self.n)
  s=np.maximum(np.abs(ni),np.abs(nj))+C
  fm=.5*(ml*ni+mr*nj-s*(mr-ml))
  # Shared mass flux; upwind specific tracer is positivity-compatible with mass.
  fq=fm*np.where(fm>=0,q[i],q[j])
  # Split acoustic/transport candidate: acoustic dissipation acts on normal
  # velocity only; tangential momentum is carried by actual mass flux.
  adv=fm[:,None]*np.where((fm>=0)[:,None],vi,vj)
  p=.5*C2*(ml+mr)-.25*s*(ml+mr)*(nj-ni)
  fmi=pt(adv+(p-C2*ml)[:,None]*self.n,self.edge,self.ri)
  fmj=pt(adv+(p-C2*mr)[:,None]*self.n,self.edge,self.rj)
  fi=np.column_stack((fm,fmi,fq))*self.L[:,None]
  fj=np.column_stack((fm,fmj,fq))*self.L[:,None]
  d=(self.accumulate(j,fj)-self.accumulate(i,fi))*self.inv_area[:,None]
  d[:,1:4]=tangent(d[:,1:4],self.r)
  return d
 def rotate(self,U,dt,rot):
  x=U.copy(); p=x[:,1:4]; angle=-self.f*dt*rot
  x[:,1:4]=np.cos(angle)[:,None]*p+np.sin(angle)[:,None]*np.cross(self.r,p)
  return x
 def step(self,U,z,dt,rot=1):
  a=self.rotate(U,dt/2,rot); b=a+dt*self.rhs(a,z)
  if np.min(b[:,0])<=0 or np.min(b[:,4])< -1e-12: raise ValueError('nonpositive RK stage')
  x=.5*(a+b+dt*self.rhs(b,z)); x=self.rotate(x,dt/2,rot)
  x[:,1:4]=tangent(x[:,1:4],self.r)
  if np.min(x[:,0])<=0 or np.min(x[:,4])< -1e-12 or np.max(x[:,4]-x[:,0])>1e-9 or not np.isfinite(x).all(): raise ValueError('nonpositive or nonfinite state')
  return x
 def evolve(self,U,z,duration,rot=1,cfl=.35):
  time=0.; steps=0
  while time<duration:
   speed=np.linalg.norm(U[:,1:4],axis=1)/U[:,0]
   dt=min(duration-time,cfl*np.min(self.area/self.perimeter/(speed+C)))
   U=self.step(U,z,dt,rot); time+=dt; steps+=1
  return U,steps
 def totals(self,U):
  m,q=np.dot(self.area,U[:,0]),np.dot(self.area,U[:,4])
  return np.array([m,q,m-q])
 def rms(self,x):
  return np.sqrt(np.dot(self.area,x*x)/self.area.sum())
def state(m,vel,q):
 return np.column_stack((m,m[:,None]*vel,m*q))
