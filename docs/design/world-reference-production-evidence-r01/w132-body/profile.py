"""W132 read-only G2a failed NPZ cross-sections; synthetic scalar profile, not a mesh generator."""
import numpy as np, hashlib, json, csv, pathlib, subprocess, os
from scipy.interpolate import CubicHermiteSpline
P=pathlib.Path(__file__).resolve().parent
S=P/'parallel'
REF='016a599d8882dd12ab385d0799194a40fc4fdd41'
PRE='docs/design/livs-skill-architecture-r01/g2a-r01/'
FILES={'direct.npz':('stage1/direct/geometry.npz','22f15f6b39bfce1360879464feedd39310a9d4f5'),
'field-local.npz':('stage1/field-local/geometry.npz','b7f83d963cb90ff61ca138aeb1dbe87e2099552d'),
'diagnosis.json':('stage1/diagnosis.json','b80ce942041c10dc79d673eb7e36bd3d392463b2')}
for f,(path,sha) in FILES.items():
 if not (S/f).exists():
  S.mkdir(exist_ok=True); repo=os.environ.get('LIVS_REPO',str(P.parent/'livs-geo-cache'))
  with open(S/f,'wb') as out: subprocess.run(['git','-C',repo,'show',REF+':'+PRE+path],stdout=out,check=True)
def gitsha(x):return hashlib.sha1(b'blob '+str(len(x)).encode()+b'\x00'+x).hexdigest()
for f,(_,sha) in FILES.items():
 assert gitsha((S/f).read_bytes())==sha
def meshprep(n,part):
 v=n[part+'_3_v'];f=n[part+'_3_f'];t=v[f]
 z=t[:,:,2]
 normal=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
 return t,z,z.min(1),z.max(1),normal
def cross_section(prepared,h):
 allpts=[]; area=0.; perim=0.
 for t,z,lo,hi,normal in prepared:
  idx=(lo<h)&(hi>h)
  tt=t[idx];zz=z[idx];nn=normal[idx]
  if not len(tt):continue
  endpoints=np.zeros((len(tt),2,2)); cnt=np.zeros(len(tt),int); ii=np.arange(len(tt))
  for a,b in ((0,1),(1,2),(2,0)):
   active=(zz[:,a]<h)!=(zz[:,b]<h);sel=ii[active]
   d=(h-zz[sel,a])/(zz[sel,b]-zz[sel,a])
   xy=tt[sel,a,:2]+d[:,None]*(tt[sel,b,:2]-tt[sel,a,:2])
   endpoints[sel,cnt[sel]]=xy;cnt[sel]+=1
  assert np.all(cnt==2)
  a,b=endpoints[:,0],endpoints[:,1]
  # tangent = +Z cross face normal, outward closed orientation
  direction=np.column_stack((-nn[:,1],nn[:,0]))
  flip=np.sum((b-a)*direction,axis=1)<0
  cross=a[:,0]*b[:,1]-a[:,1]*b[:,0]
  area+=np.where(flip,-cross,cross).sum()/2
  perim+=np.linalg.norm(b-a,axis=1).sum()
  allpts.append(endpoints.reshape(-1,2))
 p=np.vstack(allpts)
 return (float(np.ptp(p[:,0])*1000),float(np.ptp(p[:,1])*1000),float(p[:,0].max()*1000),float(p[:,0].min()*1000),abs(float(area)),float(perim))
di=json.load(open(S/'diagnosis.json'))
modes={'K':'direct.npz','M':'field-local.npz'}
rows=[]; checks=[]; metrics={}
def check(name,ok):checks.append({'id':name,'passed':bool(ok)});assert ok,name
for label,file in modes.items():
 n=np.load(S/file)
 prepared=[meshprep(n,p) for p in ['pelvis','thigh.R','thigh.L','waist']]
 for h in np.arange(850.5,1110,1):
  w,d,xmax,xmin,a,p=cross_section(prepared,h/1000+1e-10)
  rows.append(dict(candidate=label,height_mm=h,width_mm=w,depth_mm=d,right_extent_mm=xmax,left_extent_mm=xmin,area_m2=a,perimeter_m=p))
 # reproduce old sampled area and width against prior same Z except exact midpoint use +- few nanometers
 maxw=maxa=0.
 for old in di['records'][label]['measured_pelvis']:
  h=old['z_m']+1e-10
  w,d,*_,a,p=cross_section(prepared,h)
  maxw=max(maxw,abs(w-old['width_depth_mm'][0]))
  maxa=max(maxa,abs(a-old['area_m2']))
 check(label+' independently reproduced width <0.005mm',maxw<.005)
 check(label+' independently reproduced area <1e-7 m2',maxa<1e-7)
 rr=[r for r in rows if r['candidate']==label and 950<r['height_mm']<1015]
 mi=min(rr,key=lambda r:r['width_mm']); high=max(rr,key=lambda r:r['width_mm'])
 metrics[label]={'max_width_replay_error_mm':maxw,'max_area_replay_error_m2':maxa,
                 'within_pelvis_lower_half_min_width_mm':mi['width_mm'],'min_z_mm':mi['height_mm'],
                 'within_pelvis_lower_half_max_width_mm':high['width_mm'],'max_z_mm':high['height_mm'],
                 'max_minus_min_mm':high['width_mm']-mi['width_mm']}
# 15 nonpelvis parts exact and all array metadata retain fixed source
k=np.load(S/modes['K']);m=np.load(S/modes['M'])
keys=[s for s in k.files if s.split('_')[0] in set(k['parts'])-{'pelvis'}]
check('all nonpelvis arrays equal',all(np.array_equal(k[s],m[s]) for s in keys))
check('400 nonpelvis arrays',len(keys)==400)
# matched scalar diagnostic preserving boundary, area peak, per-half integral. Not a mesh.
z=np.array([.95,1.015,1.08]); y=np.array(di['records']['K']['pelvis_area_reference_m2'])
h=z[1]-z[0]; d=np.diff(y)/h
t=np.linspace(0,1,1001)
def alt(a,b,s0,s1):
 # Hermite endpoint derivatives physical units; bubble coefficient derived from exact integral
 coef=-30*(h*(s0-s1)/12)
 return (2*t**3-3*t**2+1)*a+(-2*t**3+3*t**2)*b+(t**3-2*t**2+t)*h*s0+(t**3-t**2)*h*s1+coef*t**2*(1-t)**2
aa,bb=alt(y[0],y[1],d[0],0),alt(y[1],y[2],0,d[1])
check('scalar endpoints and fixed middle preserved',np.allclose([aa[0],aa[-1],bb[0],bb[-1]],[y[0],y[1],y[1],y[2]],atol=1e-14))
check('scalar profile stays positive',min(aa.min(),bb.min())>0)
trap=lambda a: float(np.trapezoid(a,t)*h)
lefttarget=h*(y[0]+y[1])/2;righttarget=h*(y[1]+y[2])/2
check('perhalf scalar area integrals within 0.1mL',abs(trap(aa)-lefttarget)<1e-7 and abs(trap(bb)-righttarget)<1e-7)
# central slope jump measured by finite difference
ds=(aa[-1]-aa[-2])/(h/1000); dt=(bb[1]-bb[0])/(h/1000)
check('candidate reduces central slope jump',abs(dt-ds)<abs(d[1]-d[0])/10)
check('original broken slope fails synthetic continuity condition',abs(d[1]-d[0])>0.1)
# An unconstrained curve may preserve anchors yet fail volume: use ordinary cubic
wrong=CubicHermiteSpline(z,y,[d[0],0,d[1]])
err=float(wrong.integrate(z[0],z[2]))-lefttarget-righttarget
check('uncompensated smoothing volume drift detectable',abs(err)>1e-7)
# Tradeoff: preserving exact maximum + piecewise linear integral may require overshoot; expose.
with open(P/'cross-sections.csv','w',newline='') as out:
 writer=csv.DictWriter(out,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
with open(P/'scalar-comparison.csv','w',newline='') as out:
 writer=csv.writer(out);writer.writerow(['height_m','piecewise_linear_m2','scalar_candidate_m2'])
 for zz,av in zip(np.r_[z[0]+h*t,z[1]+h*t[1:]],np.r_[aa,bb[1:]]):
  writer.writerow([zz,np.interp(zz,z,y),av])
# Independent volume / mass moments using signed origin tetrahedra, not prior metrology code.
def moments(n,part,i):
 tri=n[f'{part}_{i}_v'][np.vstack((n[f'{part}_{i}_f'],n[f'{part}_{i}_cap']))]
 v=np.einsum('ni,ni->n',tri[:,0],np.cross(tri[:,1],tri[:,2]))/6
 summed=tri.sum(axis=1)
 vol=v.sum()
 mo=(v[:,None]*summed).sum(0)/4
 sec=np.einsum('n,ni,nj->ij',v,summed,summed)/20+np.einsum('n,nki,nkj->ij',v,tri,tri)/20
 if vol<0:vol=-vol;mo=-mo;sec=-sec
 return vol,mo,sec
mass_metrics={}
for label,file in modes.items():
 n=np.load(S/file); V=mass=0.; M=np.zeros(3);Q=np.zeros((3,3)); layer_rows=[]
 for part in n['parts']:
  shellprev=(0.,np.zeros(3),np.zeros((3,3)))
  for i,(layer,density) in enumerate(zip(['bone','other','muscle','fat'],[1500,1000,1040,920])):
   shell=moments(n,part,i)
   vol,mo,sec=[a-b for a,b in zip(shell,shellprev)]
   check(label+' '+part+' '+layer+' positive differential volume',vol>0)
   V+=vol; mass+=density*vol; M+=density*mo; Q+=density*sec
   layer_rows.append((label,part,layer,float(vol),float(density*vol)))
   shellprev=shell
 center=M/mass; C=Q-mass*np.outer(center,center); inert=np.trace(C)*np.eye(3)-C
 old=di['records'][label]['actual']
 print(label,mass,old['mass_kg'],V,old['volume_m3'],center,old['com_m'])
 check(label+' mass agrees <1e-9 kg',abs(mass-old['mass_kg'])<1e-9)
 check(label+' volume agrees <1e-12 m3',abs(V-old['volume_m3'])<1e-12)
 check(label+' center agrees <1e-9 m',np.max(np.abs(center-old['com_m']))<1e-9)
 check(label+' inertia agrees <1e-8 kg m2',np.max(np.abs(inert-old['inertia_kg_m2']))<1e-8)
 mass_metrics[label]={'mass_kg':float(mass),'volume_L':float(V*1000),'center_mm':(center*1000).tolist(),'inertia_kg_m2':inert.tolist()}
report={'scope':'diagnostic_only_no_human_model_no_adoption','checks':checks,'metrics':metrics,'mass_moment_replay':mass_metrics,'matched_nonpelvis_arrays':len(keys),
 'scalar':{'anchor_z_m':z.tolist(),'anchor_area_m2':y.tolist(),'original_slope_jump_m2_per_m':abs(d[1]-d[0]),
 'candidate_finite_difference_slope_jump_m2_per_m':abs(dt-ds),'integral_target_m3':lefttarget+righttarget,
 'integral_candidate_m3':trap(aa)+trap(bb),'uncompensated_drift_mL':err*1e6,
 'candidate_max_area_m2':float(max(aa.max(),bb.max())),'reference_max_area_m2':float(y.max()),
 'overshoot_m2':float(max(aa.max(),bb.max())-y.max())}}
(P/'results.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
