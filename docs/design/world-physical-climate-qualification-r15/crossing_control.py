import json,numpy as np,math
from moving_column import physical_grow,group,edges,geo,table
from vapor_physics import saturation
from mixed_column import EPS,ent,temp
from sectional import MRAIN,MSNOW
rows=[]
for ice in (False,True):
 q=int(ice);cut=MSNOW if ice else MRAIN;T0=258.15 if ice else 288.15;p=85000.;md=np.array([1.]);b=edges(48);N=1000.
 for initialS in (.03,.1):
  m=.999*cut;v0=EPS*saturation(T0,ice)*(1+initialS)/(p-saturation(T0,ice)*(1+initialS));w=np.zeros((5,1));w[0,0]=v0;w[1+2*q,0]=N*m;H=ent(md,w,np.array([T0]))
  outcomes={}
  for name,groups in [('split',(False,True)),('phase_wide',(-1,))]:
   X=np.zeros((2,1,len(b),4));ov=np.zeros((2,1,8));X[q,0,np.searchsorted(b,m),:2]=[N,N*m];v=v0;dt=30.;L=np.zeros(17);diag=np.zeros(5);tm,td,ta=table('column_8elements')
   couple=[]
   for large in groups:
    w=group(X,ov,np.array([v]));T=temp(md,w,H);D=np.zeros(X.shape[:3]);V=D.copy()
    for j in range(len(b)):
     n,mm,r,vol=X[q,0,j]
     if n>0 and mm>0:
      D[q,0,j],V[q,0,j],_,_=geo(n,mm,r,vol,q,T[0],p,md[0],1,tm,td,ta)
    a=physical_grow(X,ov,b,D,V,q,large,dt,md,w,H,np.array([p]),T,4,L,diag)[0];v-=a
    couple.append(a)
   final=X[q,:,:,1].sum();outcomes[name]=dict(transfer=couple,mass=final,mean_over_cut=final/N/cut,water_error=abs(v+final-v0-N*m))
  delta=outcomes['split']['mass']-outcomes['phase_wide']['mass']
  rows.append(dict(ice=ice,S=initialS,initial_mass=N*m,split=outcomes['split'],phase_wide=outcomes['phase_wide'],extra_transfer=delta,extra_rel_initial=delta/(N*m),double_count_reproduced=bool(outcomes['split']['transfer'][1]>0 and delta>0)))
json.dump(rows,open('crossing-results.json','w'),indent=2)
print(rows)
