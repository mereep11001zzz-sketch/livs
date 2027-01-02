# Explicit additional diagnostic, never replaces original energy checks.
import pathlib,json
D=pathlib.Path(__file__).parent;out=[]
for n in (120,240,480):
 for c in ('move','overload','withdrawal'):
  f=D/f'ENERGY-{c}-{n}.json'
  if not f.exists():continue
  r=json.load(open(f));rows=[]
  for h in r['impacts']:
   rows.append(dict(**h,relative_palm_dissipative=h['relative_palm_impulse_work_J']<=1e-12,passive_total_kinetic_nonincrease=h['delta_kinetic_J']<=1e-12,zero_normal_velocity_at_frozen_contact=abs(h['constrained_normal_velocity_m_s'])<=1e-6,correction_energy_injection_J=max(0,h['correction_work_J'])))
  out.append(dict(n=n,case=c,impacts=rows,passive_impact_proof=False if not rows else all(h['passive_total_kinetic_nonincrease'] and h['zero_normal_velocity_at_frozen_contact'] for h in rows),prior_R24_strict_work_gate=False))
(D/'IMPACT-REVIEW.json').write_text(json.dumps(out,indent=2)+'\n');print(out,flush=True)
