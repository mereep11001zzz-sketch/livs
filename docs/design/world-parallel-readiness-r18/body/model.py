import pathlib,json,hashlib,numpy as np,sys,importlib.util,math
OUT18=pathlib.Path(__file__).resolve().parent;P17=OUT18.parents[1]/'parallel-r17/body';LOCK18=[]
def lock17(name):
 p=P17/name;h=hashlib.sha256(p.read_bytes()).hexdigest();rec=next(x for x in json.load(open(P17.parent/'PUBLICATION-MANIFEST.json'))['files'] if x['path']=='body/'+name)
 assert h==rec['sha256']==hashlib.sha256((P17.parent/'readback/restored/body'/name).read_bytes()).hexdigest()
 LOCK18.append(dict(path=str(p.relative_to(OUT18.parents[1])),sha256=h,bytes=p.stat().st_size));return p
for n in ('run.py','R17-CHAIN-CHECK.json','TRACK-SUMMARY.json','joint_audit.py','audit.py'):lock17(n)
spec=importlib.util.spec_from_file_location('r17_locked',P17/'run.py');P17MOD=importlib.util.module_from_spec(spec);spec.loader.exec_module(P17MOD)
for key in dir(P17MOD):
 if not key.startswith('_') and key not in ('OUT18','P17','LOCK18','lock17','P17MOD','sys'):globals()[key]=getattr(P17MOD,key)
R17END={n:json.loads(lock17(f'R17-optimized-fast-0.25-new-{n}.json').read_text()) for n in (120,240,480)}
# Hypothetical design inputs, not measured human anatomy. Upper/forearm cylindrical, palm cuboid with constrained horizontal orientation.
ARM_M=np.array([.8,.45,.15]);ARM_L=np.array([.18,.18]);ARM_RAD=np.array([.025,.020]);HAND_HALF=np.array([.035,.020,.025]);SHOULDER=np.array([0,.34,.18]);HAND_OFF=np.array([.025,0,0])
M_TORSO=.58*p['mass'];M_RES=M_TORSO-2*ARM_M.sum()
def arm_kin(q,leg):
 hip=q[:3];a,b=q[9+2*leg:11+2*leg];sh=hip+SHOULDER*np.array([1,1,1 if leg==0 else -1]);d0=np.array([np.sin(a),-np.cos(a),0]);d1=np.array([np.sin(a+b),-np.cos(a+b),0]);el=sh+ARM_L[0]*d0;wr=el+ARM_L[1]*d1;hand=wr+HAND_OFF
 return sh,el,wr,hand,d0,d1
def rot_axis(u):
 v=np.cross(u,[0,0,1.]);return np.stack([u,v,np.cross(u,v)],axis=1)
def cylI(m,L,r):return np.diag([m*r*r/2,m*(3*r*r+L*L)/12,m*(3*r*r+L*L)/12])
def arms(q):
 C=[];R=[];I=[];geom=[]
 for leg in (0,1):
  sh,el,wr,hand,u,w=arm_kin(q,leg);C.extend([(sh+el)/2,(el+wr)/2,hand]);R.extend([rot_axis(u),rot_axis(w),np.eye(3)]);I.extend([cylI(ARM_M[0],ARM_L[0],ARM_RAD[0]),cylI(ARM_M[1],ARM_L[1],ARM_RAD[1]),ARM_M[2]/3*np.diag([HAND_HALF[1]**2+HAND_HALF[2]**2,HAND_HALF[0]**2+HAND_HALF[2]**2,HAND_HALF[0]**2+HAND_HALF[1]**2])]);geom.append((sh,el,wr,hand))
 return np.array(C),np.array(R),np.array(I),np.tile(ARM_M,2),geom
ini=np.zeros(13);Ca,Ra,Ia,ma,_=arms(ini)
RES_COM=(M_TORSO*np.array([0,pa['torso']/2,0])-np.sum(Ca*ma[:,None],0))/M_RES
# Keep torso cylinder dimensions for collision; its inertia with reduced mass is positive.
RES_I=cylI(M_RES,pa['torso'],pa['torso_r'])
# Body original orientation matrix vertical (first axis y); keep old inertia frame.
def kin13(q):
 C,R,I,m,st=kin9(q[:9]);C=C.copy();I=I.copy();m=m.copy();C[0]=q[:3]+RES_COM;I[0]=RES_I;m[0]=M_RES;ca,ra,ia,ma,geo=arms(q)
 return np.vstack([C,ca]),np.concatenate([R,ra]),np.concatenate([I,ia]),np.r_[m,ma],st,geo
def dyn13(q,v):
 C,R,I,m,st,geo=kin13(q);Jc=[];Jw=[];eps=1e-6;Rt=R.transpose(0,2,1)
 for i in range(13):
  d=np.zeros(13);d[i]=eps;cp,rp,*_=kin13(q+d);cm,rm,*_=kin13(q-d);Jc.append((cp-cm)/(2*eps));Jw.append(vee(((rp-rm)/(2*eps))@Rt))
 Jc=np.stack(Jc,axis=-1);Jw=np.stack(Jw,axis=-1);Iw=R@I@Rt;h=2e-5/max(1,np.linalg.norm(v))
 if np.linalg.norm(v)>1e-10:
  cp,rp,*_=kin13(q+h*v);cm,rm,*_=kin13(q-h*v);bC=(cp-2*C+cm)/(h*h);bW=vee(((rp-2*R+rm)/(h*h))@Rt)
 else:bC=np.zeros_like(C);bW=np.zeros_like(C)
 w=Jw@v;L=np.einsum('bkl,bl->bk',Iw,w);bN=np.einsum('bkl,bl->bk',Iw,bW)+np.cross(w,L);bF=m[:,None]*(bC-g)
 M=np.einsum('bki,b,bkj->ij',Jc,m,Jc)+np.einsum('bki,bkl,blj->ij',Jw,Iw,Jw);bias=np.einsum('bki,bk->i',Jc,bF)+np.einsum('bki,bk->i',Jw,bN)
 return M,bias,(C,st,Jc,Jw,Iw,m,bF,bN)
def arm_ik(q,leg,hand):
 sh=q[:3]+SHOULDER*np.array([1,1,1 if leg==0 else -1]);dx,dy=(hand-HAND_OFF-sh)[:2];L1,L2=ARM_L;c=(dx*dx+dy*dy-L1*L1-L2*L2)/(2*L1*L2)
 if abs(c)>1:return None
 b=-np.arccos(c);a=np.arctan2(dx,-dy)-np.arctan2(L2*np.sin(b),L1+L2*np.cos(b));return np.array([a,b])
def state13(q):
 st=childstate(q[:3],[q[6:9],q[3:6]],p,pa);st=dict(st);st['segments']=list(st['segments']);st['feet']=list(st['feet'])
 for leg in (0,1):
  sh,el,wr,hand,*_=arm_kin(q,leg)
  st['segments'] += [(f'arm{leg}-upper',np.array([sh,el]),np.array([ARM_RAD[0]]*2)),(f'arm{leg}-fore',np.array([el,wr]),np.array([ARM_RAD[1]]*2))]
  st['feet'].append((hand-HAND_HALF,hand+HAND_HALF))
 return st
def geometry(q):
 st=state13(q);rows=[]
 for o in obs:
  lo,up,pair,fb=Q4.exact_space(st,o);floor=min(float(x[0][1]) for x in st['feet'][:2]);rows.append(dict(ok=bool(lo>=-.001 and not fb and floor>=-1e-6),clearance_m=lo,pair=pair,box_hits=fb,floor_min_m=floor))
 return rows
