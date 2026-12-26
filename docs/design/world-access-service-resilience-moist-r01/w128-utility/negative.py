import json,tempfile,copy
from pathlib import Path
from audit import check
D=json.load(open('w128-utility/clinic-reserve/utility-scenarios.json'))
mutations=[
 ('capacity inflation',lambda d:d['network']['N18-U04'].__setitem__('power_source_capacity_kw',1e9)),
 ('ledger corruption',lambda d:d['scenarios'][0]['hubs'][0]['slots'][40].__setitem__('power_source_draw_kw',0)),
 ('duplicate connection current',lambda d:d['scenarios'][0]['hubs'][0]['slots'][40]['branch_power_kw'].__setitem__(next(iter(d['scenarios'][0]['hubs'][0]['slots'][40]['branch_power_kw'])),0)),
 ('tampered reserve',lambda d:d['scenarios'][2]['hubs'][0]['slots'][40].__setitem__('clinic_future_reserve_target_l',0)),
 ('water lost',lambda d:d['scenarios'][0]['hubs'][0]['slots'][40].__setitem__('water_storage_end_l',0)),
]
out={}
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp)/'modified.json'
 for name,mut in mutations:
  d=copy.deepcopy(D);mut(d);p.write_text(json.dumps(d))
  try:check(p)
  except AssertionError as e:out[name]=str(e);continue
  raise AssertionError(f'undetected {name}')
Path('w128-utility/negative-tests.json').write_text(json.dumps(out,indent=2))
print(len(out),'negative mutations rejected')
