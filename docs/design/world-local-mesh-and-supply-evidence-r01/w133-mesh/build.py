"""Matched P0 diagnostic only. Source immutable, outer pelvis alone transformed."""
import numpy as np, json, pathlib, hashlib, csv
from scipy.interpolate import CubicHermiteSpline
from scipy.optimize import brentq
P=pathlib.Path(__file__).resolve().parent
S=P.parent/'w132-body/parallel/field-local.npz'
if not S.exists():raise RuntimeError('recover fixed 016a599d stage1/field-local/geometry.npz before running')
src=np.load(S)
assert hashlib.sha1(b'blob '+str(S.stat().st_size).encode()+b'\0'+S.read_bytes()).hexdigest()=='b7f83d963cb90ff61ca138aeb1dbe87e2099552d'
v=src['pelvis_3_v'];f=np.vstack([src['pelvis_3_f'],src['pelvis_3_cap']])
z=np.unique(v[:,2]); z=np.array(sorted(set(round(i,10) for i in z)))
# Original width on ring, no external model and no inferred tissue anatomy.
w=np.array([np.ptp(v[np.isclose(v[:,2],h,atol=1e-9,rtol=0),0]) for h in z])
anchor=np.array([.95,1.015,1.08])
aw=np.interp(anchor,z,w)
# End slopes approximated from neighboring unchanged outer body at ports,
# endpoint zero is conservative for lower horizontal thigh; waist slope based on actual local source.
desired=CubicHermiteSpline(anchor,aw,[0,0,-1.3])
def widths(h):
 return np.interp(h,z,w)
def area_shape(z):
 t=np.clip((z-.95)/.065,0,1);u=np.clip((z-1.015)/.065,0,1)
 # W132 compensated piecewise Hermite profile; old section reference from source.
 a,b,c=.044,.08799785610153493,.05
 A=np.where(z<=1.015,a+(b-a)*t,b+(c-b)*u)
 def interp(t,a,b,s0,s1):
  h=.065; coef=-30*(h*(s0-s1)/12)
  return (2*t**3-3*t**2+1)*a+(-2*t**3+3*t**2)*b+(t**3-2*t**2+t)*h*s0+(t**3-t**2)*h*s1+coef*t**2*(1-t)**2
 b1=interp(t,a,b,(b-a)/.065,0)
 b2=interp(u,b,c,0,(c-b)/.065)
 return np.where(z<=1.015,b1,b2)/A
# transform only interior, exact identities at boundary/center ring.
def transform(arr,mode,coef=0):
 r=arr.copy(); h=r[:,2]; sel=(h>.95+1e-9)&(h<1.08-1e-9)&(abs(h-1.015)>1e-9)
 hh=h[sel]; fx=desired(hh)/widths(hh)
 # A area preserving anisotropic; B includes W132 area-profile candidate
 ratio=area_shape(hh) if mode=='B' else np.ones(len(hh))
 t=np.where(hh<1.015,(hh-.95)/.065,(hh-1.015)/.065)
 bubble=16*t*t*(1-t)**2
 fy=ratio/fx*(1+coef*bubble)
 r[sel,0]*=fx; r[sel,1]*=fy
 return r
def moments(x,f):
 tri=x[f];vs=np.einsum('ni,ni->n',tri[:,0],np.cross(tri[:,1],tri[:,2]))/6
 s=tri.sum(1); V=vs.sum(); M=(vs[:,None]*s).sum(0)/4
 Q=np.einsum('n,ni,nj->ij',vs,s,s)/20+np.einsum('n,nki,nkj->ij',vs,tri,tri)/20
 if V<0:return -V,-M,-Q
 return V,M,Q
oldV=moments(v,f)[0]
# Exact matching outer vertices to exterior and otherwise preserve exterior.
ext=src['exterior_v']; from scipy.spatial import cKDTree
dist,idx=cKDTree(v).query(ext)
match=dist<1e-10
interior=match&(ext[:,2]>.95+1e-9)&(ext[:,2]<1.08-1e-9)&(abs(ext[:,2]-1.015)>1e-9)
rows=[];summ={}
for m in ['A','B']:
 def err(c):return moments(transform(v,m,c),f)[0]-oldV
 c=brentq(err,-.2,.2,xtol=1e-14)
 mod=transform(v,m,c)
 e=ext.copy();e[interior]=mod[idx[interior]]
 # Store delta only, exact source faces/unchanged data come from original source on reload.
 np.savez_compressed(P/f'candidate-{m}.npz',pelvis_3_v=mod,exterior_changed_indices=np.where(interior)[0],exterior_changed_v=e[interior],source_blob='b7f83d963cb90ff61ca138aeb1dbe87e2099552d')
 # Per-tissue old/new and total mass and COM/Inertia from original partitions.
 def allmom(candidate):
  V=mass=0.;M=np.zeros(3);Q=np.zeros((3,3)); vols={}
  for part in src['parts']:
   prev=(0.,np.zeros(3),np.zeros((3,3)))
   for j,rho in enumerate([1500,1000,1040,920]):
    vv=candidate if part=='pelvis' and j==3 else src[f'{part}_{j}_v']
    mm=moments(vv,np.vstack([src[f'{part}_{j}_f'],src[f'{part}_{j}_cap']]))
    d,mo,sec=[a-b for a,b in zip(mm,prev)];V+=d;mass+=rho*d;M+=rho*mo;Q+=rho*sec;vols[f'{part}:{j}']=float(d);prev=mm
  center=M/mass;C=Q-mass*np.outer(center,center);I=np.trace(C)*np.eye(3)-C
  return dict(mass_kg=mass,volume_L=V*1000,com_mm=(center*1000).tolist(),inertia_kg_m2=I.tolist(),volume_by_partition_m3=vols)
 old=allmom(v);new=allmom(mod)
 closed_edges=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1)
 _,counts=np.unique(closed_edges,axis=0,return_counts=True)
 fixed=np.any(np.isclose(v[:,2,None],anchor[None,:],atol=1e-9,rtol=0),axis=1)
 def profile(q,h):
  lo,hi=np.min(q[src['pelvis_3_f']][:,:,2],1),np.max(q[src['pelvis_3_f']][:,:,2],1)
  tri=q[src['pelvis_3_f']][(lo<h)&(hi>h)]
  points=[]
  for a,b in [(0,1),(1,2),(2,0)]:
   x=tri[:,a];y=tri[:,b];active=(x[:,2]<h)!=(y[:,2]<h);x=x[active];y=y[active];p=x+(y-x)*((h-x[:,2])/(y[:,2]-x[:,2]))[:,None];points.extend(p)
  return np.ptp(np.array(points)[:,:2],axis=0)*1000
 for h in np.arange(950.5,1080,1):
  o=profile(v,h/1000);n=profile(mod,h/1000);rows.append(dict(candidate=m,z_mm=h,old_width_mm=o[0],old_depth_mm=o[1],width_mm=n[0],depth_mm=n[1]))
 rr=[x for x in rows if x['candidate']==m and x['z_mm']<1015]
 summ[m]=dict(coef=c,outer_vol_error_mL=err(c)*1e6,unchanged_anchor=np.array_equal(v[fixed],mod[fixed]),closed_edge_count_non2=int(np.count_nonzero(counts!=2)),nonpositive_partition_count=sum(x<=0 for x in new['volume_by_partition_m3'].values()),old=old,new=new,changed_exterior_vertices=int(interior.sum()),max_vertex_displacement_mm=float(np.linalg.norm(mod-v,axis=1).max()*1000),lower_width_range_mm=float(np.ptp([x['width_mm'] for x in rr])),original_width_range_mm=float(np.ptp([x['old_width_mm'] for x in rr])))
 if abs(err(c))>1e-10 or not np.array_equal(v[fixed],mod[fixed]):raise ValueError('volume or anchor')
with open(P/'profiles.csv','w') as out:
 writer=csv.DictWriter(out,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
(P/'results.json').write_text(json.dumps(dict(scope='local_copy_diagnostic_not_production',source_sha256=hashlib.sha256(S.read_bytes()).hexdigest(),results=summ),indent=2)+'\n')
print({m:{k:v for k,v in s.items() if k not in ('old','new')} for m,s in summ.items()})
