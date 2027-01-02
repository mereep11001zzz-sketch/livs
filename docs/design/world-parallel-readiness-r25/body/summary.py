import pathlib,json,numpy as np,glob
D=pathlib.Path(__file__).parent;out=[]
def read(n):
 p=D/n;return json.load(open(p)) if p.exists() else None
for n in (120,240,480):
 r=read(f'R25-move-{n}.json')
 if not r:continue
 A=read(f'AUDIT-move-{n}.json');L=read(f'LOAD-move-{n}.json');E=read(f'ENERGY-move-{n}.json');HH=[h for p in r['phases'] for h in p['history']];active=[h for h in HH if h['active']];selected=[h for p in r['phases'] if p['name'] in ('stop','holdStop','hold4','returnLoaded') for h in p['history']];p0=next(p for p in r['phases'] if p['name']=='stop');p1=next(p for p in r['phases'] if p['name']=='hover');p2=next(p for p in r['phases'] if p['name']=='hold4')
 out.append(dict(n=n,steps=len(HH),completed=r['completed'],hold=r['hold_pass'],terminal=r['terminal_pass'],events=r['events'],max_gap_m=max(max(abs(h['actual_corner_gaps_m'][i]) for i in h['active']) for h in active),max_alignment_m=max(h['alignment_error_xz_m'] for h in selected),stage_stop_m=p0['history'][-1]['table_next_dx_m'],stage_stop_velocity=p0['history'][-1]['table_next_velocity_m_s'],hover_min_gap_m=min(h['actual_gap_min_m'] for h in p1['history']),hover_active_count=sum(bool(h['active']) for h in p1['history']),reloaded_palm_N=p2['history'][-1]['forces'][2][1],reloaded_feet_N=sum(p2['history'][-1]['forces'][i][1] for i in (0,1)),q=r['endpoint'],palm=HH[-1]['palm_center'],audit=A,load={k:v for k,v in L.items() if k!='records'} if L else None,energy={k:v for k,v in E.items() if k!='phases'} if E else None))
ref=next((x for x in out if x['n']==480),None)
if ref:
 R=read('R25-move-480.json')
 for x in out:
  r=read(f"R25-move-{x['n']}.json");delta=np.array(x['q'])-ref['q'];x['terminal_body_delta_m']=max(abs(delta[:9]));x['terminal_angular_delta_rad']=max(abs(delta[9:]));x['terminal_palm_delta_m']=max(abs(np.array(x['palm'])-ref['palm']))
  errs=[];peak=(-1.,None)
  for p,p0 in zip(r['phases'],R['phases']):
   ratio=480//x['n']
   for h,h0 in zip(p['history'],p0['history'][ratio-1::ratio]):
    q=np.array(h['q'])-h0['q'];j=9+int(np.argmax(abs(q[9:])));a=abs(q[j]);
    if a>peak[0]:peak=(a,dict(phase=p['name'],k=h['k'],dof=j,signed_error_rad=float(q[j])))
    errs.append([max(abs(q[:9])),max(abs(q[9:])),max(abs(np.array(h['palm_center'])-h0['palm_center']))])
  x['all_path_error_vs480']=np.max(errs,axis=0).tolist();x['peak_angular_location']=peak[1]
conv=bool(ref and len(out)==3 and all(x['completed'] and x['hold'] and x['terminal'] and x['max_gap_m']<=1e-10 and x['max_alignment_m']<=.001 and x['terminal_body_delta_m']<=.0001 and x['terminal_palm_delta_m']<=.0001 and x['terminal_angular_delta_rad']<=.001 and x['audit'] and x['audit']['strict_full_pass'] and x['load'] and x['load']['checks']==x['load']['passes'] and x['hover_active_count']==0 and x['hover_min_gap_m']>=.015 and abs(x['stage_stop_velocity'])<=1e-12 and len(x['events'])==3 and all(e['position_reset']==0 for e in x['events']) for x in out))
if conv:conv=all(max(x['events'][i]['time_s'] for x in out)-min(x['events'][i]['time_s'] for x in out)<=.05 for i in range(3))
energyconv=bool(len(out)==3 and all(x['energy'] for x in out) and abs(out[0]['energy']['body_energy_residual_J'])>=abs(out[1]['energy']['body_energy_residual_J'])>=abs(out[2]['energy']['body_energy_residual_J']))
neg=[]
for c in ('overload','withdrawal'):
 r=read(f'R25-{c}-120.json')
 if r:
  prefix=8 if c=='overload' else 2;neg.append(dict(case=c,accepted_steps=sum(len(p['history']) for p in r['phases']),completed=r['completed'],prefix_exact=r['phases'][:prefix]==read('R25-move-120.json')['phases'][:prefix],reason=r['phases'][-1]['first_fail']))
prior=read('../../parallel-r24/body/TRACK-SUMMARY.json') # relative from D
impact_moves=[h for x in (read('IMPACT-REVIEW.json') or []) if x['case']=='move' for h in x['impacts']]
impact_sign_consistent=bool(len(impact_moves)==3 and (all(h['delta_kinetic_J']<=0 for h in impact_moves) or all(h['delta_kinetic_J']>=0 for h in impact_moves)))
full_path_gate=bool(ref and len(out)==3 and all(x['all_path_error_vs480'][0]<=.0001 and x['all_path_error_vs480'][1]<=.001 and x['all_path_error_vs480'][2]<=.0001 for x in out))
result=dict(rows=out,full_path_reference_magnitude_gate=full_path_gate,impact_total_energy_sign_consistent=impact_sign_consistent,convergence_prior_gates=conv,energy_residual_decreasing=energyconv,stage_kinematics=read('STAGE-KINEMATIC-AUDIT.json'),impact_review=read('IMPACT-REVIEW.json'),stop_balance=read('STOP-BALANCE.json'),passive_impact_proof=False,negative=neg,r24_strict_new_work_gate=prior['strict_new_work_gate'],actual_human=0,actual_same_Liv=0,production_authorization=False)
(D/'TRACK-SUMMARY.json').write_text(json.dumps(result,indent=2,default=lambda x:x.item())+'\n')
print([(x['n'],x['completed'],x['hold'],x['terminal'],x['events'],x.get('all_path_error_vs480'),x['energy'] and x['energy']['body_energy_residual_J']) for x in out],conv,energyconv)
