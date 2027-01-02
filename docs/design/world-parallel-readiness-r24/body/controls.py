from solver import *
# Independent closed-form stage check, planar guide translation, two support lines.
# F_x applied at y=.45; external palm x at tabletop height, y=.715; supports vertical, z=0.
def oracle(m,a,xL,xR,cx,px,fy,fx):
    total=m*9.81+fy
    # torque about COM: drive at COM does not contribute. Contact on body stage opposite palm.
    moment=(px-cx)*(-fy)-(.715-.45)*(-fx)
    # support vertical moment about COM + external moment balances 0 in pure translation.
    right=(-moment-(xL-cx)*total)/(xR-xL)
    return np.array([total-right,right])
rows=[]
for m,a,px,fy,fx in [(20,.025,1.075,8.,0.),(20,.025,1.35,8.,2.),(20,.025,1.075,8.,-2.),(20,.0,10.,200.,0.)]:
    l,r,cx=.78,1.37,1.075
    # pair two vertical support forces, horizontal drive at COM.
    R=oracle(m,a,l,r,cx,px,fy,fx)
    A=np.array([[1.,1.],[l-cx,r-cx]])
    rhs=np.array([m*9.81+fy,(px-cx)*fy-(.715-.45)*fx])
    sol=np.linalg.solve(A,rhs)
    rows.append(dict(m=m,a=a,point_x=px,load=fy,fx=fx,expected=R.tolist(),calculated=sol.tolist(),match=bool(np.max(abs(R-sol))<1e-10),admissible=bool(min(R)>=0)))
assert all(x['match'] for x in rows) and [x['admissible'] for x in rows]==[True,True,True,False]
# Sweep table physical solid against fixed furniture, no increase in volume of overlap, check both alternatives.
# Existing geometry may contain table/chair intentional overlaps; don't quietly excuse new overlaps.
f=fixture24();find=[]
for i,o in enumerate(f['obstacles']):
    stage=[x for x in o if x[0].startswith('table/')]
    fixed=[x for x in o if not x[0].startswith('table/')]
    for name,lo,hi in stage:
        for label,a,b in fixed:
            old=float(np.prod(np.maximum(0,np.minimum(hi,b)-np.maximum(lo,a))))
            # exact AABB overlap x extremum piecewise linear, breakpoints at face alignment
            xx=[0,.025]+[z for z in (a[0]-lo[0],a[0]-hi[0],b[0]-lo[0],b[0]-hi[0]) if 0<=z<=.025]
            new=max(float(np.prod(np.maximum(0,np.minimum(hi+[d,0,0],b)-np.maximum(lo+[d,0,0],a)))) for d in xx)
            if new>1e-12 or old>1e-12:find.append(dict(alternative=i,stage=name,fixed=label,initial_overlap_m3=old,max_overlap_m3=new,new_overlap=new>old+1e-12))
out=dict(analytic=rows,stage_fixture_overlaps=find,stage_sweep_pass=not any(x['new_overlap'] for x in find))
(O24/'R24-CONTROLS.json').write_text(json.dumps(out,indent=2)+'\n');print(out,flush=True)
