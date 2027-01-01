# Independent 3 point-mass, 9-translation fixture (no humanoid geometry); analytic support impulse and bounded correction controls.
import pathlib,json,numpy as np
D=pathlib.Path(__file__).resolve().parent
src=(D/'run.py').read_text().split('\nresults=[]\n')[0];exec(compile(src,str(D/'controls.py'),'exec'))
# Hip at y=.5, new ankle separated by .02, old ankle supported at y=0; each point mass translation has its own 3 coordinates.
m=np.array([2.,1.,1.]);C=np.array([[0.,.5,0.],[0.,.02,0.],[0.,0.,0.]]);M=np.diag(np.repeat(m,3));Jc=np.zeros((3,3,9));
for i in range(3):Jc[i,:,3*i:3*i+3]=np.eye(3)
Jw=np.zeros_like(Jc);Iw=np.zeros((3,3,3));bF=m[:,None]*(-g);bN=np.zeros((3,3));dat=(C,None,Jc,Jw,Iw,m,bF,bN);J=np.eye(9)[3:9];P=[np.array([[x,0,z] for x in [-.1,.1] for z in [-.05,.05]]) for _ in range(2)];h=.01;v=np.zeros(9)
# Toward static body support, internal force of 2g upward on hip, opposite on old ankle. Hip remains stationary, old ground supports 3kg*g; new ankle free-falls.
Q0=np.array([0,19.62,0,0,0,0,0,-19.62,0.]);bias=bF.reshape(-1);rows=[]
for name,Q,limit,expected in [('exact_static',Q0,0.,True),('yaw_pitch_conflict_no_correction',Q0+np.array([200,0,0,0,0,0,-200,0,0.]),0.,False),('yaw_pitch_conflict_tiny_correction',Q0+np.array([200,0,0,0,0,0,-200,0,0.]),5.,False),('bounded_large_test',Q0+np.array([200,0,0,0,0,0,-200,0,0.]),220.,True)]:
 af=np.linalg.solve(M,Q-bias);vfree=v+h*af;z=projected_contact(M,af,vfree,dat,P,[.02,0],J,h,limit);observed=z is not None;v0=dict(name=name,expected=expected,observed=observed,pass_=bool(observed==expected),correction_limit_N=limit)
 if z:
  v0.update(impulse_Ns=z['imp'].tolist(),gap_m=z['gap'].tolist(),correction_N=z['correction'].tolist(),max_tangent_work_J=z['diag']['max_tangent_work_J'],correction_max_N=z['diag']['correction_max_N']);v0['pass_'] &= bool(np.max(np.abs(z['correction']))<=limit+1e-9 and z['diag']['max_tangent_work_J']<=1e-8 and z['gap'][0]>0 and abs(z['imp'][1])<1e-8)
  if name=='exact_static':v0['pass_'] &= abs(z['imp'][4]-3*9.81*h)<1e-8
 rows.append(v0)
print(rows);(D/'R13-CONTROLS.json').write_text(json.dumps(dict(scope='independent point-mass fixture; not body or measured force',controls=rows),indent=2,default=lambda x:x.item())+'\n')
