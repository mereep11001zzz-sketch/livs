from terrain import *
out=[]
for g,p,A,ids in group_inputs():
 for conn in (4,8):
  data=np.loadtxt(P/f'{g}-D{conn}-mid-curve16-ns8-init0-cells.tsv',skiprows=1,usecols=(1,2,3,4));data=data[data[:,0]==12];v=data[:,2]
  j=np.flatnonzero(v>0)
  if not len(j):continue
  dep=data[j,3]-p[j].min(axis=1)
  j=np.unique(np.r_[j[np.argsort(dep)[-5:]],j[np.linspace(0,len(j)-1,21,dtype=int)]])
  for mode in ('linear','center_hold','edge_hold'):
   t,w=geom(p[j],mode);s=invert(v[j],t,w,A[j]);t0,w0=geom(p[j],'legacy');s0=invert(v[j],t0,w0,A[j]);ge=np.abs(s-s0)
   for ns in (4,8,16):
    c=sampled_curve(p[j],A[j],mode,ns);h=np.array([np.interp(V,vol,hh) if V<=vol[-1] else hh[-1]+(V-vol[-1])/a for V,(hh,vol),a in zip(v[j],c,A[j])])
    rec,_=va(h,t,w,A[j])
    out.append(dict(group=g,connectivity=f'D{conn}',mode=mode,sections=ns,samples=len(j),max_numeric_stage_error_m=float(abs(h-s).max()),max_geometry_stage_difference_m=float(ge.max()),capacity_L1_relative=float(abs(rec-v[j]).sum()/v[j].sum()),actual_qualified=False))
write('NUMERICAL-REFINEMENT.tsv',out)
