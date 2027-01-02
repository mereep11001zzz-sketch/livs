from model import *
import sys
n=int(sys.argv[1]);r=json.load(open(OUT18/f'R18-strict-{n}.json'));q=np.array(r['initial_q']);v=np.array(r['initial_v']);rows=[];checks=[]
for ph in r['phases']:
 dt=ph['duration_s']/n
 for h in ph['history']:
  q1=np.array(h['q']);v1=np.array(h['v'])
  if h['k'] in set(np.linspace(0,len(ph['history'])-1,9,dtype=int).tolist()):
   M,b,dat=dyn13(q,v);a=(v1-v)/dt;F,N,_=net(dat,a)
   z=v.copy();z[9:]=0;aa=a.copy();aa[9:]=0;M0,b0,dat0=dyn13(q,z);F0,N0,_=net(dat0,aa)
   # Isolation of dynamic arm motion at fixed total mass and actual body pose; NOT a second valid trajectory.
   coupling=M[:9,9:]@a[9:];rows.append(dict(phase=ph['name'],k=h['k'],arm_inertial_generalized_coupling_N=coupling.tolist(),actual_net_force_N=F.tolist(),frozen_arm_velocity_acceleration_force_N=F0.tolist(),difference_N=(F-F0).tolist(),moment_difference_Nm=(N-N0).tolist()))
   checks.append(np.max(abs(F-np.array(h['net_force_N'])))<1e-5)
   checks.append(np.max(abs(N-np.array(h['net_moment_Nm'])))<1e-5)
  q,v=q1,v1
out=dict(n=n,checks=len(checks),passes=sum(bool(x) for x in checks),sample_count=len(rows),peak_arm_coupled_generalized_force_N=max(np.linalg.norm(x['arm_inertial_generalized_coupling_N']) for x in rows),peak_external_force_difference_N=max(np.linalg.norm(x['difference_N']) for x in rows),peak_external_moment_difference_Nm=max(np.linalg.norm(x['moment_difference_Nm']) for x in rows),scope='same q mass, compare actual arm v/a against frozen arm v=a=0; local force isolation, not separate valid physical dynamics',rows=rows)
(OUT18/f'COUPLING-{n}.json').write_text(json.dumps(out,indent=2,default=lambda x:x.item())+'\n');print(n,out['passes'],out['checks'],out['peak_arm_coupled_generalized_force_N'],out['peak_external_force_difference_N'],out['peak_external_moment_difference_Nm'],flush=True)
