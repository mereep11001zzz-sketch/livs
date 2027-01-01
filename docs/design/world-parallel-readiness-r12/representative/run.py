import pathlib,json,hashlib,sys,math
import numpy as np
from scipy.optimize import linprog
D=pathlib.Path(__file__).resolve().parent;B=D.parents[1];LOCK12=[]
def lock11(n):
 p=B/'parallel-r11'/'representative'/n;rec=next(x for x in json.loads((p.parent.parent/'PUBLICATION-MANIFEST.json').read_text())['files'] if x['path']=='representative/'+n);d=p.read_bytes();h=hashlib.sha256(d).hexdigest();assert h==rec['sha256']==hashlib.sha256((p.parent.parent/'readback/restored/representative'/n).read_bytes()).hexdigest();LOCK12.append(dict(path=str(p.relative_to(B)),sha256=h,bytes=len(d)));return p
R11=json.loads(lock11('R11-RIGID.json').read_text());S11=json.loads(lock11('TRACK-SUMMARY.json').read_text());lock11('R11-CANDIDATES.json');lock11('R11-STIFFER.json');lock11('R11-COUPLED-CORNER.json');lock11('R11-DISSIPATIVE.json');source=lock11('run.py').read_text();lock11('rigid.py');lock11('coupled.py');lock11('dissipative.py')
# R11 same rigid contact baseline, retaining accepted-state q before candidate and both actual corner patches.
src=source.split('\nresults11=[]\n')[0];src=src.replace('min(max(0.,(-k*h*gap-(k*h*h+c*h)*un)/den),max(0.,-yf/(W[n,n]*h))) if yf<0 else 0.','max(0.,-yf/(W[n,n]*h))').replace('min(max(0.,(-k*h*gap-(k*h*h+c*h)*without)/(1+W[n,n]*(k*h*h+c*h))),max(0.,-yf/(W[n,n]*h))) if yf<0 else 0.','max(0.,-yf/(W[n,n]*h))');src=src.replace("failure=dict(k=n,reason='CONTACT_WRENCH_INFEASIBLE'", "failure=dict(q=q.tolist(),v=v.tolist(),corner_points=[Pnew.tolist(),Pold.tolist()],k=n,reason='CONTACT_WRENCH_INFEASIBLE'")
exec(compile(src,str(D/'run.py'),'exec'))
# independent wrench polytope diagnosis, with contact patch forces held fixed and true friction pyramid.
def diagnose(f):
 P=np.asarray(f['corner_points']).reshape(8,3);forces=np.asarray(f['forces_N']);F=np.asarray(f['net_force_N']);N=np.asarray(f['net_moment_Nm']);origin=P.mean(0);P=P-origin;Nm=N-np.cross(origin,F);A,U,bd=contact_setup(P);G=np.zeros((6,24));G[:3,:12]=np.tile(np.eye(3),4);G[3:,12:]=np.tile(np.eye(3),4);rhs=forces.reshape(-1);scale=max(1,np.linalg.norm(rhs));bounds=bd
 kwargs=dict(A_ub=U,b_ub=np.zeros(len(U)),A_eq=G,b_eq=rhs/scale,bounds=bounds,method='highs',options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9})
 mlo=[];mhi=[]
 for i in range(3):
  l=linprog(A[3+i],**kwargs);h=linprog(-A[3+i],**kwargs);mlo.append(float(l.fun*scale) if l.success else None);mhi.append(float(-h.fun*scale) if h.success else None)
 # L1 minimum moment residual and per-axis extremes, keeping all net normal and tangential forces exact.
 eq=np.block([[G,np.zeros((6,6))],[A[3:],np.eye(3),-np.eye(3)]]);b=np.r_[rhs,Nm]/scale;res=linprog(np.r_[np.zeros(24),np.ones(6)],A_ub=np.c_[U,np.zeros((len(U),6))],b_ub=np.zeros(len(U)),A_eq=eq,b_eq=b,bounds=bd+[(0,None)]*6,method='highs',options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9});assert res.success;x=res.x*scale;ach=A[3:]@x[:24];viol=Nm-ach
 # Feasibility with progressively removed moment components, and no-friction contrast (only diagnostic, not approved).
 variants={}
 for label,ids in [('force_only',[]),('roll_only',[0]),('yaw_only',[1]),('pitch_only',[2]),('roll_yaw',[0,1]),('roll_pitch',[0,2]),('yaw_pitch',[1,2]),('all',[0,1,2])]:
  E=np.vstack([G,A[3:][ids]]) if ids else G;r=np.r_[rhs,Nm[ids]]/scale;z=linprog(np.zeros(24),A_ub=U,b_ub=np.zeros(len(U)),A_eq=E,b_eq=r,bounds=bd,method='highs');variants[label]=bool(z.success)
 return dict(about_origin_xyz=origin.tolist(),required_moment_Nm=Nm.tolist(),axis_min_Nm=mlo,axis_max_Nm=mhi,min_L1_moment_residual_Nm=float(res.fun*scale),residual_vector_Nm=viol.tolist(),best_corner_forces_N=x[:24].reshape(2,4,3).tolist(),axis_subset_feasible=variants,per_foot_force_error_N=float(np.max(np.abs(G@x[:24]-rhs))))
baseline=[]
for shift in [False,True]:
 for n in [120,240]:
  r=trial(n,shift);prior=next(x for x in R11['results'] if x['steps']==n and x['redistribute']==shift);assert r['phases'][0]['accepted_steps']==prior['phases'][0]['accepted_steps'];f=r['phases'][-1]['first_fail'];d=diagnose(f);baseline.append(dict(steps=n,redistribute=shift,first_fail=f,diagnosis=d));print('baseline',n,shift,d['axis_subset_feasible'],d['min_L1_moment_residual_Nm'],d['residual_vector_Nm'],flush=True)
(D/'R12-WRENCH-DIAGNOSIS.json').write_text(json.dumps(dict(baseline=baseline,prior_failures_preserved=True),indent=2,default=lambda x:x.item())+'\n');(D/'SOURCE-LOCK.json').write_text(json.dumps(dict(r11_files=LOCK12,ancestors=LOCK11,ancestor_r09=LOCK10,ancestor_files=LOCK,numpy=np.__version__),indent=2)+'\n')
