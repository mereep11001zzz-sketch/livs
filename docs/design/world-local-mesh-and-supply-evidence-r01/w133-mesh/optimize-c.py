"""C: same area profile as A, optimise independent perimeter slopes, not a visual pass."""
import numpy as np,pathlib,json
from scipy.interpolate import CubicHermiteSpline
from scipy.optimize import minimize,brentq
from scipy.spatial import cKDTree
P=pathlib.Path(__file__).resolve().parent;s=np.load(P.parent/'w132-body/parallel/field-local.npz')
v=s['pelvis_3_v'];ef=s['exterior_f'];ev=s['exterior_v'];f=np.vstack([s['pelvis_3_f'],s['pelvis_3_cap']])
z=np.array(sorted(set(round(i,10) for i in np.unique(v[:,2]))))
w=np.array([np.ptp(v[np.isclose(v[:,2],h,atol=1e-9,rtol=0),0]) for h in z])
anchor=np.array([.95,1.015,1.08]);aw=np.interp(anchor,z,w)
# Extract seam edges and their two incident triangle coordinate arrays; objective operates only on 3 seam rings.
ed=np.sort(np.vstack([ef[:,[0,1]],ef[:,[1,2]],ef[:,[2,0]]]),axis=1);sid=np.tile(np.arange(len(ef)),3);o=np.lexsort((ed[:,1],ed[:,0]));ed=ed[o];sid=sid[o];ii=np.where((ed[1:]==ed[:-1]).all(1))[0];pr=np.column_stack([sid[ii],sid[ii+1]]);ed=ed[ii]
pairs=[]
for h in anchor:
 m=np.isclose(ev[ed][:,:,2],h,atol=1e-9,rtol=0).all(1);pairs.append(ev[ef[pr[m]]])
def trans(a,p,c=0):
 a=np.asarray(a);r=a.reshape(-1,3).copy();h=r[:,2];sel=(h>.95+1e-9)&(h<1.08-1e-9)&(abs(h-1.015)>1e-9);hh=h[sel]
 l=CubicHermiteSpline(anchor[:2],aw[:2],p[:2]);u=CubicHermiteSpline(anchor[1:],aw[1:],p[2:])
 fx=np.where(hh<1.015,l(hh),u(hh))/np.interp(hh,z,w)
 t=np.where(hh<1.015,(hh-.95)/.065,(hh-1.015)/.065);bubble=16*t*t*(1-t)**2
 r[sel,0]*=fx;r[sel,1]*=(1+c*bubble)/fx
 return r.reshape(a.shape)
def angles(p,c=0):
 out=[]
 for a in pairs:
  b=trans(a,p,c);n=np.cross(b[:,:,1]-b[:,:,0],b[:,:,2]-b[:,:,0]);n/=np.linalg.norm(n,axis=2)[:,:,None]
  out.append(float(np.degrees(np.arccos(np.clip((n[:,0]*n[:,1]).sum(1),-1,1))).max()))
 return np.array(out)
def objective(p):
 a=angles(p);l=CubicHermiteSpline(anchor[:2],aw[:2],p[:2]);wr=np.ptp(l(np.linspace(.95,1.015,100)))*1000
 # max prior limits independently; regularize width and upper shape extremes.
 return (max(0,a[0]-37.80)**2+max(0,a[1]-66.15)**2+max(0,a[2]-41.45)**2)*1000+wr**2*.1+np.sum(a)*.03
res=minimize(objective,[.723,.472,-2.057,-1.481],method='Powell',bounds=[(-2,2),(-3,3),(-3,3),(-3,1)],options={'maxiter':40})
p=res.x
def vol(q):t=q[f];return abs(np.einsum('ni,ni->n',t[:,0],np.cross(t[:,1],t[:,2])).sum()/6)
old=vol(v);c=brentq(lambda c:vol(trans(v,p,c))-old,-.1,.1,xtol=1e-14);q=trans(v,p,c)
dist,idx=cKDTree(v).query(ev);ix=np.where((dist<1e-10)&(ev[:,2]>.95+1e-9)&(ev[:,2]<1.08-1e-9)&(abs(ev[:,2]-1.015)>1e-9))[0]
np.savez_compressed(P/'candidate-C.npz',pelvis_3_v=q,exterior_changed_indices=ix,exterior_changed_v=q[idx[ix]],source_blob='b7f83d963cb90ff61ca138aeb1dbe87e2099552d')
r={'objective':float(res.fun),'success':bool(res.success),'parameters_m_per_m':p.tolist(),'volume_correction':c,'angle_max_deg':angles(p,c).tolist(),'volume_difference_mL':(vol(q)-old)*1e6,'width_range_mm':float(np.ptp(CubicHermiteSpline(anchor[:2],aw[:2],p[:2])(np.linspace(.95,1.015,1000)))*1000),'scope':'diagnostic_only'}
(P/'C-optimization.json').write_text(json.dumps(r,indent=2)+'\n');print(r)
