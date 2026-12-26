import json,hashlib,numpy as np
from pathlib import Path
base=Path(__file__).resolve().parents[1]
for path,name in ((base/'w119-sphere','primary-review.json'),(base/'w119-sphere-face','primary-review-face.json')):
 p=path;j=json.load(open(p/'sphere-review.json'));a=np.load(p/'sphere-arrays.npz')
 R=j['radius_m'];omega=j['omega'];C2=287.05*j['temperature_K'];M0=101100/j['gravity'];r=a['r'];area=a['area']
 def budgets(u):
  m=u[:,0];ke=.5*np.sum(u[:,1:4]**2,axis=1)/m;free=C2*(m*np.log(m/M0)-m+M0)
  return np.dot(area,np.stack([ke,ke+free,R*np.cross(r,u[:,1:4])[:,2],R*np.cross(r,u[:,1:4])[:,2]+omega*R**2*(1-r[:,2]**2)*m],axis=1))
 x=budgets(a['jet_initial']);y=budgets(a['jet_final'])
 o={'npz_sha_verified':hashlib.sha256((p/'sphere-arrays.npz').read_bytes()).hexdigest()==j['array_sha256'],'pass':j['pass'],'checks':j['checks'],'fails':[{'test':k,'metric':v['metric']} for k,v in j['tests'].items() if not v['pass']],'results':j['results'],'level3_independent_jet_energy_relative_change':dict(zip(['KE','isothermal_free_energy_plus_KE','relative_A','absolute_A'],((y-x)/x).tolist()))}
 (Path(__file__).parent/name).write_text(json.dumps(o,indent=2)+'\n')
 print(path.name,o['pass'],o['checks'],o['fails'],o['results']['rotating_jet'][-1],o['level3_independent_jet_energy_relative_change'])
