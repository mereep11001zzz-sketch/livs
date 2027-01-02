from solver import *
rows=[];met=[]
def ck(n,l,e,b=1e-8):rows.append(dict(n=n,test=l,error=float(e),limit=b,pass_=bool(e<=b)))
for n in (120,240,480):
 q=np.array(END19[n]['endpoint']);v=np.array(END19[n]['velocity']);ck(n,'exact original mass',abs(kin14(q)[3].sum()-32),1e-12)
 for th in (-.25,.25,-.4,.4):
  z=edge_target(q,th,.8,0);c,R,cc,low=palm(z);ids=edge_local(th);other=[k for k in range(4) if k not in ids];M,b,dd=dyn14(z,np.zeros(14));P,J,G,inside=contact20(z,dd);wr=arm_kin(z[:13],0)[2]
  ck(n,'analytical lower edge height',np.max(abs(low[ids,1]-.7)),1e-12);ck(n,'analytical upper edge clearance',np.max(abs(low[other,1]-.7-2*HAND_HALF[0]*abs(np.sin(th)))),1e-12)
  for f in ([0,8,0],[1,8,-.5]):
   f=np.array(f)/2;forces=np.zeros((4,3));forces[ids]=f;tau=np.sum(J[24:,13]*forces.ravel());expected=np.cross(low[ids]-wr,forces[ids]).sum(0)[2];ck(n,'finite edge exact wrist moment',abs(tau-expected));
   # Analytical edge torque about palm center (x,y coordinates, Fz does not contribute).
   x=low[ids[0],0]-c[0];y=low[ids[0],1]-c[1];tc=np.cross(low[ids]-c,forces[ids]).sum(0)[2];ck(n,'finite edge COM torque',abs(tc-(x*f[1]-y*f[0])*2),1e-12)
  # A contact force at upper edge with same tilt violates complementarity. Negative control.
  ck(n,'upper edge no contact negative',int(np.any(abs(low[other,1]-.7)<=1e-10)),0)
  # Two edge points at z ±.025, 8N sum; center about z=0 => x-moment bound 0.2Nm.
  for tau in (-.2,0,.2,.3):
   f=linprog([0,0],A_eq=[[1,1],[.025,-.025]],b_eq=[8,tau],bounds=[(0,None)]*2,method='highs');ck(n,'edge load distribution independent feasibility',int(f.success!=(abs(tau)<=.2+1e-12)),0)
  met.append(dict(n=n,theta_rad=th,edge=ids,lower_gap_m=float(low[ids[0],1]-.7),upper_gap_m=float(low[other[0],1]-.7),wrist_inertia=float(M[13,13]),min_eigen=float(np.linalg.eigvalsh(M).min())))
(O20/'R20-CONTROLS.json').write_text(json.dumps(dict(checks=rows,metrics=met),indent=2)+'\n');print(sum(x['pass_'] for x in rows),len(rows),met[0],flush=True)
