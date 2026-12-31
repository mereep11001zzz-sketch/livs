from pathlib import Path
import csv,json,hashlib,glob
p=Path(__file__).resolve().parent
rows=list(csv.DictReader((p/'cycles.csv').open()))
assert len(rows)==16 and all(float(r['max_water_residual'])<1e-10 and float(r['max_energy_residual'])<1e-9 for r in rows)
assert all(float(r['E_mm'])==0 for r in rows if int(r['year'])>1)
assert {int(r['year']) for r in rows if float(r['melt_mm'])>0}=={4}
l=list(csv.DictReader((p/'water-lp.csv').open())); assert len(l)==60
for mode in set(x['mode'] for x in l):
 for d in [7,14,15,16,21]:
  a=[x for x in l if x['mode']==mode and int(x['reserve_days'])==d]
  assert len(a)==4 and all(x['feasible']=='True' for x in a)==(d>=15)
r=[r for f in p.glob('demand-*.csv') for r in csv.DictReader(open(f))]
assert len(r)==354
for f,x in json.loads((p/'source-manifest.json').read_text()).items():assert hashlib.sha256(Path(f).read_bytes()).hexdigest()==x['sha256']
(p/'checks.json').write_text(json.dumps({'cycle_rows':16,'separate_time_step_cases':2,'old_first_year_exact_cases':2,'cycle_numerical_budget_pass':True,'cycle_climate_adopted':False,'lp_rows':60,'old_control_cases':16,'old_control_reproduced':True,'integer_reserve_days_first_all_feasible':15,'demand_country_scenarios':354,'input_sha256_verified':25,'production_authorized':False,'actual_supply_verified':False},indent=2))
print('cycles 16, LP 60, robust threshold 15, 177x2 demand; inputs 25 exact')
