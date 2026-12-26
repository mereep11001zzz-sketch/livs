import json,csv,numpy as np,pathlib
P=pathlib.Path(__file__).resolve().parent
# same read-only original definitions through construction of base mesh and moment routine; do not regenerate A/B
exec((P.parent/'w133-mesh/build.py').read_text().split("rows=[];summ={}")[0])
d=np.load(P/'candidate-E.npz');q=d['pelvis_3_v']
def allmom(candidate):
 V=mass=0.;M=np.zeros(3);Q=np.zeros((3,3));vols={}
 for part in src['parts']:
  prev=(0.,np.zeros(3),np.zeros((3,3)))
  for j,rho in enumerate([1500,1000,1040,920]):
   vv=candidate if part=='pelvis' and j==3 else src[f'{part}_{j}_v']
   mm=moments(vv,np.vstack([src[f'{part}_{j}_f'],src[f'{part}_{j}_cap']]))
   dv,mo,sec=[a-b for a,b in zip(mm,prev)];V+=dv;mass+=rho*dv;M+=rho*mo;Q+=rho*sec;vols[f'{part}:{j}']=float(dv);prev=mm
 center=M/mass;C=Q-mass*np.outer(center,center);I=np.trace(C)*np.eye(3)-C
 return dict(mass_kg=mass,volume_L=V*1000,com_mm=(center*1000).tolist(),inertia_kg_m2=I.tolist(),volume_by_partition_m3=vols)
def profile(q,h):
 tri=q[src['pelvis_3_f']];z=tri[:,:,2];tri=tri[(z.min(1)<h)&(z.max(1)>h)];points=[]
 for a,b in [(0,1),(1,2),(2,0)]:
  x=tri[:,a];y=tri[:,b];active=(x[:,2]<h)!=(y[:,2]<h);x=x[active];y=y[active];p=x+(y-x)*((h-x[:,2])/(y[:,2]-x[:,2]))[:,None];points.extend(p)
 return np.ptp(np.array(points)[:,:2],axis=0)*1000
rows=[]
for h in np.arange(950.5,1080,1):
 o=profile(v,h/1000);n=profile(q,h/1000);rows.append(dict(candidate='E',z_mm=h,old_width_mm=o[0],old_depth_mm=o[1],width_mm=n[0],depth_mm=n[1]))
with open(P/'E-profiles.csv','w') as file:
 w=csv.DictWriter(file,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
fixed=np.any(np.isclose(v[:,2,None],anchor[None,:],atol=1e-9,rtol=0),axis=1)
old=allmom(v);new=allmom(q)
edges=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1);_,counts=np.unique(edges,axis=0,return_counts=True)
out=dict(unchanged_anchor=np.array_equal(v[fixed],q[fixed]),old=old,new=new,outer_vol_error_mL=(moments(q,f)[0]-moments(v,f)[0])*1e6,closed_edge_count_non2=int(np.count_nonzero(counts!=2)),nonpositive_partition_count=sum(x<=0 for x in new['volume_by_partition_m3'].values()),lower_width_range_mm=float(np.ptp([r['width_mm'] for r in rows if r['z_mm']<1015])),max_vertex_displacement_mm=float(np.linalg.norm(q-v,axis=1).max()*1000))
(P/'E-results.json').write_text(json.dumps(out,indent=2)+'\n');print({k:v for k,v in out.items() if k not in ('old','new')})
