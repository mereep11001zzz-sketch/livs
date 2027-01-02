from terrain import *
out=[]
for g,p,A,ids in group_inputs():
 t,w=geom(p,'legacy');r,q=geom(p,'linear');maxv=maxa=0
 for x in (.03,.13,.37,.71,1.1):
  h=p.min(axis=1)+x*np.ptp(p,axis=1);V,W=va(h,t,w,A);Vr,Wr=va(h,r,q,A)
  maxv=max(maxv,float((abs(V-Vr)/(A*np.maximum(1,np.ptp(p,axis=1)))).max()));maxa=max(maxa,float((abs(W-Wr)/A).max()))
 assert maxv<1e-12 and maxa<1e-12
 out.append(dict(group=g,cells=len(p),samples=5*len(p),max_scaled_volume_error=maxv,max_scaled_area_error=maxa))
dump('LINEAR-SUBDIVISION-REGRESSION.json',out)
