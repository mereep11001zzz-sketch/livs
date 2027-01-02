import json,pathlib
D=pathlib.Path(__file__).parent;out=[]
for n in (120,240,480):
 for c in ('move','overload','withdrawal'):
  pa=D/f'R24-{c}-{n}.json';pe=D/f'ENERGY-{c}-{n}.json'
  if not pa.exists() or not pe.exists():continue
  a=json.load(open(pa));e=json.load(open(pe));prev=False;last_gap=0.;rows=[];bad=[];max_sustained=0.;lost=0.
  for p,ep in zip(a['phases'],e['phases']):
   assert p['name']==ep['phase']
   for h,E in zip(p['history'],ep['rows']):
    on=bool(h['active']);stage_work=-h['forces'][2][0]*(h['table_next_dx_m']-h['table_dx_m']);work=E['palm_work_J']+stage_work
    if on and not prev:
     # Onset can lose mechanical work as an inelastic unilateral constraint engages.
     # Require previous gap non-negative (1um existing tolerance), current actual gap within 1e-10,
     # and no positive energy injection. Original strict zero-work failed sample remains preserved.
     kind='activation';passed=work<=1e-6 and last_gap>=-1e-6 and max(abs(h['actual_corner_gaps_m'][i]) for i in h['active'])<=1e-10
     lost+=min(0.,work)
     rows.append(dict(phase=p['name'],k=h['k'],kind=kind,work_J=work,prior_gap_m=last_gap,pass_=passed))
    else:
     kind='sustained_or_free';passed=abs(work)<=1e-6;max_sustained=max(max_sustained,abs(work))
    if not passed:bad.append(dict(phase=p['name'],k=h['k'],kind=kind,work_J=work))
    prev=on;last_gap=h['actual_gap_min_m']
  out.append(dict(n=n,case=c,all_classified=not bad,activation_rows=rows,failures=bad,largest_sustained_or_free_residual_J=max_sustained,activation_dissipation_J=lost,original_strict_zero_work_failures=e['failures']))
(D/'CONTACT-WORK-AUDIT.json').write_text(json.dumps(out,indent=2)+'\n');print(out,flush=True)
