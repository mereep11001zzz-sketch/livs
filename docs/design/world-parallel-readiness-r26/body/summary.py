import pathlib,json,numpy as np
D=pathlib.Path(__file__).parent
def read(name):
 p=D/name;return json.load(open(p)) if p.exists() else None
rows=[]
for n in (120,240,480):
 r=read(f'R26-recover-{n}.json');er=read(f'R26-EVENT-{n}.json');a=read(f'AUDIT-recover-{n}.json')
 if not r or not er:continue
 e=er['event'];s=er['source'];c=next(x for x in r['choices'] if x['mode']==r['selected_mode'])['chosen'];hold=[h for h in r['history'] if h['phase']=='hold4'];last=hold[-1]
 rows.append(dict(n=n,event_time_s=s['k']*e['dt']+e['offset_s'],event_gap_m=e['gap_m'],bracket_s=e['bracket'][1]-e['bracket'][0],full_free_gap_m=e['free_full_gap_m'],normal_pre_m_s=c['normal_before'][-1],normal_post_m_s=c['normal_after'][-1],palm_impulse_Ns=c['impulses_Ns'][2][1],deltaK_J=c['deltaK_J'],closed_form_error_Ns=c['closed_form_error_Ns'],generalized_momentum_residual=c['momentum_residual'],energy_residual_J=c['energy_residual'],effective_mass_kg=1/c['effective_inverse_mass_kg_inv'],physical_impulse_gate=r['physical_impulse_gate'],reduced_completed=r['reduced_completed'],formal_completed=r['completed'],accepted_steps=len(r['history']),hold_palm_N=last['forces'][2][1],hold_feet_N=last['forces'][0][1]+last['forces'][1][1],hold_error_m=last['actual_target_error_m'],max_active_gap_m=max(max(abs(h['corner_gaps_m'][i]) for i in h['active']) for h in r['history'] if h['active']),q_endpoint=r['endpoint'],audit={k:v for k,v in a.items() if k!='records'} if a else None))
ref=next((x for x in rows if x['n']==480),None)
if ref:
 R=read('R26-recover-480.json')
 H={(h['phase'],round((h['t']+h['h'])/.005)):h for h in R['history']}
 for x in rows:
  r=read(f"R26-recover-{x['n']}.json");errs=[];peak=None;ma=-1
  for h in r['history']:
   z=H.get((h['phase'],round((h['t']+h['h'])/.005)))
   if z is None or abs((z['t']+z['h'])-(h['t']+h['h']))>1e-9:continue
   d=np.array(h['q'])-z['q'];errs.append([max(abs(d[:9])),max(abs(d[9:]))]);i=9+int(np.argmax(abs(d[9:])))
   if abs(d[i])>ma:ma=abs(d[i]);peak=dict(phase=h['phase'],phase_time_s=h['t']+h['h'],dof=i,signed_rad=float(d[i]))
  x['matched_samples']=len(errs);x['whole_window_body_angular_error']=np.max(errs,axis=0).tolist();x['peak_angular']=peak
  d=np.array(x['q_endpoint'])-ref['q_endpoint'];x['endpoint_body_angular_error']=[float(max(abs(d[:9]))),float(max(abs(d[9:])))]
  x['impulse_relative_error_vs480']=abs(x['palm_impulse_Ns']-ref['palm_impulse_Ns'])/ref['palm_impulse_Ns'];x['event_time_error_vs480_s']=abs(x['event_time_s']-ref['event_time_s'])
reduced=bool(len(rows)==3 and all(x['reduced_completed'] and x['audit'] and x['audit']['passes']==x['audit']['checks'] and abs(x['hold_palm_N']-4)<=.15 and x['max_active_gap_m']<=1e-10 and x['hold_error_m']<=.001 and x['endpoint_body_angular_error'][0]<=.0001 and x['endpoint_body_angular_error'][1]<=.001 for x in rows))
event=bool(len(rows)==3 and all(x['event_gap_m']<=1e-10 and x['bracket_s']<=1e-12 and abs(x['normal_post_m_s'])<=1e-9 and x['deltaK_J']<=0 and x['closed_form_error_Ns']<=1e-10 and x['event_time_error_vs480_s']<=.05 for x in rows))
a18=read('R26-AUGMENTED18.json');p15=read('R26-PHYSICAL15.json');negative=[]
for c in ('withdrawal','withdrawal-permanent'):
 r=read(f'R26-{c}-120.json');a=read(f'AUDIT-{c}-120.json')
 if r:negative.append(dict(case=c,reduced_completed=r['reduced_completed'],formal_completed=r['completed'],steps=len(r['history']),reason=r['reason'],reload_end_force_N=next((h['forces'][2][1] for h in reversed(r['history']) if h['phase']=='reload4'),None),audit={k:v for k,v in a.items() if k!='records'} if a else None))
old=read('../../parallel-r25/body/TRACK-SUMMARY.json')
full_path_gate=bool(len(rows)==3 and all(x['whole_window_body_angular_error'][0]<=.0001 and x['whole_window_body_angular_error'][1]<=.001 for x in rows))
result=dict(rows=rows,full_window_reference_magnitude_gate=full_path_gate,reduced_15_event_normal_gate=event,reduced_15_finite_recovery_gate=reduced,physical_15_impulse_gate=False,global_angular_physical15=p15,augmented18_instant_diagnostic=a18,augmented18_trajectory_adopted=False,negative=negative,controls=read('R26-CONTROLS.json'),r25_passive_impact_proof=old['passive_impact_proof'],r25_full_path_reference_magnitude_gate=old['full_path_reference_magnitude_gate'],r24_strict_new_work_gate=old['r24_strict_new_work_gate'],actual_human=0,actual_same_Liv=0,production_authorization=False)
(D/'TRACK-SUMMARY.json').write_text(json.dumps(result,indent=2,default=lambda x:x.item())+'\n');print([(x['n'],x['reduced_completed'],x['physical_impulse_gate'],x.get('whole_window_body_angular_error'),x['audit'] and x['audit']['body_end_residual_J']) for x in rows],event,reduced)
