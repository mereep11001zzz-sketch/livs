import pathlib,json,numpy as np,hashlib
D=pathlib.Path(__file__).parent
rows=[]
for P in sorted(D.glob('R17-*.json')):
 if P.name in ('R17-CONTROLS.json','R17-CHAIN-CHECK.json'):continue
 r=json.load(open(P));n=r['steps'];m=r['moving'];j=6 if m=='old' else 3;idx=1 if m=='old' else 0;last=r['phases'][-1];dw=[h for h in last['history'] if (1-(h['k']+1)/n)*last['duration_s']<=.5];side=next((p for p in r['phases'] if p['name']=='side'),None);land=next((p for p in r['phases'] if p['name']=='land'),None);prior=D.parents[1]/r['prior_file'];p=json.load(open(prior));ev=r['events'];release=[e for e in ev if e['foot']==m and e['type']=='release'];activate=[e for e in ev if e['foot']==m and e['type']=='activation'];disp=r['endpoint'][j+2]-r['initial_q'][j+2];gapmin=min(h['q'][j+1]-.04 for h in side['history']) if side and side['history'] else None
 audit=D/f'AUDIT-{r["case"]}-{n}.json';A=json.load(open(audit)) if audit.exists() else None;ja=D/f'JOINT-{r["case"]}-{n}.json';J=json.load(open(ja)) if ja.exists() else None
 check=dict(exact_link=np.array_equal(r['initial_q'],p['endpoint']) and np.array_equal(r['initial_v'],p['velocity']) and hashlib.sha256(prior.read_bytes()).hexdigest()==r['prior_sha256'],route_complete=r['completed'],balanced_terminal=r['balanced_terminal_pass'] and last['active_samples']==[n,n] and all(min(h['normal_force_N'])>=.4*32*9.81 and max(h['normal_force_N'])<=.6*32*9.81 for h in dw) and bool(dw) and max(np.max(abs(np.array(h['v']))) for h in dw)<=.001,lift_and_swing_clear=bool(side and side['completed'] and side['active_samples'][idx]==0 and gapmin>=.020),contact_released=bool(release and release[0]['phase']=='unload'),land_phase_contact=bool(activate and activate[0]['phase']=='land' and land and land['active_samples'][idx]>0),displacement=abs(disp-.10)<=.0001,zero_reset=all(e['position_reset_m']==0 for e in ev),audit=bool(A and A['checks']==A['passes'] and A['geometry']['pass_']))
 row=dict(case=r['case'],n=n,pass_=all(check.values()),checks=check,time_s=sum(x['duration_s'] for x in r['phases']),side_disp_m=disp,side_phase_end_disp_m=side['endpoint'][j+2]-r['initial_q'][j+2] if side else None,side_clearance_m=gapmin,release=release,activate=activate,extra_contact_events=max(0,len(release)+len(activate)-2),terminal_q=r['endpoint'],terminal_speed_m_s=float(np.max(abs(np.array(r['velocity'])))),dwell_speed_m_s=float(max(np.max(abs(np.array(h['v']))) for h in dw)) if dw else None,terminal_force_N=dw[-1]['normal_force_N'] if dw else None,peak_actual_speed_m_s=float(max(np.max(abs(np.array(h['v']))) for x in r['phases'] for h in x['history'])),max_correction_N=max(x['max_correction_N'] for x in r['phases']),fallbacks=sum(h.get('fallback_min_relative_force',False) for x in r['phases'] for h in x['history']),joint_audit=bool(J and J['checks']==J['passes']),sampled_joint_peak_Nm=J['sampled_max_joint_moment_Nm'] if J else None)
 rows.append(row)
selected={}
for m in ('old','new'):
 ss=[r for r in rows if r['case']==f'optimized-fast-0.25-{m}'];fine=next((r for r in ss if r['n']==480),None)
 for r in ss:r['delta_to_480_m']=float(np.max(abs(np.array(r['terminal_q'])-np.array(fine['terminal_q'])))) if fine else None
 ok=len(ss)==3 and all(r['pass_'] and r['joint_audit'] and r['delta_to_480_m']<=.0001 for r in ss)
 if ok:
  for key in ('release','activate'):
   tt=[r[key][0]['time_s'] for r in ss];ok &=max(tt)-min(tt)<=.05
 selected[m]=dict(converged=bool(ok),rows=ss)
out=dict(results=rows,selected=selected,two_step_convergence=all(x['converged'] for x in selected.values()),actual_same_Liv_physical_contact=0,actual_body_actions=0,actual_body_parts_capacity_inputs=0,production_authorization=False)
(D/'R17-CHAIN-CHECK.json').write_text(json.dumps(out,indent=2,default=lambda x:x.item())+'\n');print([(r['case'],r['n'],r['pass_'],[k for k,v in r['checks'].items() if not v],r['time_s']) for r in rows]);print('selected',out['two_step_convergence'])
