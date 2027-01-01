import json,pathlib,hashlib,numpy as np
D=pathlib.Path(__file__).parent;checks=[];summary={}
def ck(name,x):checks.append(dict(name=name,pass_=bool(x)))
for name in ['R09-REFINEMENT.json','R09-MASS-CONTROLLER.json']:
 f=D/name
 if not f.exists():continue
 rows=json.loads(f.read_text());summary[name]=[]
 for r in rows:
  pre=name+str((r['lift_m'],r['total_candidate_s'],r['steps_per_phase']));ck(pre+' completed',r['completed']==(len(r['phases'])==4 and all(p['completed'] for p in r['phases'])));summary[name].append(dict(lift_m=r['lift_m'],duration_s=r['total_candidate_s'],steps=r['steps_per_phase'],completed=r['completed'],integrated_s=r['integrated_time_s'],max_tracking_error_m=max(p['max_position_error_m'] for p in r['phases']),final_velocity_m_s=float(np.linalg.norm(r['endpoint_velocity'])),first_fail=r['phases'][-1]['first_fail']))
  for p in r['phases']:
   ck(pre+p['name']+' equation',p['min_mass_eigenvalue']>0 and p['max_forward_equation_residual']<1e-7 and p['max_kinetic_energy_identity_error_J']<1e-7)
   for s in p['samples']:
    f=np.array(s['contact_forces']);pts=np.array(s['contact_points']);ck(pre+p['name']+' contact',np.max(np.abs(f.sum(0)-s['force']))<1e-5 and np.max(np.abs(np.cross(pts,f).sum(0)-s['moment']))<1e-5 and np.min(f[:,1])>=-1e-8 and np.max(np.abs(f[:,0])+np.abs(f[:,2])-.4*f[:,1])<=1e-6);ck(pre+p['name']+' both geometry',all(g['ok'] and g['lower_clearance_m']>=-.001 and g['floor_min_m']>=-1e-6 and g['foot_collision']==[] for g in s['geometry']))
summary['checks_pass']=sum(x['pass_'] for x in checks);summary['checks_total']=len(checks);(D/'ADDITIONAL-SUMMARY.json').write_text(json.dumps(summary,indent=2)+'\n');(D/'additional-verification.json').write_text(json.dumps(checks,indent=2)+'\n');print(json.dumps(summary,indent=2));assert all(x['pass_'] for x in checks)
