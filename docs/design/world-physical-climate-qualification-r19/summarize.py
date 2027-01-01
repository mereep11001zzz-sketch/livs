import json,pathlib,numpy as np,collections
p=pathlib.Path('.');rows=sorted([json.load(open(f)) for f in list(p.glob('parts/*.json'))+list(p.glob('cohort-parts/*.json'))],key=lambda r:r['key']);a=json.load(open('audit-results.json'))
out=[]
for r in rows:
 s=np.array(r['adaptive_stats']);d=np.array(r['collision_diagnostics']);out.append({**{k:r[k] for k in ('key','case','dtcap','adaptive_tol','collision_dt','collision_scheme','cohorts','completed','reason','time_s','ground_total','wall_s','water_relative','energy_relative','number_relative','rime_relative','rime_volume_relative')},'trial_count':float(s[:,0].sum()),'accepted_count':float(s[:,1].sum()),'rejected_count':float(s[:,2].sum()),'max_accepted_indicator':float(s[:,5].max()),'raw_cross_events':float(d[1,0]),'count_available_cross_events':float(d[1,1]),'thermal_final_cross_events':float(d[1,2]),'raw_cross_liquid_mass':float(d[1,3]),'count_available_cross_liquid_mass':float(d[1,4]),'thermal_final_cross_liquid_mass':float(d[1,5]),'cross_count_fraction':float(d[1,1]/d[1,0]) if d[1,0]>0 else None,'cross_heat_fraction':float(d[1,5]/d[1,4]) if d[1,4]>0 else None})
p.joinpath('summary.json').write_text(json.dumps(out,indent=2)+'\n')
audit={k:v for k,v in a.items() if k!='checks'}
audit['failure_categories']=dict(collections.Counter(q['name'].rsplit('_',1)[-1] for q in a['checks'] if not q['pass_']))
audit['ledger_max']={k:max(x[k+'_relative'] for x in rows) for k in ('water','energy','number','rime','rime_volume')}
m=json.load(open('moment2-results.json'));audit['moment2_reconstruction_max']=max(max(x['reconstruction_max']) for x in m)
p.joinpath('audit-summary.json').write_text(json.dumps(audit,indent=2)+'\n')
print({k:v for k,v in audit.items() if not isinstance(v,list)})
