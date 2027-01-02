from pathlib import Path
import numpy as np,csv,json,hashlib,os,sys
from scipy.integrate import quad
D=Path(os.environ.get('R19_OUTPUT',Path(__file__).resolve().parent));D.mkdir(exist_ok=True,parents=True)
R=Path(__file__).resolve().parents[2];P=R/'parallel-r18/supply'
# Frozen R18/R17 source imported only, no writes or pycache.
sys.path.insert(0,str(P));import model as prev
K=np.sqrt(2*9.81)*(2/3)**1.5
def J(p):return json.loads(p.read_text())
def H(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(n,x):(D/n).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def write(n,rows):
 with (D/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
def lock():
 names=['TRACK-SUMMARY.json','PARTITION-CANDIDATES.json','PARTITION-AUDIT.json','PARTITION-SERVICE-ENVELOPE.tsv','ROBUST-NEGATIVES.json','SOURCE-TO-SUPPLY.json','SOURCE-DENIAL-CONTROLS.json','model.py','routing.py','discrete.py','TRACK-MANIFEST.json']
 md={x['path']:x['sha256'] for x in J(P/'TRACK-MANIFEST.json')['files']};r=[]
 for n in names:
  f=P/n;h=H(f)
  if n!='TRACK-MANIFEST.json':assert h==md[n]
  r.append(dict(path=str(f.relative_to(R)),sha256=h,bytes=f.stat().st_size))
 dump('source-lock.json',r)
def fixtures():return prev.fixtures()
def physical_faces(name,z):
 # exact original D4 physical grid geometry; one known synthetic profile per face, width 1m.
 # Deliberately hidden lip on central saddle and discharge boundary of drain_split.
 out=[]
 ny,nx=z.shape
 for y in range(ny):
  for x in range(nx):
   i=y*nx+x
   for dy,dx in ((0,1),(1,0)):
    yy,xx=y+dy,x+dx
    if yy>=ny or xx>=nx:continue
    j=yy*nx+xx;base=float(max(z[y,x],z[yy,xx]));amp=0.
    if name in ('two_basin_flat_sill','drain_split') and dx and y in (1,2,3) and x in (2,3):amp=.6
    if name=='three_basin_saddles' and dx and y in (1,2,3) and x in (2,5):amp=.4
    out.append(dict(face_id=f'{i}:{j}',a=i,b=j,base_m=base,amplitude_m=amp,width_m=1.,external=False))
  i=y*nx+nx-1;base=float(z[y,-1]);amp=.35 if name=='drain_split' and y in (1,2,3) else 0.
  out.append(dict(face_id=f'{i}:outside',a=i,b=-1,base_m=base,amplitude_m=amp,width_m=1.,external=True))
 return out
def profile(face,t,kind='truth'):
 a=face['amplitude_m'];z=face['base_m'];t=np.asarray(t)
 return z+(a*np.sin(2*np.pi*t)**2 if kind!='plain' else 0*t)
def samples(face,n):
 u=np.linspace(0,1,n+1);return u,profile(face,u)
def interval(face,n,sub=16):
 # Known synthetic gradient bound 2π*amplitude, actual physical bound NOT available.
 t,v=samples(face,n);m=(np.arange(n*sub)+.5)/(n*sub);d=1/(2*n*sub);G=2*np.pi*face['amplitude_m']
 # Lipschitz bound across each subinterval. Include its half-width (valid for entire interval).
 lower=np.max(v[:,None]-G*(abs(t[:,None]-m)+d),axis=0);upper=np.min(v[:,None]+G*(abs(t[:,None]-m)+d),axis=0)
 # profile known synthetic lower >=base by construction; not known generally.
 lower=np.maximum(lower,face['base_m'])
 assert np.all(lower<=upper+1e-12)
 return m,lower,upper
def quadrature(face,mode,n=4,ref=64):
 # Every face measure is normalized: constant width1 or partition of width1.
 if face['amplitude_m']==0:return np.array([face['base_m']]),np.array([face['width_m']])
 if mode=='truth':
  u=(np.arange(ref)+.5)/ref;return profile(face,u),np.full(ref,face['width_m']/ref)
 if mode=='plain':return np.array([face['base_m']]),np.array([face['width_m']])
 if mode=='linear':
  t,v=samples(face,n);u=(np.arange(n*8)+.5)/(n*8);return np.interp(u,t,v),np.full(len(u),face['width_m']/len(u))
 if mode in ('lower','upper'):
  u,lo,hi=interval(face,n,8);return (lo if mode=='lower' else hi),np.full(len(u),face['width_m']/len(u))
 raise ValueError(mode)
def flow(ha,hb,z,w):
 return float(K*np.sum(w*np.maximum(ha-np.maximum(hb,z),0.)**1.5))
def exact_flow(face,ha,hb):
 if ha<=hb:return 0.
 # independent continuous integral over [0,1]; resolve cusp breakpoints.
 a=face['amplitude_m'];z=face['base_m'];pts=[.25,.5,.75]
 if a>0:
  for h in (ha,hb):
   if z<h<z+a:
    p=np.arcsin(np.sqrt((h-z)/a))/(2*np.pi);pts.extend([p,.5-p,.5+p,1-p])
 return K*face['width_m']*quad(lambda t:max(ha-max(hb,float(profile(face,t))),0.)**1.5,0,1,epsabs=1e-10,epsrel=1e-10,points=sorted(set(pts)))[0]
if __name__=='__main__':
 lock();rows=[];audit=[];obs=[];same=[]
 for name,z in fixtures().items():
  fs=physical_faces(name,z)
  for f in fs:
   audit.append(dict(case=name,**f,actual_qualified=False))
   if f['amplitude_m']==0:continue
   for n in (2,4,8,16):
    t,zz=samples(f,n);u,lo,hi=interval(f,n);G=2*np.pi*f['amplitude_m']
    for k,(x,h) in enumerate(zip(t,zz)):obs.append(dict(case=name,face_id=f['face_id'],segments=n,index=k,t=x,elevation_m=h,synthetic_known=True,actual_measurement=False))
    # Independent dense sample coverage and anchor-preserving non-identifiability at n=2.
    for i,tt in enumerate(u):
     d=1/(2*len(u));rr=profile(f,np.linspace(tt-d,tt+d,17));assert rr.min()>=lo[i]-1e-12 and rr.max()<=hi[i]+1e-12
    for ha0,hb0 in ((-.01,-.05),(.01,-.05),(.2,.05),(.4,.1),(.8,.4),(1.5,.8)):
     ha=f['base_m']+ha0;hb=f['base_m']+hb0;ref=exact_flow(f,ha,hb)
     lower=flow(ha,hb,hi,np.full(len(hi),1/len(hi)));upper=flow(ha,hb,lo,np.full(len(lo),1/len(lo)))
     zz1,w=quadrature(f,'linear',n);pred=flow(ha,hb,zz1,w)
     assert lower-1e-9<=ref<=upper+1e-9
     rows.append(dict(case=name,face_id=f['face_id'],segments=n,upstream_m=ha,downstream_m=hb,reference_q_m3_s=ref,interpolated_q_m3_s=pred,lower_q_m3_s=lower,upper_q_m3_s=upper,reference_covered=True,absolute_interpolation_error=abs(pred-ref),known_synthetic_bound=G,actual_gradient_bound_known=False,actual_qualified=False))
    if n==2:
     assert np.array_equal(zz,profile(f,t,'plain'))
     ha=f['base_m']+.1;hb=f['base_m']-.1
     same.append(dict(case=name,face_id=f['face_id'],same_three_observations=True,plain_flow_m3_s=exact_flow({**f,'amplitude_m':0},ha,hb),hidden_lip_flow_m3_s=exact_flow(f,ha,hb),actual_qualified=False))
 write('PHYSICAL-FACE-REGISTRY.tsv',audit);write('SYNTHETIC-FACE-OBSERVATIONS.tsv',obs);write('FACE-FLOW-BOUNDS.tsv',rows);write('SAME-ANCHOR-FACE-NEGATIVE.tsv',same)
