"""Exterior seam and area checks; measure not formal visual acceptance."""
import numpy as np,pathlib,json,csv
P=pathlib.Path(__file__).resolve().parent
s=np.load(P.parent/'w132-body/parallel/field-local.npz')
ef=s['exterior_f'];ev=s['exterior_v'];f=s['pelvis_3_f'];v=s['pelvis_3_v']
e=np.vstack([ef[:,[0,1]],ef[:,[1,2]],ef[:,[2,0]]]);sid=np.tile(np.arange(len(ef)),3);e=np.sort(e,axis=1);ord=np.lexsort((e[:,1],e[:,0]));e=e[ord];sid=sid[ord]
same=(e[1:]==e[:-1]).all(1);ii=np.where(same)[0];pr=np.column_stack([sid[ii],sid[ii+1]]);edges=e[ii]
def seams(a):
 t=a[ef];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);n/=np.linalg.norm(n,axis=1)[:,None]
 angle=np.degrees(np.arccos(np.clip((n[pr[:,0]]*n[pr[:,1]]).sum(1),-1,1)))
 out={}
 for h in [.95,1.015,1.08]:
  mask=np.isclose(ev[edges][:,:,2],h,atol=1e-9,rtol=0).all(1)
  out[str(h)]={'edge_count':int(mask.sum()),'max_deg':float(angle[mask].max()),'p95_deg':float(np.percentile(angle[mask],95))}
 return out
def section(x,h):
 tri=x[f];zz=tri[:,:,2];select=(zz.min(1)<h)&(zz.max(1)>h);tri=tri[select];zz=zz[select]
 normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);ep=np.zeros((len(tri),2,2));cnt=np.zeros(len(tri),int)
 for a,b in [(0,1),(1,2),(2,0)]:
  sel=np.where((zz[:,a]<h)!=(zz[:,b]<h))[0];t=(h-zz[sel,a])/(zz[sel,b]-zz[sel,a])
  ep[sel,cnt[sel]]=tri[sel,a,:2]+t[:,None]*(tri[sel,b,:2]-tri[sel,a,:2]);cnt[sel]+=1
 assert (cnt==2).all()
 a,b=ep[:,0],ep[:,1];flip=((b-a)*np.column_stack([-normal[:,1],normal[:,0]])).sum(1)<0;c=a[:,0]*b[:,1]-a[:,1]*b[:,0]
 return abs(np.where(flip,-c,c).sum()/2)
out={};rows=[]
for m in ['M','A','B','C']:
 e=ev.copy();x=v
 if m!='M':
  d=np.load(P/f'candidate-{m}.npz');e[d['exterior_changed_indices']]=d['exterior_changed_v'];x=d['pelvis_3_v']
 h=np.arange(.9505,1.080,.001);a=np.array([section(x,i) for i in h])
 ref=np.interp(h,[.95,1.015,1.08],[.044,.08799785610153493,.050])
 err=abs(a-ref)/ref
 out[m]={'seam_angles':seams(e),'max_relative_linear_area_error_pct_sampled':float(max(err)*100),'max_relative_linear_area_error_z_mm':float(h[err.argmax()]*1000),'slope_jump_center_sampled_m2_per_m':float(abs((a[65]-a[64])-(a[64]-a[63]))/.001)}
 for zz,aa,rr in zip(h,a,ref):rows.append((m,zz*1000,aa,rr))
with open(P/'area-profiles.csv','w') as f:
 w=csv.writer(f);w.writerow(['candidate','height_mm','area_m2','original_linear_reference_m2']);w.writerows(rows)
(P/'seam-results.json').write_text(json.dumps(out,indent=2)+'\n');print(out)
