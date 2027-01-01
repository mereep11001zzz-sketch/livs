import json,math,numpy as np
from moving_column import *
from ice_model import Ice,speed
def fresh(B=48,levels=1):
 b=edges(B);return np.zeros((2,levels,len(b),4)),np.zeros((2,levels,8)),b,np.zeros(17)
def total(X,ov):return X.sum((0,1,2))+ov[:,:,:4].sum((0,1))+ov[:,:,4:].sum((0,1))
def run():
 rows=[]
 # R13 manufactured boundary controls in actual R14 moving interval growth operator.
 for B in (32,48,64,96):
  for f,delta in ((.99,.005),(.99,.015),(.99,0),(.9,.05),(.5,.01)):
   X,ov,b,L=fresh(B);add(X[1,0],ov[1,0],1.,f*MAX,0,0,b,L[1:2])
   D=np.ones(X.shape[:3]);a=grow(X,ov,b,D,1,True,np.array([delta*MAX]),L)
   exp=(f+delta) if f+delta>1 else 0.;res=total(X,ov)
   rows.append(dict(kind='edge',B=B,f=f,delta=delta,overflow=ov[:,:,1].sum()/MAX,expected_overflow=exp,mass_error=abs(res[1]/MAX-f-delta),count_error=abs(res[0]-1),overflow_error=abs(ov[:,:,1].sum()/MAX-exp),transfer_error=abs(a[0]/MAX-delta)))
 # Multiple growth histories: vapor adds dry mass; proportional sublimation removes rime & volume.
 for k in range(3):
  X,ov,b,L=fresh();m=1e-8;r=.3*m;vol=r/np.array([100.,300.,600.])[k];n=1e4
  add(X[1,0],ov[1,0],n,m,r,vol,b,L[1:2]);D=np.ones(X.shape[:3])
  ini=total(X,ov);a=grow(X,ov,b,D,1,True,np.array([.25*m*n]),L);mid=total(X,ov)
  a=grow(X,ov,b,D,1,True,np.array([-.5*mid[1]]),L);end=total(X,ov)
  rows.append(dict(kind='vapor_state',input_density=r/vol,initial=ini.tolist(),grown=mid.tolist(),after=end.tolist(),mass_error=abs(end[1]-.5*mid[1])/ini[1],rime_error=abs(end[2]-.5*r*n)/ini[2],volume_error=abs(end[3]-.5*vol*n)/ini[3],dry_growth_rime_error=abs(mid[2]-ini[2])/ini[2]))
 # Rime growth: one liquid/ice pair per volume. isolate cross collision mode.
 for T,dl,vi in [(253.15,10e-6,.5),(263.15,20e-6,2.),(271.15,30e-6,3.)]:
  X,ov,b,L=fresh();ml=math.pi/6*1000*dl**3;mi=1e-8;nl=1e4;ni=1000.;D=np.zeros(X.shape[:3]);V=D.copy()
  add(X[0,0],ov[0,0],nl,ml,0.,0.,b,L[1:2]);add(X[1,0],ov[1,0],ni,mi,2e-9,1e-11,b,L[1:2])
  il=np.flatnonzero(X[0,0,:,0])[0];ii=np.flatnonzero(X[1,0,:,0])[0];D[0,0,il]=dl;D[1,0,ii]=.001;V[1,0,ii]=vi;dt=.01;dz=10.
  before=total(X,ov);w=group(X,ov,np.array([.01]));md=np.array([12.])
  E=np.pi/4*(dl+.001)**2*vi*.5*nl*ni*dt/dz;assert E<.2*min(nl,ni)
  collisions(X,ov,b,D,V,np.array([T]),md,w,dt,dz,1,L,2)
  after=total(X,ov);rho=drop_density(T,dl,vi);r=E*ml;vv=r/rho
  rows.append(dict(kind='riming_pair',T=T,mass_error=abs(after[1]-before[1])/before[1],count_error=abs(after[0]-(before[0]-E))/before[0],rime_error=abs(after[2]-before[2]-r)/max(before[2],r),volume_error=abs(after[3]-before[3]-vv)/max(before[3],vv),density=rho,latent_J=r*LF))
 # Simple falling slab in two cells, one cohort at known 25% kinematic transfer.
 for q in (0,1):
  for B in (32,48,64):
   X,ov,b,L=fresh(B,2);m=1e-8;n=1000.;r=.2*m if q else 0.;vol=r/300
   add(X[q,1],ov[q,1],n,m,r,vol,b,L[1:2]);V=np.zeros(X.shape[:3]);V[q,1,:]=2.;z=np.array([5.,15.]);T=np.array([265.,265.]);md=np.array([10.,10.]);v=np.array([0.,0.]);w=group(X,ov,v);H=ent(md,w,T);ini=W=total(X,ov);E=(H+G*z*w.sum(0)).sum()
   ground=np.zeros((2,4));eg=fallout(X,V,H,T,z,10.,1.25,ground)
   expected=.25*ini;out=X[q,0].sum(0);w=group(X,ov,v)
   rows.append(dict(kind='fallout',B=B,phase=q,mass_error=abs(total(X,ov)[1]+ground[:,1].sum()-W[1])/W[1],energy_error=abs((H+G*z*w.sum(0)).sum()+eg-E)/abs(E),transport_error=float(np.max(np.abs(out-expected)/np.maximum(expected,1e-30))),rime_error=abs(total(X,ov)[2]-ini[2])/max(ini[2],1e-30)))
 # Frozen / melt event phase transfers all rime/tracer proportionally when ice melts.
 for T,q in [(230.,0),(276.,1)]:
  X,ov,b,L=fresh();n=1000.;m=1e-8;mr=.4*m if q else 0.;vr=mr/300
  add(X[q,0],ov[q,0],n,m,mr,vr,b,L[1:2]);md=np.array([1.]);v=np.array([.002]);w=group(X,ov,v);H=ent(md,w,np.array([T]));before=total(X,ov)
  phase(X,ov,b,np.array([T]),md,w,2.5,L);after=total(X,ov);w2=group(X,ov,v);T2=temp(md,w2,H)
  rows.append(dict(kind='phase',T=T,T_after=float(T2[0]),mass_error=abs(after[1]-before[1])/before[1],count_error=abs(after[0]-before[0])/before[0],energy_error=float(abs(ent(md,w2,T2)[0]-H[0])/H[0]),rime_error=abs(after[2]-before[2]+L[8])/max(before[2],1e-30),volume_error=abs(after[3]-before[3]+L[9])/max(before[3],1e-30)))
 # Match R13 dry/rimed geometry independently against prior Python state implementation.
 for h in ('column_8elements','plate_10elements','solid_column','droxtal'):
  tm,td,ta=table(h)
  for D0 in (100e-6,300e-6,1e-3,3e-3):
   m0,a0=__import__('ice_model').habit_geometry(h,D0)
   for ratio in (0.,.3,1.):
    rr=ratio*m0;vv=rr/350;g=Ice(m0,rr,vv,h).geometry();vref=speed(m0+rr,g['D'],g['A'],263.15,80000)
    d,v,a,uns=geo(1.,m0+rr,rr,vv,1,263.15,80000,80000/(287.05*263.15),1,tm,td,ta)
    rows.append(dict(kind='geometry',habit=h,D0=D0,ratio=ratio,diameter_error=abs(d/g['D']-1),area_error=abs(a/g['A']-1),velocity_error=abs(v/vref-1),unsupported=bool(uns)))
 # Same-bin merge: actual add preserves first moments; second moment of mass
 # is not closed. Worst constructed near-edge mixture, equal and unequal numbers.
 for B in (32,48,64,96):
  X,ov,b,L=fresh(B);worst=0.;sample=None
  for j in range(1,len(b)):
   for n1,n2 in ((1.,1.),(1.,3.),(3.,1.)):
    m1=b[j-1]*(1+1e-9);m2=b[j]*(1-1e-9);X[:]=0
    add(X[1,0],ov[1,0],n1,m1,0,0,b,L[1:2]);add(X[1,0],ov[1,0],n2,m2,0,0,b,L[1:2])
    prop=X[1,0];mask=prop[:,0]>0
    exact=n1*m1*m1+n2*m2*m2;approx=np.sum(prop[mask,1]**2/prop[mask,0]);e=abs(approx/exact-1)
    if e>worst:worst=e;sample=[j,n1,n2,m1,m2]
  rows.append(dict(kind='merge_second_moment',B=B,worst_error=worst,sample=sample))
 # Exactly-zero numerical counts and real positive water negative control.
 X,ov,b,L=fresh();X[0,0,0,0]=1e-320
 ok=cleanup_zero(X,ov,L)
 rows.append(dict(kind='zero_mass_cleanup',valid=bool(ok),retained_count=float(ov[:,:,4].sum()),mass_before=0.,mass_after=float(X[...,1].sum())))
 X,ov,b,L=fresh();X[0,0,0,1]=1e-100
 ok=cleanup_zero(X,ov,L)
 rows.append(dict(kind='zero_count_negative',valid=bool(ok),retained=float(X[...,1].sum()+ov[:,:,5].sum())))
 # engineered subnormal positive mass and count where count*D underflows
 # while mass/count is still representable. Other cohort supplies total weight.
 X,ov,b,L=fresh();add(X[1,0],ov[1,0],1.,1e-8,0.,0.,b,L[1:2]);j=int(np.searchsorted(b,1e-323/1e-319));X[1,0,j]=[1e-319,1e-323,0.,0.]
 D=np.ones(X.shape[:3])*1e-4;D[1,0,j]=1e-8
 before=total(X,ov);ok=cleanup_zero(X,ov,L);grow(X,ov,b,D,1,True,np.array([-1e-9]),L)
 # Force subnormal-weight branch with both in ice large category through direct bin placement.
 # no test claim beyond representability: positive-control mass not discarded.
 rows.append(dict(kind='subnormal_retained',before=before.tolist(),after=total(X,ov).tolist(),trace_count=float(ov[:,:,4].sum()),trace_mass=float(ov[:,:,5].sum()),valid=bool(ok and np.isfinite(X).all())))
 X,ov,b,L=fresh();add(X[1,0],ov[1,0],1e-210,1e-5,2e-6,2e-6/300.,b,L[1:2])
 rows.append(dict(kind='tiny_add',trace_number=float(ov[:,:,4].sum()),trace_mass=float(ov[:,:,5].sum()),trace_rime=float(ov[:,:,6].sum()),trace_volume=float(ov[:,:,7].sum()),physical_overflow=float(ov[:,:,1].sum())))
 X,ov,b,L=fresh();add(X[1,0],ov[1,0],1e-210,1.1*MAX,0.,0.,b,L[1:2])
 rows.append(dict(kind='tiny_true_overflow',trace_number=float(ov[:,:,4].sum()),physical_overflow=float(ov[:,:,1].sum()),physical_number=float(ov[:,:,0].sum())))
 X,ov,b,L=fresh();X[0,0,0,0]=2.6564536258496465e-195
 ok=cleanup_zero(X,ov,L)
 rows.append(dict(kind='orphan_v4',valid=bool(ok),retained_count=float(ov[:,:,4].sum()),live_count=float(X[...,0].sum()),mass=float(ov[:,:,5].sum())))
 X,ov,b,L=fresh();X[1,0,0]=[1.,1e-8,.2e-8,.2e-8/300]
 D=np.ones(X.shape[:3]);a=grow(X,ov,b,D,1,True,np.array([-1e-8]),L)
 rows.append(dict(kind='exact_full_evaporation',mass=float(X[...,1].sum()),count=float(X[...,0].sum()),dissolved=float(L[1]),rime_removed=float(L[8]),volume_removed=float(L[9]),transfer=float(a[0])))
 return rows
if __name__=='__main__':
 r=run();json.dump(r,open('controls-results.json','w'),indent=2);print('controls',len(r))
 for k in sorted(set(x['kind'] for x in r)):
  a=[x for x in r if x['kind']==k];errors=[v for x in a for key,v in x.items() if key.endswith('error')];print(k,len(a),max(errors) if errors else None,flush=True)
