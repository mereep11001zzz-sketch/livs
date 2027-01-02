from solver import *
rows=[];oracle=[];geometry=[]
def ck(n,l,e,b=1e-8):rows.append(dict(n=n,test=l,error=float(e),limit=b,pass_=bool(e<=b)))
for name,caps,ex in [('heldout-pass',[50,90],True),('heldout-swapped',[90,50],False),('left-withdraw',[0,90],False),('right-withdraw',[50,0],False)]:
 x=[.15,.95];A=np.array([[1,1],x]);b=np.array([120,120*.65]);a=np.linalg.solve(A,b);r=linprog([0,0],A_eq=A,b_eq=b,bounds=[(0,c) for c in caps],method='highs');ck(0,name,int(r.success!=ex),0);oracle.append(dict(case=name,material_x_m=.65,support_x_m=x,cap_N=caps,total_N=120,analytical_N=a.tolist(),LP_N=r.x.tolist() if r.success else None,expected=ex,pass_=r.success==ex))
for n in (120,240,480):
 q=np.array(END21[n]['endpoint']);v=np.array(END21[n]['velocity']);M,b,d=dyn15(q,v);ck(n,'original mass',abs(kin15(q)[3].sum()-32),1e-12);ck(n,'positive inertia',int(np.linalg.eigvalsh(M).min()<=0),0)
 for point in ([.855,.7,.415],[.805,.7,.385],[1.075,.7,.415],[.855,.7,.55]):
  for gap in (.015,-.001):
   z,det=point_pose(q,point,gap);R=rz(THETA)@rx(ROLL);local=LOW@R.T;j=int(np.argmin(local[:,1]));w=np.array(point)-local[j]+[0,gap,0]-R@HAND_OFF;sh=q[:3]+SHOULDER;dist=np.linalg.norm((w-sh)[:2]);expect=abs(ARM_L[0]-ARM_L[1])<=dist<=sum(ARM_L)
   ck(n,'independent analytic reach',int(expect!=det['reachable']),0);ck(n,'independent reach distance',abs(dist-det['wrist_shoulder_distance_m']),1e-12)
   if z is not None:
    ck(n,'actual planned point matches world target',det['target_alignment_error_m'],1e-12);ck(n,'exact feet remain',np.max(abs(z[3:9]-q[3:9])),0)
   geometry.append(dict(n=n,point=point,detail=det))
(O22/'R22-CONTROLS.json').write_text(json.dumps(dict(checks=rows,shared_support_oracle=oracle,geometry=geometry),indent=2)+'\n');print(sum(x['pass_'] for x in rows),len(rows),oracle,flush=True)
