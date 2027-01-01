import pathlib,json,numpy as np,collections
p=pathlib.Path('.');a=json.load(open('audit-results.json'));rows=sorted([json.load(open(f)) for f in list(p.glob('parts/*.json'))+list(p.glob('batch/parts/*.json'))],key=lambda r:r['key'])
out=[]
for r in rows:
 keys=('key','case','n','B','dtcap','collision_dt','duration','collision_scheme','cohorts','representation','completed','reason','time_s','wall_s','ground_total','ground_rime','ground_rime_volume','water_relative','energy_relative','number_relative','rime_relative','rime_volume_relative')
 x={k:r[k] for k in keys if k in r}
 if r['representation']:
  d=np.array(r['closure_diagnostics']);x.update(compressions=d[0],fallback_count=d[16],fallback_mass_fraction=d[17]/max(d[2],1e-300),limited_mass_fraction=d[3]/max(d[2],1e-300),M2_ratio=d[4]/max(d[5],1e-300),MR_ratio=d[6]/max(d[7],1e-300),MV_ratio=d[8]/max(d[9],1e-300),R2_ratio=d[10]/max(d[11],1e-300),V2_ratio=d[12]/max(d[13],1e-300),RV_ratio=d[14]/max(d[15],1e-300),closure_aux=r['closure_aux'],closure_failure_reasons=r['closure_failure_reasons'])
 out.append(x)
p.joinpath('summary.json').write_text(json.dumps(out,indent=2)+'\n')
s={k:v for k,v in a.items() if k!='checks'}
s['failure_categories']=dict(collections.Counter(q['name'].rsplit('_',1)[-1] for q in a['checks'] if not q['pass_']))
s['ledger_max']={k:max(r[k+'_relative'] for r in rows) for k in ('water','energy','number','rime','rime_volume')}
p.joinpath('audit-summary.json').write_text(json.dumps(s,indent=2)+'\n')
print({k:v for k,v in s.items() if not isinstance(v,list)})
