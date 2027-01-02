import pathlib,json,numpy as np
D=pathlib.Path(__file__).parent;out=[]
for n in (120,240,480):
 f=D/f'R25-move-{n}.json';e=D/f'ENERGY-move-{n}.json'
 if not f.exists() or not e.exists():continue
 r=json.load(open(f));E=json.load(open(e));p=r['phases'][0];z=E['phases'][0];assert p['name']==z['phase']=='stop'
 M=20.;T=p['duration_s'];dt=T/n;V=r['fixture']['initial_stage_velocity'];v_end=p['history'][-1]['table_next_velocity_m_s'];P=M*(v_end-V);J=sum((a['stage_drive_N']-a['palm_N'][0])*dt for a in z['rows']);expect=-M*V*(1-1/n**2)
 W=sum((a['stage_drive_N']-a['palm_N'][0])*(h['table_next_dx_m']-h['table_dx_m']) for a,h in zip(z['rows'],p['history']));K=.5*M*(v_end*v_end-V*V)
 out.append(dict(n=n,stop_duration_s=T,actual_terminal_stage_v_m_s=v_end,net_stage_impulse_Ns=J,analytic_left_rectangle_impulse_Ns=expect,analytic_exact_impulse_Ns=P,independent_impulse_error_Ns=J-expect,time_quadrature_impulse_error_Ns=J-P,drive_minus_palm_work_J=W,exact_kinetic_change_J=K,time_quadrature_work_error_J=W-K,peak_abs_drive_N=max(abs(a['stage_drive_N']) for a in z['rows']),actual_palm_normal_range_N=[min(a['palm_N'][1] for a in z['rows']),max(a['palm_N'][1] for a in z['rows'])],pass_=abs(J-expect)<=1e-10 and abs(v_end)<=1e-12))
(D/'STOP-BALANCE.json').write_text(json.dumps(out,indent=2)+'\n');print(out,flush=True)
