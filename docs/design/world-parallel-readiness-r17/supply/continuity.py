from dynamics import *
from scipy.ndimage import label
# Physical fixed-width control: one flat bed, one broad-crested face at s=1, other dry below.
rows=[]
for width in (0.,.1,1.,3.):
 for d in (-1e-3,0.,1e-12,1e-9,1e-6,1e-3,.1):
  f=np.array([[1.,width]]);ha=1+d;hb=.2;q=flow(ha,hb,f);ref=K*width*max(d,0.)**1.5
  assert abs(q-ref)<=max(1e-13,abs(ref)*1e-10)
  rows.append(dict(width_m=width,head_above_crest_m=d,flow_m3_s=q,analytic_m3_s=ref,positive=(q>0),actual_qualified=False))
write('WET-DRY-FLOW-CONTINUITY.tsv',rows)
# Exact equality is a topology saddle event but zero positive hydraulic head.
z=fixtures()['two_basin_flat_sill'];structure=np.array([[0,1,0],[1,1,1],[0,1,0]])
a,na=label(z<1.,structure);b,nb=label(z<=1.,structure);c,nc=label(z<np.nextafter(1.,np.inf),structure)
assert na==2 and nb==nc==1
dump('SADDLE-EQUALITY-NEGATIVE.json',dict(stage_m=1.,strict_wet_depth_positive_components=na,inclusive_merge_tree_components=nb,immediately_above_components=nc,zero_head_flow_m3_s=flow(1.,.2,np.array([[1.,1.]])),no_positive_width_diagonal_flow_m3_s=flow(2.,0.,np.array([[1.,0.]])),actual_qualified=False))
# Rectangular reservoirs exact volume-stage relation: independent direct continuous adaptive ODE vs positivity preserving implicit.
r=[]
for s in (0.,.3,1.):
 for v0 in (.2,1.,2.):
  c1=(np.array([0.]),np.array([0.]),1.5);c2=(np.array([0.]),np.array([0.]),2.)
  f=np.array([[s,.05]]);v=np.array([v0,0.])
  def rhs(t,x):
   ha=x[0]/1.5;hb=x[1]/2.;q=K*.05*max(ha-max(hb,s),0)**1.5
   return [-q,q]
  ref=solve_ivp(rhs,(0,10),v,atol=1e-12,rtol=1e-11,max_step=.005).y[:,-1]
  for dt in (1.,.5,.25,.125):
   x=v.copy();minq=0.;maxovershoot=0
   for _ in range(round(10/dt)):
    q=implicit(x[0],x[1],c1,c2,f,dt);x[0]-=q;x[1]+=q
    maxovershoot=max(maxovershoot,x[1]/2.-x[0]/1.5)
   err=float(abs(x-ref).sum());mass=abs(float(x.sum()-v0));assert mass<1e-12 and x.min()>=0 and maxovershoot<1e-10
   r.append(dict(crest_m=s,initial_m3=v0,dt_s=dt,reference_final_m3=ref.tolist(),implicit_final_m3=x.tolist(),L1_error_m3=err,mass_abs_error_m3=mass,max_reverse_head_overshoot_m=maxovershoot,actual_qualified=False))
dump('INDEPENDENT-PAIR-ODE.json',r)
