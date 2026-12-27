"""Posterior-only broad volume field with local named-support deficit constraint.
No old shell union, no ring-based y-height scaling, no pushing internal shapes.
"""
import pathlib,json,numpy as np,hashlib
from scipy.ndimage import gaussian_filter
from scipy.interpolate import RectBivariateSpline
P=pathlib.Path(__file__).resolve().parent
D=np.load(P.parent/'w139-body/candidate-T.npz');v=D['exterior_v'];f=D['exterior_f']
assert hashlib.sha256((P.parent/'w139-body/candidate-T.npz').read_bytes()).hexdigest()=='b08a64d79285f5d0d369a940229e4ce1e04c7dae2a554c946a15d5049247b5be'
Lpath=P.parent/'w137-body/candidate-L.npz'
assert hashlib.sha256(Lpath.read_bytes()).hexdigest()=='ea3e5a135e14a895b9287cf55b1bc0dd98ad0702a8365fe847d84525f1e31cbd'
sm=np.load(P/'support-map.npz');xg=sm['x_m'];zg=sm['z_m'];X=xg[:,None];Z=zg[None,:]
def smooth(t):
 t=np.clip(t,0,1);return t*t*t*(t*(6*t-15)+10)
# Two oblique posterior lobes, a smooth local support transition and medial fold taper. Region bounded in 3D and anterior unchanged.
# Support deficit from L is positive only; L failed model and not truth, capped to avoid inflation to arbitrary internal lobes.
# Limit the internal influence to valid posterior named support and use diffusion at 15 mm length scale.
deficit=sm['clearance_deficit_m']
raw=np.minimum(deficit,.012)
gradual=gaussian_filter(raw,sigma=(3.,4.),mode='constant')
# Ensure exact bilateral symmetry; fixed L almost symmetric but independent left/right may differ by numerical label cell.
gradual=.5*(gradual+gradual[::-1])
# spatial support weight separate from local volume: zero at lateral extent and ends, no fixed horizontal band.
# center rises toward lateral, inner medial fold lies lower; broad vertical field rather than one ring.
zc=.815+.025*smooth((np.abs(X)-.04)/.11)
broad=np.exp(-((np.abs(X)-.075)/.056)**4-((Z-zc)/.053)**4)
# central groove remains independently constrained: do not fill all medial cleft; preserve inner thigh separation.
medial=smooth(np.abs(X)/.042)
wm=smooth((.163-np.abs(X))/.047)*smooth((Z-.750)/.035)*smooth((.970-Z)/.047)
# U: limited support-only correction, V: body shape informed positive volume transfer undergluteal, belt not imposed.
weights={'U':np.maximum(0,gradual)*wm*medial,
         'V':(np.maximum(0,gradual)*.55+.016*broad)*wm*medial}
def moments(v,f):
 t=v[f];q=(t[:,0]*np.cross(t[:,1],t[:,2])).sum(1)/6;V=q.sum();M=(q[:,None]*t.sum(1)).sum(0)/4;return V,M
def topology(v,f):
 e=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1);face=np.tile(np.arange(len(f)),3);o=np.lexsort((e[:,1],e[:,0]));e=e[o];face=face[o];es,n=np.unique(e,axis=0,return_counts=True);adj=(e[:-1]==e[1:]).all(1);pp=np.c_[face[:-1][adj],face[1:][adj]];ee=e[:-1][adj]
 t=v[f];nn=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);size=np.linalg.norm(nn,axis=1);nn/=np.maximum(size[:,None],1e-20);ang=np.degrees(np.arccos(np.clip((nn[pp[:,0]]*nn[pp[:,1]]).sum(1),-1,1)))
 cent=v[ee].mean(1);cap=(cent[:,2]<.5201)|(cent[:,2]>1.2599)
 sel=(abs(cent[:,0])<.163)&(cent[:,2]>.750)&(cent[:,2]<.97)&(cent[:,1]>.025)
 def st(s):
  a=ang[s];return {'max_deg':float(a.max()),'p95_deg':float(np.percentile(a,95)),'over40':int((a>40).sum()),'over90':int((a>90).sum())}
 V,M=moments(v,f)
 return dict(non2_edges=int((n!=2).sum()),near_degenerate_faces=int((size<1e-12).sum()),outer_volume_L=V*1000,centroid_mm=(M/V*1000).tolist(),noncap=st(~cap),local_posterior=st(sel&~cap))
stats={}
for m,field in weights.items():
 # bicubic continuous support/shape correction field sampled on actual T surface. Never use old inner material positions as direct vertex targets.
 spl=RectBivariateSpline(xg,zg,field,kx=3,ky=3)
 xx,yy,zz=v.T
 amp=np.maximum(0,spl.ev(xx,zz))
 # preserve all anterior/medial/outer vertices explicitly. Posterior-only smooth taper in Y prevents medial and anterior shift.
 mask=(np.abs(xx)<.163)&(zz>.750)&(zz<.970)&(yy>.025)
 taper=smooth((yy-.025)/.045)
 dy=np.where(mask,amp*taper,0)
 q=v.copy();q[:,1]+=dy
 # guarantee source outside byte invariant; all XZ unchanged; no hard target on skin support
 assert np.array_equal(q[~mask],v[~mask]) and np.array_equal(q[:,[0,2]],v[:,[0,2]])
 stat=topology(q,f);stat.update({'source_topology_equal':True,'all_XZ_exact':True,'outside_mask_exact':True,'changed_vertices':int(np.count_nonzero(np.any(q!=v,axis=1))),'active_mask_vertices':int(mask.sum()),'max_y_displacement_mm':float(dy.max()*1000),'nonnegative_y_displacement':bool((dy>=0).all()),'source_volume_L':topology(v,f)['outer_volume_L']})
 np.savez_compressed(P/f'candidate-{m}.npz',exterior_v=q,exterior_f=f,changed_indices=np.flatnonzero(mask),changed_y_m=q[mask,1],source_sha256='b08a64d79285f5d0d369a940229e4ce1e04c7dae2a554c946a15d5049247b5be')
 stats[m]=stat
(P/'results.json').write_text(json.dumps({'source_T':topology(v,f),'candidate':stats,'region':{'X_abs_less_m':.163,'Z_between_m':[.750,.970],'Y_greater_m':.025},'method':{'U':'positive fixed-L posterior clearance deficit limited12mm and diffused15–20mm; exact XZ and anterior/lateral fixed','V':'55% same diffuse support + positive broad two-lobe volume16mm nominal, medial fade; independent hypothesis not measured anatomy'}},indent=2)+'\n')
np.savez_compressed(P/'correction-fields.npz',x_m=xg,z_m=zg,U_m=weights['U'],V_m=weights['V'])
print(stats)
