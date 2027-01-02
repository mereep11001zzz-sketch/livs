from solver_robust import *
r=json.load(open(O21/'R21-corner-240.json'));q=np.array(r['phases'][-1]['first_fail']['q']);v=np.array(r['phases'][-1]['first_fail']['v']);base=np.array(r['initial_q']);n=240;h=2.4/n;theta=r['theta_target_rad'];roll=r['roll_target_rad'];edge=r['edge_target'];hover=point_target(base,theta,roll,.8,.015);touch=point_target(base,theta,roll,.8,-.001)
k=r['phases'][-1]['first_fail']['k'];t=k*h;rr,rv,ra=ref(t,2.4,hover,touch);M,b,dat=dyn15(q,v);des=ra+16*(rr-q)+8*(rv-v);des[3:9]=0;P,JJ,gaps,inside=contact20(q,dat);Q=M@des+b;Fsum=Q[:9].reshape(3,3).sum(0);Q[3:6]-=Fsum/2;Q[6:9]-=Fsum/2;af=np.linalg.solve(M,Q-b);vf=v+h*af
free=project20(q,M,af,vf,dat,P,JJ,gaps,h,False,[],np.zeros((4,3)),12)
print('free',free is not None, 'gap',palm15(q+h*free['vn'])[2][:,1].min()-.7 if free else None,flush=True)
for mode in ([],edge):
 d=np.zeros((4,3))
 for it in range(1,13):
  sol=project20(q,M,af,vf,dat,P,JJ,gaps,h,inside,mode,d,12)
  if sol is None:print('mode',mode,it,'no sol',flush=True);break
  vn=sol['vn'];qn=q+h*vn;c,_,cc,low=palm15(qn);print('mode',mode,it,'gap',low[:,1]-.7,'forces',sol['imp'][8:,1]/h,'tangent',np.max(abs((low-P[8:])[:,[0,2]]),axis=1),'obj',sol['objective'],'geom',all(x['ok'] for x in geom15(qn)),flush=True)
  d=low-P[8:]-h*(JJ[24:]@vn).reshape(4,3)
