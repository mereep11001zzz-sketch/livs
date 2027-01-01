import numpy as np,json,math
from moving_column import add,edges,fallout,group,table,geometry,collisions
from mixed_column import ent,temp,G
from vapor_physics import props,saturation
from sectional import MAX
rows=[]
def addrow(name,ok,**kw):rows.append(dict(name=name,passed=bool(ok),**kw))
b=edges(48);j=20;l,h=b[j-1],b[j];m1=l+(h-l)*.2;m2=l+(h-l)*.8;m0=(m1+m2)/2
# Non-identifiability: equal N and M but distinct number lost at threshold.
cut=(m1+m0)/2
for K in (1,2,4,8):
 for flip in (False,True):
  a=np.zeros((len(b)*K,4));c=a.copy();ov=np.zeros(8);d=np.zeros(1)
  add(a,ov,100.,m0,0.,0.,b,d)
  for m in ([m2,m1] if flip else [m1,m2]):add(c,ov,50.,m,0.,0.,b,d)
  def surviving(x):return sum(n for n,m,_,_ in x if n>0 and m/n>cut)
  err=abs(surviving(c)-50.)
  addrow('same_two_moments',abs(a[:,0].sum()-c[:,0].sum())<1e-10 and abs(a[:,1].sum()-c[:,1].sum())<1e-15 and (K==1 and err==50. or K>=2 and err<1e-10),K=K,flip=flip,surviving_mono=surviving(a),surviving_bimodal=surviving(c),expected_bimodal=50.,error=err)
# Exact transport across differing slot ordinals. Rime density & volume travel.
for K in (2,4,8):
 b=edges(48);X=np.zeros((2,2,len(b)*K,4));ov=np.zeros((2,2,8));L=np.zeros(17)
 for k,order in [(0,[m1,m2]),(1,[m2,m1])]:
  for m in order:add(X[1,k],ov[1,k],100.,m,.2*m,.2*m/400,b,L[1:2])
 old=X.copy();Gnd=np.zeros((2,4));z=np.array([.5,1.5]);dz=1.;T=np.array([260.,260.]);md=np.ones(2);v=np.full(2,.001);w=group(X,ov,v);H=ent(md,w,T);E=(H+G*z*w.sum(0)).sum();V=np.full(X.shape[:3],.2)
 e=fallout(X,V,H,T,z,dz,1.,Gnd,b,ov,L)
 def spectrum(x):
  n=x[:,0];return sorted((round(m/n0,25),n0) for n0,m,_,_ in x if n0>0)
 ex=old.sum((0,1,2));got=X.sum((0,1,2))+Gnd.sum(0)+ov[:,:,:4].sum((0,1))+ov[:,:,4:].sum((0,1))
 errors=np.abs(got-ex)/np.maximum(ex,1e-30)
 after=group(X,ov,v);energy=abs((H+G*z*after.sum(0)).sum()+e-E)/abs(E)
 N0=sorted(spectrum(X[1,0]));N1=sorted(spectrum(X[1,1]))
 mass0=np.array([n for _,n in N0]);mass1=np.array([n for _,n in N1])
 addrow('cross_cell_slots',max(errors)<1e-12 and energy<1e-12 and len(N0)==2 and len(N1)==2 and np.allclose(mass0,[100,100]) and np.allclose(mass1,[80,80]),K=K,ledger=errors.tolist(),energy_error=energy,bottom_spectrum=N0,top_spectrum=N1)
# Collision two stages: identical initial state, distinct actual cohorts.
for K in (2,4,8):
 X=np.zeros((2,1,len(b)*K,4));ov=np.zeros((2,1,8));L=np.zeros(17);md=np.ones(1);T=np.array([260.]);p=np.array([85000.]);rho=np.array([1.]);tm,td,ta=table('column_8elements')
 for m in [m1,m2]:add(X[1,0],ov[1,0],1e6,m,.2*m,.2*m/400,b,L[1:2])
 old=X.sum((0,1,2));w=group(X,ov,np.array([.001]));D,V,A,*_=geometry(X,T,p,rho,1,tm,td,ta);collisions(X,ov,b,D,V,T,md,w,1.,1.,1,L,0)
 final=X.sum((0,1,2))+ov[:,:,:4].sum((0,1))+ov[:,:,4:].sum((0,1))
 target=old.copy();target[0]+=L[2]
 err=np.abs(final-target)/np.maximum(target,1e-30)
 addrow('gather_collision',max(err)<1e-10 and np.min(X)>=0,K=K,error=err.tolist(),events=L[3],number_change=L[2])
# Exact physical overflow vs tiny/normal bound: not clamped.
for K in (1,2,4,8):
 X=np.zeros((len(b)*K,4));ov=np.zeros(8);d=np.zeros(1)
 add(X,ov,10,.999*MAX,0.,0.,b,d);add(X,ov,10,1.01*MAX,0.,0.,b,d)
 addrow('upper_domain',abs(ov[1]-10*1.01*MAX)<1e-18 and abs(X[:,1].sum()-10*.999*MAX)<1e-18,K=K,inside=X[:,1].sum(),overflow=ov[1])
json.dump(rows,open('cohort-control-results.json','w'),indent=2)
print('controls',len(rows),'passed',sum(r['passed'] for r in rows));print([r for r in rows if not r['passed']])
