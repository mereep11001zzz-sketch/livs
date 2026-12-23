"""Constraint occupancy audit, not a human mesh or reconstruction."""
import numpy as np, csv, json, hashlib, pathlib, sys
P=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else "outputs");P.mkdir(exist_ok=True,parents=True)
files={"aligned-masks.npz":"16db43d3eced87928043f747b621454f079f553e","joint-centers.csv":"189041a48432d6f4ce25a2f0f9e1e694b1429a5c"}
def blob(p):
 b=pathlib.Path(p).read_bytes();return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
masks=np.load("aligned-masks.npz")
def make(a,b,c,d):
 # A row from front/back aligned pair represents width axis, C/D side pair depth.
 # An intersection of four orthographic silhouette prisms.
 x=a&b;y=c&d
 pX=x&y.any(axis=1)[:,None];pY=y&x.any(axis=1)[:,None]
 return pX,pY
def count(a):return np.sum(a,axis=1,dtype=np.int64)
def components(r):
 return int(np.count_nonzero(r&~np.r_[False,r[:-1]]))
def write(f,rows):
 with open(P/f,"w",newline="") as ff:w=csv.DictWriter(ff,rows[0].keys());w.writeheader();w.writerows(rows)
checks=[];byrow=[];bands=[];summary=[];section=[];cache={}
def check(name,ok):checks.append(dict(test=name,passed=bool(ok)))
for f,v in files.items():check("input blob "+f,blob(f)==v)
for person,height in [("M01",1800),("F01",1700)]:
 a=masks[person+"_front-back_A"];b=masks[person+"_front-back_B"];c=masks[person+"_left-right_A"];d=masks[person+"_left-right_B"]
 z=height-np.arange(len(a))*2;valid=(z>=40)&(z<=height-20)
 x,y=make(a,b,c,d)
 cache[person]=(a,b,c,d,x,y,z,valid)
 areas={"front_left":count(a)*count(c),"front_right":count(a)*count(d),"back_left":count(b)*count(c),"back_right":count(b)*count(d),"all4":count(x)*count(y),"relaxed_union":count(a|b)*count(c|d)}
 # multiplying candidate axis lengths calculates support voxels without allocating a dense 3D array
 for name,p in [("front",a),("back_aligned",b),("left",c),("right_aligned",d)]:
  common=x if name.startswith(("front","back")) else y
  lost=int((p&~common)[valid].sum());n=int(p[valid].sum())
  summary.append(dict(individual=person,view=name,input_cells=n,kept_cells=n-lost,lost_cells=lost,lost_percent=100*lost/n))
  check(person+name+" no new projection cells",not np.any(common&~p))
 for row,zz in enumerate(z):
  if not valid[row]:continue
  byrow.append(dict(individual=person,z_mm=int(zz),z_frac=round(zz/height,6),front_cells=int(a[row].sum()),back_cells=int(b[row].sum()),left_cells=int(c[row].sum()),right_cells=int(d[row].sum()),common_x_cells=int(x[row].sum()),common_y_cells=int(y[row].sum()),x_components=components(x[row]),y_components=components(y[row]),common_area_mm2=int(areas["all4"][row]*4),relaxed_area_mm2=int(areas["relaxed_union"][row]*4),front_left_area_mm2=int(areas["front_left"][row]*4)))
 for name,lo,hi in [("head",.90,.98),("neck_shoulder",.79,.90),("torso",.56,.79),("hip_thigh",.38,.56),("leg_foot",.03,.38)]:
  k=valid&(z/height>=lo)&(z/height<hi)
  values={key:float(np.sum(v[k])*8/1e6) for key,v in areas.items()} # mm³ to litre, purely support volume
  bands.append(dict(individual=person,band=name,rows=int(k.sum()),**{key+"_support_L":round(v,5) for key,v in values.items()},all4_vs_frontleft=round(values["all4"]/values["front_left"],6) if values["front_left"] else ""))
 for name,frac in [("head",.94),("shoulder",.83),("chest",.75),("waist",.60),("hip",.51),("thigh",.43),("shin",.20)]:
  row=int(np.argmin(abs(z-height*frac)))
  # Explicit outer-product section on that row; same occupancy projections, no true shape.
  q=x[row,:,None]&y[row,None,:]
  section.append(dict(individual=person,section=name,z_mm=int(z[row]),area_cells=int(q.sum()),proj_x_equal=bool(np.array_equal(q.any(axis=1),x[row])),proj_y_equal=bool(np.array_equal(q.any(axis=0),y[row])),axis_component_product=components(x[row])*components(y[row])))
  check(person+name+" section projects to support",np.array_equal(q.any(axis=1),x[row]) and np.array_equal(q.any(axis=0),y[row]))
 check(person+" four view volume <= each pair",all(np.all(areas["all4"]<=v) for k,v in areas.items() if k!="all4"))
 check(person+" no projection holes filled",np.array_equal(x,(a&b)&(c&d).any(axis=1)[:,None]) and np.array_equal(y,(c&d)&(a&b).any(axis=1)[:,None]))
 # Synthetic max support example: same two projections with multiple different shapes.
A=np.ones((4,5),dtype=bool);B=np.zeros((4,5),dtype=bool);B[0,:]=True;B[:,0]=True
check("constructed ambiguity exact same projections",np.array_equal(A.any(0),B.any(0)) and np.array_equal(A.any(1),B.any(1)) and A.sum()!=B.sum())
write("view-loss.csv",summary);write("sections.csv",section);write("row-ledger.csv",byrow);write("band-support.csv",bands);write("checks.csv",checks)
print(sum(c["passed"] for c in checks),"/",len(checks));print(*summary,sep="\n");print(*bands,sep="\n")
