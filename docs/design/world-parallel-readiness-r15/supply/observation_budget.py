from model import *
from scipy.interpolate import RegularGridInterpolator
rows=[]
for name in names:
 z=levels(sample(name,'truth',512));heights=np.linspace(z.min(axis=1),z.max(axis=1)+1,7).T[:,1:]
 u,v=np.meshgrid((np.arange(256)+.5)/256,(np.arange(256)+.5)/256);qq=np.column_stack([v.ravel(),u.ravel()]);true=sample(name,'truth',256)
 for n in (2,4,8,16):
  # Counterfactual extra *synthetic* measurements at full lattice; no added real observations.
  x,y=coordinates(n);q=terrain(name,orig[:,0,None,None]+x,orig[:,1,None,None]+y)
  out=np.stack([RegularGridInterpolator((np.linspace(0,1,n+1),)*2,q[i])(qq).reshape(256,256) for i in range(N)])
  c=levels(out);error=total=wet=wt=0.
  for k in range(heights.shape[1]):
   h=heights[:,k];V=volume_at(z,h);C=volume_at(c,h);W=(z<h[:,None]).mean(axis=1)*A;WC=(c<h[:,None]).mean(axis=1)*A
   error+=abs(V-C).sum();total+=V.sum();wet+=abs(W-WC).sum();wt+=W.sum()
  rows.append(dict(terrain=name,segments=n,synthetic_observations_per_cell=(n+1)**2,max_elevation_error_m=float(abs(out-true).max()),capacity_L1_scaled=float(error/total),wet_area_L1_scaled=float(wet/wt),actual_measurements=0,actual_qualified=False))
write('OBSERVATION-BUDGET.tsv',rows)
# Independent known physical edge-profile diagnostics under fixed head, rather than attributing flow changes to storage.
from independent import profile_exact
from dynamics import COEF
er=[]
for name in names:
 for i,j,s,t in shared_edges():
  x,y=orig[i];u=(np.arange(8192)+.5)/8192;true=terrain(name,x+1+0*u,y+u) if s==3 else terrain(name,x+u,y+1+0*u)
  for q in (.05,.25,.75):
   hi=float(true.min()+q*(true.max()-true.min())+.1);lo=hi-.3
   actual=COEF*L*float((np.maximum(hi-np.maximum(lo,true),0)**1.5).mean())
   for n in (1,4,8,16):
    if n==1:e,_=obs(name,2);e=e[:,:,[0,-1]]
    else:e,_=obs(name,n)
    cand=COEF*L*profile_exact(hi,lo,e[i,s]);er.append(dict(terrain=name,cell_a=i,cell_b=j,segments=n,hi=hi,lo=lo,known_q_m3_s=actual,candidate_q_m3_s=float(cand),absolute_error_m3_s=abs(actual-cand),actual_qualified=False))
write('FACE-FLOW-SENSITIVITY.tsv',er)
