from audit import *
out=[]
for p in sorted(O22.glob('R22-*.json')):
 if 'partial' in p.name:continue
 r=json.load(open(p))
 if not isinstance(r,dict) or not r.get('phases'):continue
 h=[x for ph in r['phases'] for x in ph['history']];q=np.array(r['initial_q']);sample_caps=[];plane_lowers=[];point_error=[];active=0;point_drift=[];foot_drift=[]
 for x in h:
  q1=np.array(x['q']);sample_caps.extend(g['clearance_m'] for g in x['geometry']);pl,lower=plane(q,q1);plane_lowers.append(lower);foot_drift.append(float(np.max(abs(q1[3:9]-np.array(r['initial_q'])[3:9]))))
  if x['active']:active+=1;point_error.append(x['alignment_error_xz_m']);point_drift.append(float(np.max(abs((palm15(q1)[3][x['mode']]-palm15(q)[3][x['mode']])[:,[0,2]]))))
  q=q1
 A=O22/f"AUDIT-{r['case']}-{r['n']}.json";audit=json.load(open(A)) if A.exists() else None
 out.append(dict(case=r['case'],n=r['n'],accepted_samples=len(h),active_samples=active,minimum_sample_capsule_clearance_m=min(sample_caps) if sample_caps else None,minimum_unsplit_plane_lower_bound_m=min(plane_lowers) if plane_lowers else None,maximum_active_point_alignment_xz_m=max(point_error) if point_error else None,maximum_active_point_step_tangent_m=max(point_drift) if point_drift else None,max_ankle_displacement_m=max(foot_drift) if foot_drift else None,verified_continuous_intervals=audit['continuous_intervals'] if audit else None,continuous_certificate_pass=bool(audit and all(x['name']!='continuous furniture geometry' for x in audit['failed'])),scope='sampled capsule clearance, per-step unsplit analytical corner-plane lower bound; full furniture certificate may subdivide'))
(O22/'R22-CLEARANCE-REPORT.json').write_text(json.dumps(out,indent=2)+'\n');print(out,flush=True)
