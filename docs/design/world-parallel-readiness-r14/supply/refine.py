from terrain import *
# local linear gradient estimated from exactly shared corners, radial quadratic residual.
# Does NOT change anchors. Interior extrema allowed by reconstruction, explicitly counted.
def candidate(p):
 c=p[:,0,None];corner=p[:,1:]-c;X=xy[1:5]-.5
 grad=corner@np.linalg.pinv(X).T
 linear=grad@X.T;res=corner-linear
 inner=c+.5*linear+.25*res
 return np.column_stack([p,inner])
def model(p):
 v=candidate(p);return np.sort(v[:,tri],axis=2),weights
xq=np.array([[.5,.5],[0,0],[1,0],[1,1],[0,1]])
fx={'plane':lambda x,y:2*x+3*y,'quadratic_bowl':lambda x,y:4*((x-.5)**2+(y-.5)**2),'quadratic_ridge':lambda x,y:2-4*((x-.5)**2+(y-.5)**2),'saddle':lambda x,y:4*(x-.5)*(y-.5)+2}
tests=[]
for label,fn in fx.items():
 p=np.array([[fn(*q) for q in xq]]);z=candidate(p)[0]
 err=float(abs(z-np.array([fn(*q) for q in xy])).max())
 for h in (float(p.min()+.3*np.ptp(p)),float(p.mean()),float(p.max()+.2)):
  ts,w=model(p);V,_=va(np.array([h]),ts,w,np.ones(1))
  t0,w0=geom(p,'legacy');old,_=va(np.array([h]),t0,w0,np.ones(1))
  a=(np.arange(1600)+.5)/1600;xx,yy=np.meshgrid(a,a);known=float(np.maximum(h-fn(xx,yy),0).mean())
  tests.append(dict(terrain=label,stage_m=h,anchor_error_m=0,inner_known_error_m=err,legacy_capacity_error_m3=abs(old[0]-known),reconstructed_capacity_error_m3=abs(V[0]-known),known_capacity_m3=known,actual_qualified=False))
write('QUADRATIC-REFERENCE.tsv',tests)
rows=[]
for g,p,A,ids in group_inputs():
 v=candidate(p);assert (v[:,:5]==p).all()
 ext=(v.min(axis=1)<p.min(axis=1))|(v.max(axis=1)>p.max(axis=1))
 ts,w=model(p);t0,w0=geom(p,'legacy')
 for con in (4,8):
  data=np.loadtxt(P/f'{g}-D{con}-mid-curve16-ns8-init0-cells.tsv',skiprows=1,usecols=(1,2,3,4));v0=data[data[:,0]==12,2]
  j=np.flatnonzero(v0>0);out=dict(group=g,connectivity=f'D{con}',cells=len(p),new_extrema_cells=int(ext.sum()),wet_month12_cells=len(j),max_extra_min_relief_m=float((p.min(axis=1)-v.min(axis=1)).max()),actual_qualified=False)
  if len(j):
   s=invert(v0[j],ts[j],w,A[j]);s0=invert(v0[j],t0[j],w0,A[j]);V,wet=va(s,ts[j],w,A[j])
   out.update(max_depth_m=float((s-v[j].min(axis=1)).max()),max_stage_difference_m=float(abs(s-s0).max()),max_inverse_residual=float((abs(V-v0[j])/np.maximum(1,v0[j])).max()))
  else:out.update(max_depth_m=0,max_stage_difference_m=0,max_inverse_residual=0)
  rows.append(out)
write('QUADRATIC-TERRAIN-DIAGNOSTIC.tsv',rows)
