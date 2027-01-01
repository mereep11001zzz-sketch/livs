import json,pathlib,numpy as np
from scipy.optimize import linprog
D=pathlib.Path(__file__).resolve().parent;R=json.load(open(D/'R12-WRENCH-DIAGNOSIS.json'))
def skew(x):a,b,c=x;return np.array([[0,-c,b],[c,0,-a],[-b,a,0.]])
def model(P,mu=.4):
 A=np.concatenate([np.vstack([np.eye(3),skew(x)]) for x in P],axis=1);n=len(P);U=np.zeros((4*n,3*n));
 for i in range(n):
  for j,(a,b) in enumerate([(1,1),(1,-1),(-1,1),(-1,-1)]):U[4*i+j,3*i:3*i+3]=[a,-mu,b]
 return A,U,[(None,None),(0,None),(None,None)]*n

def exact_controls(n):
 P=np.array([[x,0,z] for x in np.linspace(-.1,.1,n) for z in np.linspace(-.04,.04,n)]);A,U,bd=model(P);kw=dict(A_ub=U,b_ub=np.zeros(len(U)),A_eq=A[:3],b_eq=[0,100,0],bounds=bd,method='highs');rows=[]
 for axis,truth in [(0,4.),(1,4.),(2,10.)]:
  lo=linprog(A[3+axis],**kw);hi=linprog(-A[3+axis],**kw);rows.append(dict(axis=axis,expected_Nm=truth,min_Nm=float(lo.fun),max_Nm=float(-hi.fun),pass_=abs(lo.fun+truth)<1e-9 and abs(hi.fun+truth)<1e-9))
 # exact known centered positive and independent out-of-rectangle, yaw and shear negatives.
 for name,F,T,expect in [('center',[0,100,0],[0,0,0],True),('roll_out',[0,100,0],[4.1,0,0],False),('yaw_out',[0,100,0],[0,4.1,0],False),('pitch_out',[0,100,0],[0,0,10.1],False),('friction_out',[41,100,0],[0,0,0],False),('negative_normal',[0,-1,0],[0,0,0],False)]:
  q=linprog(np.zeros(A.shape[1]),A_ub=U,b_ub=np.zeros(len(U)),A_eq=A,b_eq=np.r_[F,T],bounds=bd,method='highs');rows.append(dict(name=name,expected=expect,observed=bool(q.success),pass_=bool(q.success)==expect))
 return rows

def compare(f,n):
 P0=np.array(f['corner_points']);P=[]
 for p in P0:
  lo=p.min(0);hi=p.max(0);P.extend([[x,lo[1],z] for x in np.linspace(lo[0],hi[0],n) for z in np.linspace(lo[2],hi[2],n)])
 P=np.array(P);origin=P0.reshape(-1,3).mean(0);P-=origin;F=np.array(f['net_force_N']);N=np.array(f['net_moment_Nm'])-np.cross(origin,F);forces=np.array(f['forces_N']);A,U,bd=model(P);nn=n*n;G=np.zeros((6,6*nn));G[:3,:3*nn]=np.tile(np.eye(3),nn);G[3:,3*nn:]=np.tile(np.eye(3),nn);scale=max(1,np.linalg.norm(forces));E=np.block([[G,np.zeros((6,6))],[A[3:],np.eye(3),-np.eye(3)]]);b=np.r_[forces.reshape(-1),N]/scale;res=linprog(np.r_[np.zeros(A.shape[1]),np.ones(6)],A_ub=np.c_[U,np.zeros((len(U),6))],b_ub=np.zeros(len(U)),A_eq=E,b_eq=b,bounds=bd+[(0,None)]*6,method='highs');assert res.success
 return dict(nodes_per_foot=nn,residual_Nm=float(res.fun*scale))
rows=[]
for r in R['baseline']:
 a=compare(r['first_fail'],2);b=compare(r['first_fail'],5);rows.append(dict(steps=r['steps'],redistribute=r['redistribute'],patches=[a,b],absolute_delta_Nm=abs(a['residual_Nm']-b['residual_Nm'])))
controls=[dict(nodes_per_foot=n*n,tests=exact_controls(n)) for n in [2,5]]
(D/'R12-PATCH.json').write_text(json.dumps(dict(scope='same footprint and friction, corners versus distributed grid; analytic rectangular patch bounds and matched controls',diagnosis=rows,controls=controls),indent=2)+'\n');print(rows,controls)
