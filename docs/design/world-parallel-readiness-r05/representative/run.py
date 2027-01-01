import json, pathlib, hashlib, math
import numpy as np
from scipy.optimize import brentq
D=pathlib.Path(__file__).resolve().parent; P=D.parents[1]/'parallel-r04'
M=json.loads((P/'PUBLICATION-MANIFEST.json').read_text()); idx={r['path']:r for r in M['files']}
paths=['strict-refined-results.json','continuous-results.json','child-step-results.json','manipulation-results.json','ANTHROPOMETRY-RESULTS.json','NHANES-SOURCE-LOCK.json','r01-input.json','TRACK-SUMMARY.json','evaluate.py']
lock=[]
for n in paths:
 f=P/'representative'/n; r=idx['representative/'+n]; h=hashlib.sha256(f.read_bytes()).hexdigest()
 assert h==r['sha256']==hashlib.sha256((P/'readback/restored/representative'/n).read_bytes()).hexdigest()
 lock.append({'path':'representative/'+n,'sha256':h,'bytes':r['bytes']})
(D/'SOURCE-LOCK.json').write_text(json.dumps({'fixed_parent_commit':'e1c56935c52aa40f9d3018268b344683ff399583','files':lock},indent=2)+'\n')
import sys
sys.path.insert(0,str(P/'representative'))
import evaluate as E
def read(n):return json.loads((P/'representative'/n).read_text())
R=read('strict-refined-results.json'); C=read('continuous-results.json'); S=read('child-step-results.json')
weights=np.array([.58,.25,.13,.04]); g=9.81
def calc(r,T,N,ws=weights):
 p=E.P[r['profile']]; pa=E.params(p); s=r['result']['samples'];H0=np.array(s[0]['joints']['H']); A=np.array(s[0]['joints']['A']); H1=np.array(s[-1]['joints']['H']); tilt=math.radians(s[0]['tilt_deg']); power=r['result']['power']
 t=np.linspace(0,1,N); q=10*t**3-15*t**4+6*t**5
 # same geometric path, quintic temporal ramp. Point masses at prior proxy segments' midpoint; no measured inertia.
 H=H0+(H1-H0)*q[:,None]; Q=H+pa['torso']*np.array([np.sin(tilt*(1-q)**power),np.cos(tilt*(1-q)**power)]).T
 K=np.array([E.kneeIK(h,A,pa['l1'],pa['l2']) for h in H]); AA=np.broadcast_to(A,H.shape)
 X=np.stack([(H+Q)/2,(H+K)/2,(K+AA)/2,AA],axis=1)
 dt=T/(N-1); V=np.gradient(X,dt,axis=0,edge_order=2); acc=np.gradient(V,dt,axis=0,edge_order=2)
 # interior only; endpoints analytical rest because q'(0,1)=q''(0,1)=0, power=1 here
 assert power==1
 acc[[0,-1]]=0
 F=acc+np.array([0,g]); F*=p['mass']*ws[None,:,None]
 net=F.sum(axis=1); moment=np.sum(X[:,:,0]*F[:,:,1]-X[:,:,1]*F[:,:,0],axis=1)
 fy=net[:,1]; cop=np.divide(moment,fy,out=np.zeros_like(fy),where=abs(fy)>1e-9)
 lo=A[0]-.25*pa['foot_l']; hi=A[0]+.75*pa['foot_l']; margin=np.minimum(cop-lo,hi-cop)
 mu=np.abs(net[:,0])/np.maximum(fy,1e-15)
 # joint torque per symmetric leg, torso load split equally; inferred point masses not anatomical torque.
 def tor(j,inds): return np.sum((X[:,inds,0]-j[:,None,0])*F[:,inds,1]-(X[:,inds,1]-j[:,None,1])*F[:,inds,0],axis=1)
 tauH=tor(H,[0])/2; tauK=tor(K,[0,1])/2; tauA=tor(AA,[0,1,2])/2
 # total Newton force and moment closure using a physically feasible contact resultant at COP
 err=np.max(np.abs(cop*fy-moment))
 o={'T_s':T,'samples':N,'min_normal_N':float(fy.min()),'max_normal_N':float(fy.max()),'min_COP_margin_m':float(margin.min()),'max_required_mu':float(mu.max()) if fy.min()>0 else None,'max_hip_Nm_per_leg':float(np.max(abs(tauH))),'max_knee_Nm_per_leg':float(np.max(abs(tauK))),'max_ankle_Nm_per_leg':float(np.max(abs(tauA))),'moment_residual_Nm':float(err),'necessary_contact_pass_mu_0p4':bool(fy.min()>0 and margin.min()>=0 and mu.max()<=.4)}
 return o,dict(t_s=(t*T).tolist(),cop_m=cop.tolist(),normal_N=fy.tolist(),horizontal_N=net[:,0].tolist(),margin_m=margin.tolist(),tau_hip_Nm=tauH.tolist(),tau_knee_Nm=tauK.tolist(),tau_ankle_Nm=tauA.tolist())
rows=[]; trajectories={}
for r in R['rows']:
 if r['result']['status']!='SAMPLED_PROXY_PASS':continue
 trials=[]
 for T in [.25,.5,1.,2.,4.,6.,8.]:
  a,_=calc(r,T,401);b,trace=calc(r,T,801); c,_=calc(r,T,1601)
  b['refinement_801_1601_margin_delta_m']=abs(b['min_COP_margin_m']-c['min_COP_margin_m']); b['refinement_force_delta_N']=abs(b['max_normal_N']-c['max_normal_N']);b['fine']=c
  trials.append(b)
  if T==1.:trajectories[r['seat']]=trace
 # mass distribution sensitivity (not measured): transfer 5% body mass between torso and thigh
 sens=[]
 for ws in [weights+np.array([-.05,.05,0,0]),weights,weights+np.array([.05,-.05,0,0])]:
  a,_=calc(r,1,801,ws);sens.append({'weights':ws.tolist(),'result':a})
 cert=next(x['results'][-1]['time']['min_certified_lower_m'] for x in C['rows'] if x['seat']==r['seat'])
 rows.append({'seat':r['seat'],'profile':r['profile'],'trials':trials,'mass_dist_sensitivity_1s':sens,'prior_certified_lower_m':cert,'prior_clearance_budget_m':cert+.001,'uncertainty_sensitivity':[{'hypothetical_geometry_error_m':x,'within_prior_clearance_budget':bool(x<=cert+.001)} for x in [0,.0001,.001,.005]],'actual_motion':False})
# child endpoint-only 3D asymmetric proxy: hip and shoulder shift, each leg length sphere intersection,
# solve pelvis location satisfying single support COM x,z and both reach. No collision/gait claim.
child=[]
for r in S['rows']:
 p=E.P[r['profile']]; pa=E.params(p); A=np.array(r['r03_ankle']); H=np.array(r['r03_standing_H']); target=np.array(r['forward_ankle_target']); lat=pa['lat']; l1,l2=pa['l1'],pa['l2']; maxleg=l1+l2
 # stance ankle at +lat, swing at -lat, body translation z applies both hip points.
 candidates=[]
 for dx in np.linspace(0,.15,31):
  for dy in np.linspace(-.12,0,25):
   for dz in np.linspace(0,.1,21):
    hh=np.array([H[0]+dx,H[1]+dy,dz]); arms=[]
    for az,ank in [(lat,A),(-lat,target)]:
     hip=hh+[0,0,az]; aa=np.array([ank[0],ank[1],az]); d=np.linalg.norm(aa-hip)
     if not abs(l1-l2)<d<maxleg:break
     e=(aa-hip)/d; v=np.array([1.,0,0]); v-=e*np.dot(v,e);nv=np.linalg.norm(v)
     if nv < 1e-12:break
     v/=nv
     axial=(l1*l1-l2*l2+d*d)/(2*d); kk=hip+axial*e+math.sqrt(l1*l1-axial*axial)*v
     arms.append((hip,kk,aa))
    if len(arms)!=2:continue
    torso=hh+[0,pa['torso']/2,0]; com=.58*torso
    for hip,k,a in arms:com+=.125*(hip+k)/2+.065*(k+a)/2+.02*a
    xlo=A[0]-.25*pa['foot_l']; xhi=A[0]+.75*pa['foot_l']; zlo=lat-pa['foot_w']/2; zhi=lat+pa['foot_w']/2
    margin=min(com[0]-xlo,xhi-com[0],com[2]-zlo,zhi-com[2]); 
    if margin>=0:candidates.append((float(np.linalg.norm([dx,dy,dz])),hh.tolist(),com.tolist(),float(margin),[(float(np.linalg.norm(k-hip)),float(np.linalg.norm(a-k))) for hip,k,a in arms]))
 best=min(candidates) if candidates else None
 child.append({'seat':r['seat'],'fixed_hip_control':r['fixed_hip_target_IK'],'symmetric_COM_control':r['single_foot_statically_supported'],'endpoint_candidate_count':len(candidates),'minimum_body_shift_m':best[0] if best else None,'hip_xyz':best[1] if best else None,'com_xyz':best[2] if best else None,'stance_polygon_margin_m':best[3] if best else None,'links_m':best[4] if best else None,'actual_step_off':False,'status':'ENDPOINT_ONLY_NO_COLLISION_NO_GAIT' if best else 'NO_ENDPOINT'})
# two contact pinch normal load, aligned vertical, ideal symmetric grip; no real hand.
ut=[]
for mass in [.02,.04,.06]:
 for friction in [.1,.3,.5,.8]:
  for accel in [0,1,3]:
   required=mass*(g+accel)/(2*friction)
   ut.append({'mass_kg_proxy':mass,'mu_proxy':friction,'vertical_acceleration_m_s2_proxy':accel,'required_normal_per_contact_N':required,'at_0p9_required_slips':2*friction*.9*required<mass*(g+accel),'at_1p1_required_balances':2*friction*1.1*required>=mass*(g+accel),'measured_grip':False})
out={'scope':'point mass reaction and necessary support conditions only; no measured joint centers/inertia/soft tissue/forces/time; not actual human dynamics','weights_prior_static_proxy':weights.tolist(),'adult':rows,'child':child,'utensil':ut,'actual_body_actions':0,'production_authorization':False}
(D/'PHYSICAL-CANDIDATES.json').write_text(json.dumps(out,indent=2)+'\n')
(D/'TRAJECTORIES.json').write_text(json.dumps(trajectories,separators=(',',':'))+'\n')
for r in rows: print(r['seat'],[(x['T_s'],x['necessary_contact_pass_mu_0p4'],round(x['min_COP_margin_m'],4),round(x['max_required_mu'],3) if x['max_required_mu'] is not None else None) for x in r['trials']])
print('child',child)
