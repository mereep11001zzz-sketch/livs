import pathlib,json,numpy as np
D=pathlib.Path(__file__).parent;out=[]
def read(name):
 p=D/name
 return json.load(open(p)) if p.exists() else None
for n in (120,240,480):
 r=read(f'R24-move-{n}.json')
 if not r:continue
 A=read(f'AUDIT-move-{n}.json');E=read(f'ENERGY-move-{n}.json');L=read(f'LOAD-move-{n}.json')
 HH=[h for p in r['phases'] for h in p['history']];loaded=[h for p in r['phases'] if p['name'] in ('translate','holdMoved','returnLoaded') for h in p['history']];active=[h for h in HH if h['active']]
 prior=json.load(open(D.parents[1]/'parallel-r23/body'/f'R23-raised-{n}.json'))
 out.append(dict(n=n,steps=len(HH),completed=r['completed'],hold=r['hold_pass'],terminal=r['terminal_pass'],exact_prior=r['initial_q']==prior['endpoint'] and r['initial_v']==prior['velocity'],events=r['events'],max_gap_m=max(max(abs(h['actual_corner_gaps_m'][i]) for i in h['mode']) for h in active),max_alignment_m=max(h['alignment_error_xz_m'] for h in loaded),loaded_N_range=[min(h['forces'][2][1] for h in loaded),max(h['forces'][2][1] for h in loaded)],feet_N_range=[min(h['forces'][0][1]+h['forces'][1][1] for h in loaded),max(h['forces'][0][1]+h['forces'][1][1] for h in loaded)],moved_corner_delta_m=np.array(r['phases'][6]['history'][-1]['actual_corner_point_m']).__sub__(r['phases'][4]['history'][-1]['actual_corner_point_m']).tolist(),q=r['endpoint'],palm=HH[-1]['palm_center'],audit=A,energy={k:v for k,v in E.items() if k!='phases'} if E else None,load={k:v for k,v in L.items() if k!='records'} if L else None))
# matched phase endpoints and all aligned samples across the full motion
ref=next((x for x in out if x['n']==480),None)
if ref:
 R=read('R24-move-480.json')
 for x in out:
  r=read(f"R24-move-{x['n']}.json");errors=[]
  for p,p0 in zip(r['phases'],R['phases']):
   ratio=480//x['n'];A=p['history'];B=p0['history'][ratio-1::ratio]
   for h,h0 in zip(A,B):
    q=np.array(h['q'])-h0['q'];errors.append([max(abs(q[:9])),max(abs(q[9:])),max(abs(np.array(h['palm_center'])-h0['palm_center']))])
  x['all_path_error_vs480']=np.max(errors,axis=0).tolist()
  delta=np.array(x['q'])-ref['q'];x['terminal_body_delta_m']=max(abs(delta[:9]));x['terminal_angular_delta_rad']=max(abs(delta[9:]));x['terminal_palm_delta_m']=max(abs(np.array(x['palm'])-ref['palm']))
kinconv=bool(ref and len(out)==3 and all(x['completed'] and x['hold'] and x['terminal'] and x['exact_prior'] and x['max_gap_m']<=1e-10 and x['max_alignment_m']<=.001 and x['terminal_body_delta_m']<=.0001 and x['terminal_palm_delta_m']<=.0001 and x['terminal_angular_delta_rad']<=.001 and x['audit'] and x['audit']['strict_full_pass'] and x['load'] and x['load']['checks']==x['load']['passes'] for x in out))
if kinconv:
 kinconv=all(len(x['events'])==2 for x in out) and all(max(x['events'][i]['time_s'] for x in out)-min(x['events'][i]['time_s'] for x in out)<=.05 for i in (0,1)) and all(max(x['loaded_N_range'][j] for x in out)-min(x['loaded_N_range'][j] for x in out)<=.1 for j in (0,1))
conv=bool(kinconv and all(x['energy'] and x['energy']['checks']==x['energy']['passes'] for x in out))
energy_conv=bool(ref and len(out)==3 and all(x['energy'] for x in out) and abs(out[0]['energy']['body_energy_residual_J'])>=abs(out[1]['energy']['body_energy_residual_J'])>=abs(out[2]['energy']['body_energy_residual_J']))
neg=[]
for c in ('overload','withdrawal','unreachable'):
 r=read(f'R24-{c}-120.json')
 if r:neg.append(dict(case=c,completed=r['completed'],accepted=sum(len(p['history']) for p in r['phases']),prefix_exact=r['phases'][:7]==read('R24-move-120.json')['phases'][:7] if r['phases'] else None,reason=r['phases'][-1]['first_fail'] if r['phases'] else r.get('detail')))
result=dict(rows=out,convergence_prior_gates=kinconv,strict_new_work_gate=conv,energy_residual_decreasing=energy_conv,classified_contact_work=read("CONTACT-WORK-AUDIT.json"),stage_kinematics=read("STAGE-KINEMATIC-AUDIT.json"),stage_wrenches=read("STAGE-WRENCH-AUDIT.json"),negative=neg,controls=read('R24-CONTROLS.json'),actual_human=0,actual_same_Liv=0,production_authorization=False)
(D/'TRACK-SUMMARY.json').write_text(json.dumps(result,indent=2,default=lambda x:x.item())+'\n')
print([(x['n'],x['completed'],x['hold'],x['terminal'],x['max_alignment_m'],x.get('all_path_error_vs480'),x['energy'] and x['energy']['body_energy_residual_J']) for x in out],kinconv,conv,energy_conv)
