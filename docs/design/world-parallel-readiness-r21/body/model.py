import pathlib,json,hashlib,importlib.util,numpy as np
O21=pathlib.Path(__file__).resolve().parent;P20=O21.parents[1]/'parallel-r20/body';LOCK21=[]
def lock20(name):
 f=P20/name;sha=hashlib.sha256(f.read_bytes()).hexdigest();r=next(x for x in json.load(open(P20.parent/'PUBLICATION-MANIFEST.json'))['files'] if x['path']=='body/'+name)
 assert sha==r['sha256']==hashlib.sha256((P20.parent/'readback/restored/body'/name).read_bytes()).hexdigest()
 LOCK21.append(dict(path=str(f.relative_to(O21.parents[1])),bytes=f.stat().st_size,sha256=sha));return f
for x in ('model.py','solver_event.py','audit.py','R20-CHAIN-CHECK.json','TRACK-SUMMARY.json'):lock20(x)
spec=importlib.util.spec_from_file_location('locked_r20_model',P20/'model.py');M20=importlib.util.module_from_spec(spec);spec.loader.exec_module(M20)
for k in dir(M20):
 if not k.startswith('_') and k not in ('O21','P20','LOCK21','lock20','M20'):globals()[k]=getattr(M20,k)
END20={n:json.load(open(lock20(f'R20-event-{n}.json'))) for n in (120,240,480)}
assert all(x['completed'] and x['hold_pass'] and x['terminal_pass'] for x in END20.values())
def rx(t):
 c,s=np.cos(t),np.sin(t);return np.array([[1.,0,0],[0,c,-s],[0,s,c]])
def palm15(q):
 wr=arm_kin(q[:13],0)[2];R=rz(q[13])@rx(q[14]);c=wr+R@HAND_OFF;return c,R,c+CORNERS@R.T,c+LOW@R.T
def kin15(q):
 C,R,I,m,st,geo=kin14(q[:14]);C=C.copy();R=R.copy();C[9],R[9],_,_=palm15(q);return C,R,I,m,st,geo
def dyn15(q,v):
 C,R,I,m,st,geo=kin15(q);Jc=[];Jw=[];eps=1e-6;Rt=R.transpose(0,2,1)
 for i in range(15):
  d=np.zeros(15);d[i]=eps;cp,rp,*_=kin15(q+d);cm,rm,*_=kin15(q-d);Jc.append((cp-cm)/(2*eps));Jw.append(vee(((rp-rm)/(2*eps))@Rt))
 Jc=np.stack(Jc,axis=-1);Jw=np.stack(Jw,axis=-1);Iw=R@I@Rt;h=2e-5/max(1,np.linalg.norm(v))
 if np.linalg.norm(v)>1e-10:
  cp,rp,*_=kin15(q+h*v);cm,rm,*_=kin15(q-h*v);bC=(cp-2*C+cm)/(h*h);bW=vee(((rp-2*R+rm)/(h*h))@Rt)
 else:bC=np.zeros_like(C);bW=np.zeros_like(C)
 w=Jw@v;L=np.einsum('bkl,bl->bk',Iw,w);bN=np.einsum('bkl,bl->bk',Iw,bW)+np.cross(w,L);bF=m[:,None]*(bC-g)
 M=np.einsum('bki,b,bkj->ij',Jc,m,Jc)+np.einsum('bki,bkl,blj->ij',Jw,Iw,Jw);bias=np.einsum('bki,bk->i',Jc,bF)+np.einsum('bki,bk->i',Jw,bN)
 return M,bias,(C,st,Jc,Jw,Iw,m,bF,bN)
def state15(q):
 st=state13(q[:13]);c,R,cc,lo=palm15(q);st['feet'][-2]=(cc.min(0),cc.max(0));return st
def geom15(q):
 st=state15(q);rows=[]
 for o in obs:
  lo,up,pair,fb=Q4.exact_space(st,o);floor=min(float(x[0][1]) for x in st['feet'][:2]);rows.append(dict(ok=bool(lo>=-.001 and not fb and floor>=-1e-6),clearance_m=lo,pair=pair,box_hits=fb,floor_min_m=floor))
 return rows
def palmJ15(q,dat):
 c,R,cc,low=palm15(q);Jc=dat[2][9];Jw=dat[3][9]
 return np.array([Jc+np.cross(Jw.T,r-c).T for r in low])
def point_target(q,theta,roll,x,gap):
 R=rz(theta)@rx(roll);z=q.copy();h=.7-(LOW@R.T)[:,1].min()+gap;wrist=np.array([x,h,palm15(q)[0][2]])-R@HAND_OFF
 z[9:11]=arm_ik(q[:13],0,wrist+HAND_OFF);z[13:]=[theta,roll];return z
