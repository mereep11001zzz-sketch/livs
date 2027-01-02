from run import *
import sys
n=int(sys.argv[1]);case=sys.argv[2];r=json.load(open(OUT17/f'R17-{case}-{n}.json'));q=np.array(r['initial_q']);v=np.array(r['initial_v']);checks=[];records=[]
def wc(F,N,P,fc,j):
 # direct balance of distal segments, with actual corner forces applied; moment translated to same joint.
 Fw=F.sum(0)-fc.sum(0);Nw=N.sum(0)-np.cross(P,fc).sum(0)-np.cross(j,Fw);return Fw,Nw
for ph in r['phases']:
 hist=ph['history'];dt=ph['duration_s']/n
 if not hist:continue
 # Keep 11 regular stations plus actual peak component acceleration, speed and external reaction.
 ids=set(np.linspace(0,len(hist)-1,11,dtype=int).tolist());prev=v.copy();accel=[]
 for h in hist:
  vv=np.array(h['v']);accel.append(np.max(abs(vv-prev))/dt);prev=vv
 ids.update([int(np.argmax(accel)),int(np.argmax([max(abs(np.array(h['v']))) for h in hist])),int(np.argmax([max(h['normal_force_N']) for h in hist]))])
 for k,h in enumerate(hist):
  qn=np.array(h['q']);vn=np.array(h['v'])
  if k in ids:
   M,b,dat=dyn9(q,v);aa=(vn-v)/dt;C,st,Jc,Jw,Iw,m,bF,bN=dat;Fi=bF+m[:,None]*np.einsum('bki,i->bk',Jc,aa);Ni=bN+np.einsum('bkl,bli,i->bk',Iw,Jw,aa)+np.cross(C,Fi);P=np.array(h['corner_points']);fc=np.array(h['corner_forces_N']);omega=Jw@v;row=dict(phase=ph['name'],k=k,time_s=(k+1)*dt,joints=[])
   checks+=[np.max(abs(Fi.sum(0)-np.array(h['net_force_N'])))<1e-5,np.max(abs(Ni.sum(0)-np.array(h['net_moment_Nm'])))<1e-5]
   for leg in (0,1):
    # bodies order old,new; actual contact corner array new,old.
    i=1+3*leg;idx=1-leg;th=st['segments'][2*leg][1];sh=st['segments'][2*leg+1][1];joint=[np.array(th[0]),np.array(sh[0]),np.array(sh[1])];Fprev=None;Nprev=None;jprev=None
    for offset in (2,1,0):
     j=joint[offset];fw,nw=wc(Fi[i+offset:i+3],Ni[i+offset:i+3],P[idx],fc[idx],j)
     if offset==2:
      fr=Fi[i+offset]-fc[idx].sum(0);nr=Ni[i+offset]-np.cross(P[idx],fc[idx]).sum(0)-np.cross(j,fr)
     else:
      fr=Fprev+Fi[i+offset];nr=Nprev+np.cross(jprev-j,Fprev)+Ni[i+offset]-np.cross(j,Fi[i+offset])
     err=float(max(np.max(abs(fr-fw)),np.max(abs(nr-nw))));checks.append(err<1e-9)
     parent=0 if offset==0 else i+offset-1;power=float(nw@(omega[i+offset]-omega[parent]))
     checks.append(bool(np.all(np.isfinite(np.r_[fw,nw,power]))))
     row['joints'].append(dict(foot=['old','new'][leg],joint=['hip','knee','ankle'][offset],force_N=fw.tolist(),moment_Nm=nw.tolist(),moment_norm_Nm=float(np.linalg.norm(nw)),relative_rotation_power_W=power,recursive_balance_residual=err))
     Fprev,Nprev,jprev=fr,nr,j
   records.append(row)
  q,v=qn,vn
# independent algebra control: static massless distal point with 100N ext up at x=.05 gives -100N and -5Nm at origin.
P=np.array([[.05,0,0]]);fc=np.array([[0.,100.,0.]]);F=np.zeros((1,3));N=np.zeros((1,3));ff,nn=wc(F,N,P,fc,np.zeros(3));checks.append(np.array_equal(ff,[0,-100,0]) and np.array_equal(nn,[0,0,-5]))
peak={}
for row in records:
 for a in row['joints']:
  label=a['foot']+'-'+a['joint'];peak[label]=max(peak.get(label,0.),a['moment_norm_Nm'])
out=dict(case=case,n=n,scope='actual integrated states sampled deterministic stations and peaks; anatomical link torque demand, not biological capacity or full-body proof',checks=len(checks),passes=sum(bool(x) for x in checks),samples=len(records),sampled_max_joint_moment_Nm=peak,records=records,measured_capacity_inputs=0)
(OUT17/f'JOINT-{case}-{n}.json').write_text(json.dumps(out,indent=2,default=lambda x:x.item())+'\n');print(case,n,out['passes'],out['checks'],peak,flush=True)
