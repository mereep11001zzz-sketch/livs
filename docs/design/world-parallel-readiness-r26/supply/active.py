import numpy as np
from scipy.linalg import qr,solve_triangular
from scipy.optimize import nnls

def polish(x,H,q,A,b,upper,s,opt,maxit=600):
 # Primal active set in diagonally whitened coordinates; independent working set and exact equality-constrained minimizer.
 n=len(x);root=np.sqrt(H);y=x*root;y0=-q/root
 C=np.vstack([A,np.eye(n),-np.eye(n)])/root;d=np.r_[b,upper,np.zeros(n)];norm=np.linalg.norm(C,axis=1);nz=norm>1e-13;C=C[nz]/norm[nz,None];d=d[nz]/norm[nz];
 eq=s[None,:]/root;en=float(np.linalg.norm(eq));eq=eq/en if en>0 else np.empty((0,n));ed=np.array([opt/en]) if en>0 else np.empty(0);neq=len(ed)
 # Start with independent active rows; active tolerance is numerical only, not physical acceptance relaxation.
 W=[];basis=[eq[0].copy()] if neq else []
 def add(j):
  z=C[j].copy()
  for v in basis:z-=v*np.dot(v,z)
  for v in basis:z-=v*np.dot(v,z)
  if np.linalg.norm(z)<1e-9:return False
  basis.append(z/np.linalg.norm(z));W.append(int(j));return True
 def rebuild():
  nonlocal basis
  basis=[eq[0].copy()] if neq else [];ww=W.copy();W.clear()
  for j in ww:add(j)
 for j in np.where(d-C@y<1e-8)[0]:add(j)
 history=[]
 for it in range(maxit):
  F=np.vstack([eq,C[W]]) if W else eq.copy();g=np.r_[ed,d[W]] if W else ed.copy()
  if len(F):
   Q,T=qr(F.T,mode='economic');rhs=F@y0-g;lam=solve_triangular(T,solve_triangular(T.T,rhs,lower=True),lower=False);target=y0-F.T@lam
  else:target=y0.copy();lam=np.empty(0)
  violation=C@target-d
  if np.max(violation,initial=0)<2e-10:
   y=target
   if not W or np.min(lam[neq:],initial=0.)>=-1e-9:return y/root,dict(active_iterations=it+1,active_status='stationary',working_set=len(W))
   idx=int(np.argmin(lam[neq:]));W.pop(idx);rebuild();continue
  p=target-y;rate=C@p;slack=d-C@y;eligible=np.where((rate>1e-12)&(violation>2e-10))[0];vals=np.maximum(0.,slack[eligible])/rate[eligible];order=np.argsort(vals,kind='stable');added=False
  for k in order:
   j=int(eligible[k]);alpha=min(1.,float(vals[k]));
   if j not in W and add(j):y=y+alpha*p;added=True;break
  if not added:return y/root,dict(active_iterations=it+1,active_status='blocked_degenerate',working_set=len(W))
 return y/root,dict(active_iterations=maxit,active_status='iteration_limit',working_set=len(W))
