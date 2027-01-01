import json
from pathlib import Path
P=Path(__file__).parent;v=[]
for method,file in [('baseline','DYNAMIC-RESULTS.json'),('affine','AFFINE-RESULTS.json'),('fv','FV-RESULTS.json')]:
 for x in json.loads((P/file).read_text())['runs']:
  a=x['rest'];v.append(dict(method=method,radius=x['radius_m'],level=x['level'],height_absolute_m=a['height_absolute_m'],velocity_absolute_m_s=a['velocity_absolute_m_s'],total_energy_relative=a['energy_relative'],raw_dynamic_relative=a['energy_dynamic_relative'],dynamic_relative_valid=False,reason='exact-rest anomaly energy scale theoretically zero'))
(P/'REST-NORMALIZATION.json').write_text(json.dumps(v,indent=2)+'\n')
