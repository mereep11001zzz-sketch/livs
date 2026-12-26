import json
import numpy as np
from pathlib import Path
import benchmark as b
import moist125 as m
P=Path(__file__).parent
rows=json.loads((P/'results.json').read_text())['rows']
r={(x['case'],x['dx_m'],x['dt_s'],x['scheme']):x for x in rows}
checks=[]
def check(name,v):
    checks.append([name,bool(v)])
def valid(row):
    return (-1e-12<=row['min_theta']<=row['max_theta']<=1+1e-12 and row['theta_integral_residual']<1e-9 and 
        max(row['dry_water_energy_abs_residual'][:2])<1e-10 and row['dry_water_energy_abs_residual'][2]<1e-6)
check("36 unique matched cases",len(rows)==36==len(r))
check("all mixtures positivity, dry+water+energy conservation",all(map(valid,rows)))
check("all endpoint mixtures conservative phase inventory",all(abs(sum(x['truth_phase_inventory_kg_m2'])-sum(x['phase_inventory_kg_m2']))<1e-10 for x in rows))
check("no latent phase on dilute smooth manufacturer",all(x['no_phase_max']<1e-12 and abs(x['simulated_net_condensation_kg_m2'])<1e-10 for x in rows if x['case']=='dry_smooth'))
for c in b.cases:
    for dt in (.6,.3):
        check(f"{c} {dt}: MUSCL reduces L1 at each grid",all(r[c,dx,dt,'muscl']['theta_L1']<r[c,dx,dt,'upwind']['theta_L1'] for dx in (200,100,50)))
        for scheme in ('upwind','muscl'):
            check(f"{c} {dt} {scheme}: L1 strictly reduces",all(r[c,dx,dt,scheme]['theta_L1']>r[c,dx//2,dt,scheme]['theta_L1'] for dx in (200,100)))
for c in ('wet_contact','wet_smooth'):
    for dt in (.6,.3):
        check(f"{c} {dt}: MUSCL reduces artificial condensation at each grid",all(abs(r[c,dx,dt,'muscl']['numerical_condensation_kg_m2'])<abs(r[c,dx,dt,'upwind']['numerical_condensation_kg_m2']) for dx in (200,100,50)))
        check(f"{c} {dt}: residual mixing positive; NOT exact physical phase",all(r[c,dx,dt,'muscl']['numerical_condensation_kg_m2']>0 for dx in (200,100,50)))
for c,(A,B,kind) in b.cases.items():
    check(f"{c}: exact whole periodic shift",np.max(abs(b.theta_exact(32,0,kind)-b.theta_exact(32,b.L/b.SPEED,kind)))<1e-14)
    if kind=='smooth':
        vals=[b.inventory(b.phases(b.theta_exact(n,b.END,kind),A,B)[0],b.L/n) for n in (8192,16384)]
        check(f"{c}: reference subcell 8192-16384 quadrature stable",max(abs(vals[0]-vals[1]))<1e-6)
# Negative mutants for conservation and overshoot
bad=rows[0].copy();bad['dry_water_energy_abs_residual']=[0,1e-2,0]
check("reject deliberate loss of water",not valid(bad))
bad=rows[0].copy();bad['max_theta']=1.01
check("reject deliberate composition overshoot",not valid(bad))
d=json.dumps({"pass":sum(v for _,v in checks),"total":len(checks),"checks":checks},indent=2)
(P/'audit.json').write_text(d);print(d)
assert all(v for _,v in checks)
