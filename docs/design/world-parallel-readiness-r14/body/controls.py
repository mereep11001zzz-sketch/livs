import pathlib,json,numpy as np
D=pathlib.Path(__file__).resolve().parent;source=(D/'run.py').read_text().split('\ncases=[\n')[0]
# Marker is actual one-line cases declaration; avoid executing full trials.
source=(D/'run.py').read_text().split('\ncases=[(120,')[0];exec(compile(source,str(D/'controls.py'),'exec'))
m=np.array([2.,1.,1.]);C=np.array([[0.,.5,0.],[.1,0.,0.],[-.1,0.,0.]]);M=np.diag(np.repeat(m,3));Jc=np.zeros((3,3,9));
for i in range(3):Jc[i,:,3*i:3*i+3]=np.eye(3)
Jw=np.zeros_like(Jc);Iw=np.zeros((3,3,3));bF=m[:,None]*(-g);bN=np.zeros((3,3));dat=(C,None,Jc,Jw,Iw,m,bF,bN);J=np.eye(9)[3:9];points=[np.array([[x+offset,0,z] for x in [-.1,.1] for z in [-.05,.05]]) for offset in [.1,-.1]];h=.01;v=np.zeros(9);Q=np.array([0,19.62,0,0,-9.81,0,0,-9.81,0.]);af=np.linalg.solve(M,Q-bF.reshape(-1));vf=v+h*af;rows=[]
for name,mode,slide,lim,gap,expect in [('static_both','both-stick',0.,0.,[0,0],True),('forward_sliding','slide',.01,30.,[0,0],True),('forward_sliding_no_drive','slide',.01,0.,[0,0],False),('separated_sole','sole',0.,30.,[.02,0],True),('forced_both_when_separated','both-stick',0.,0.,[.02,0],False)]:
 z=projection14(M,af,vf,dat,points,gap,J,h,lim,mode,slide);ok=z is not None;x=dict(name=name,expected=expect,observed=ok,pass_=ok==expect,lim=lim)
 if z is not None:
  F=z['imp'].reshape(2,3);x.update(impulse_Ns=F.tolist(),gap_m=z['gap'].tolist(),correction_N=z['correction'].tolist(),diagnostics=z['diag']);x['pass_'] &= bool(z['diag']['max_tangent_work_J']<=1e-8 and z['diag']['friction_violation_Ns']<=1e-8 and np.max(np.abs(z['correction']))<=lim+1e-9)
  if name=='static_both':x['pass_'] &= abs(F[:,1].sum()-4*9.81*h)<1e-8
  if name=='forward_sliding':x['pass_'] &= abs(z['vn'][3]-.01)<1e-8 and F[0,1]>0 and abs(F[0,0]+.4*F[0,1])<1e-8 and abs(F[0,2])<1e-8 and z['diag']['max_tangent_work_J']<=1e-8
  if name=='separated_sole':x['pass_'] &= z['gap'][0]>0 and np.max(np.abs(F[0]))<1e-8
 rows.append(x)
print(rows);(D/'R14-CONTROLS.json').write_text(json.dumps(dict(scope='independent 4kg 3 point-mass contact fixture, positive/negative forward sliding and separation',controls=rows),indent=2,default=lambda x:x.item())+'\n')
