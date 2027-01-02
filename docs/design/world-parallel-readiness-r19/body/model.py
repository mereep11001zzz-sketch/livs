import pathlib,json,hashlib,importlib.util,numpy as np
O19=pathlib.Path(__file__).resolve().parent;P18=O19.parents[1]/'parallel-r18/body';LOCK19=[]
def lock18(name):
 p=P18/name;h=hashlib.sha256(p.read_bytes()).hexdigest(); rec=next(x for x in json.load(open(P18.parent/'PUBLICATION-MANIFEST.json'))['files'] if x['path']=='body/'+name)
 assert h==rec['sha256']==hashlib.sha256((P18.parent/'readback/restored/body'/name).read_bytes()).hexdigest()
 LOCK19.append(dict(path=str(p.relative_to(O19.parents[1])),sha256=h,bytes=p.stat().st_size));return p
for f in ('model.py','solver.py','audit.py','R18-CHAIN-CHECK.json','TRACK-SUMMARY.json'):lock18(f)
spec=importlib.util.spec_from_file_location('r18model',P18/'model.py');M18=importlib.util.module_from_spec(spec);spec.loader.exec_module(M18)
for k in dir(M18):
 if not k.startswith('_') and k not in ('O19','P18','LOCK19','lock18','M18'):globals()[k]=getattr(M18,k)
END18={n:json.load(open(lock18(f'R18-strict-{n}.json'))) for n in (120,240,480)}
assert all(v['completed'] and v['hold_pass'] and v['terminal_pass'] for v in END18.values())
# Retain full positive R18 palm mass and inertia. New coordinate is absolute sagittal palm angle; relative wrist = theta-a-b.
CORNERS=np.array([[x,y,z] for x in [-HAND_HALF[0],HAND_HALF[0]] for y in [-HAND_HALF[1],HAND_HALF[1]] for z in [-HAND_HALF[2],HAND_HALF[2]]])
LOW=CORNERS[CORNERS[:,1]<0]
def rz(t):
 c,s=np.cos(t),np.sin(t);return np.array([[c,-s,0],[s,c,0],[0,0,1.]])
def palm(q):
 wr=arm_kin(q[:13],0)[2];R=rz(q[13]);c=wr+R@HAND_OFF;return c,R,c+CORNERS@R.T,c+LOW@R.T
def kin14(q):
 C,R,I,m,st,geo=kin13(q[:13]);C=C.copy();R=R.copy();C[9],R[9],_,_=palm(q);return C,R,I,m,st,geo
def dyn14(q,v):
 C,R,I,m,st,geo=kin14(q);Jc=[];Jw=[];eps=1e-6;Rt=R.transpose(0,2,1)
 for i in range(14):
  d=np.zeros(14);d[i]=eps;cp,rp,*_=kin14(q+d);cm,rm,*_=kin14(q-d);Jc.append((cp-cm)/(2*eps));Jw.append(vee(((rp-rm)/(2*eps))@Rt))
 Jc=np.stack(Jc,axis=-1);Jw=np.stack(Jw,axis=-1);Iw=R@I@Rt;h=2e-5/max(1,np.linalg.norm(v))
 if np.linalg.norm(v)>1e-10:
  cp,rp,*_=kin14(q+h*v);cm,rm,*_=kin14(q-h*v);bC=(cp-2*C+cm)/(h*h);bW=vee(((rp-2*R+rm)/(h*h))@Rt)
 else:bC=np.zeros_like(C);bW=np.zeros_like(C)
 w=Jw@v;L=np.einsum('bkl,bl->bk',Iw,w);bN=np.einsum('bkl,bl->bk',Iw,bW)+np.cross(w,L);bF=m[:,None]*(bC-g)
 mat=np.einsum('bki,b,bkj->ij',Jc,m,Jc)+np.einsum('bki,bkl,blj->ij',Jw,Iw,Jw);bias=np.einsum('bki,bk->i',Jc,bF)+np.einsum('bki,bk->i',Jw,bN)
 return mat,bias,(C,st,Jc,Jw,Iw,m,bF,bN)
def state14(q):
 st=state13(q[:13]);c,R,cc,lo=palm(q);st['feet'][-2]=(cc.min(0),cc.max(0));return st
def geom14(q):
 st=state14(q);rows=[]
 for o in obs:
  lo,up,pair,fb=Q4.exact_space(st,o);floor=min(float(x[0][1]) for x in st['feet'][:2]);rows.append(dict(ok=bool(lo>=-.001 and not fb and floor>=-1e-6),clearance_m=lo,pair=pair,box_hits=fb,floor_min_m=floor))
 return rows
def palmJ(q,dat):
 c,R,cc,low=palm(q);Jc=dat[2][9];Jw=dat[3][9]
 return np.array([Jc+np.cross(Jw.T,r-c).T for r in low])
