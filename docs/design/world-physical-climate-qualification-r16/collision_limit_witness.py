"""Direct compiled one-pair witness: existing R16 combined count/thermal
limiter vs ordered budget arithmetic; no change to column kernel."""
import math,json,numpy as np
from moving_column import add,edges,collisions,group
from mixed_column import CPD,CPV,CPL,CPI,LF,TR
b=edges(48);N=1e6;m=math.pi/6*1000*1e-9;mi=.5*m;dz=1.;D0=.001;pairs=[]
for raw,heat in [(.8,.3),(.4,.3),(.2,.3),(.8,.1),(.8,1.),(.1,.3)]:
 X=np.zeros((2,1,len(b)*2,4));ov=np.zeros((2,1,8));L=np.zeros(17)
 add(X[0,0],ov[0,0],N,m,0.,0.,b,L[1:2]);add(X[1,0],ov[1,0],N,mi,0.,0.,b,L[1:2])
 w=group(X,ov,np.array([.01]));md=np.array([100.]);ct=CPD*md[0]+CPV*w[0,0]+CPL*(w[1,0]+w[2,0])+CPI*(w[3,0]+w[4,0]);T=np.array([TR-heat*N*m*LF/ct])
 D=np.zeros(X.shape[:3]);V=D.copy();D[X[:,:,:,0]>0]=D0
 vel=raw/N/(.5*math.pi/4*(2*D0)**2);V[1,0,X[1,0,:,0]>0]=vel
 initial=X.sum((0,1,2));collisions(X,ov,b,D,V,T,md,w,1.,dz,1,L,2)
 actual=L[3]/N;count_limited=min(raw,.2);old_pred=count_limited*min(1.,heat/raw);ordered=min(count_limited,heat)
 fin=X.sum((0,1,2))+ov[:,:,:4].sum((0,1))+ov[:,:,4:].sum((0,1))
 pairs.append(dict(raw_fraction=raw,heat_fraction=heat,count_limited=count_limited,actual_compiled=actual,old_formula=old_pred,ordered_formula=ordered,water_rel=abs(fin[1]-initial[1])/initial[1],thermal_headroom_used=actual/heat,passed=bool(abs(actual-old_pred)<1e-12 and abs(fin[1]-initial[1])/initial[1]<1e-12),scope='existing kernel witness, ordered variant arithmetic only'))
json.dump(pairs,open('collision-limit-witness.json','w'),indent=2);print(pairs)
