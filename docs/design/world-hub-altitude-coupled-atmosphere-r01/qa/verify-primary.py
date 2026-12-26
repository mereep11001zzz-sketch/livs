import json,hashlib,numpy as np
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'w120-sphere'
j=json.load(open(p/'layered-review.json'));a=np.load(p/'layered-arrays.npz')
area=a['area'];r=a['r'];R=1250000.;G=9.80665;omega=2*np.pi/86400;C2=287.05*285.
rows={}
for k in ['mountain_rest','mix','barotropic_equivalence','coupled_shear','terrain_torque']:
 u0=a[k+'_initial'];u1=a[k+'_final']
 def budget(u):
  m=u[:,:,0];water=u[:,:,4];ke=.5*np.sum(u[:,:,1:4]**2,axis=2)/m
  ax=R*np.cross(r[None],u[:,:,1:4])[:,:,2]+omega*R**2*(1-r[:,2]**2)[None]*m
  return np.stack([np.dot(m,area),np.dot(water,area),np.dot(m-water,area),np.dot(ax,area),np.dot(ke,area)],axis=1)
 b=budget(u0);c=budget(u1)
 M0=101100/G
 def free(u):
  m=u[:,:,0].sum(0); ke=.5*np.sum(u[:,:,1:4]**2,axis=2)/u[:,:,0]
  return float(np.dot(area,ke.sum(0)+C2*(m*np.log(m/M0)-m+M0)))
 row={'area_total_rel':float(abs(area.sum()/(4*np.pi*R**2)-1)),'initial_by_layer':b.tolist(),'final_by_layer':c.tolist(),'total_mass_water_dry_rel_change':((c.sum(0)-b.sum(0))/np.maximum(1,np.abs(b.sum(0))))[:3].tolist(),'absolute_axial_rel_change':float((c[:,3].sum()-b[:,3].sum())/abs(b[:,3].sum())),'kinetic_energy_relative_change':float((c[:,4].sum()-b[:,4].sum())/max(1,abs(b[:,4].sum()))),'initial_barotropic_isothermal_free_energy_J':free(u0),'final_barotropic_isothermal_free_energy_J':free(u1),'q_range':[float((u1[:,:,4]/u1[:,:,0]).min()),float((u1[:,:,4]/u1[:,:,0]).max())]}
 if k in j['results']:
  tau=sum(j['results'][k]['torque_integral_by_layer']);row['axial_ledger_relative_closure']=float(abs(c[:,3].sum()-b[:,3].sum()-tau)/abs(b[:,3].sum()))
  rec=j['results'][k]
  if 'vertical_transfer_into_layer0' in rec:
   vert=np.array(rec['vertical_transfer_into_layer0'])[[0,2,3]]
   expected=np.stack([vert,-vert]); expected[:,2]+=np.array(rec['torque_integral_by_layer'])
   inds=[0,1,3]
   row['per_layer_mass_water_axial_ledger_rel']=((c[:,inds]-b[:,inds]-expected)/np.maximum(1,np.abs(b[:,inds]))).tolist()
 rows[k]=row
out={'npz_sha_verified':hashlib.sha256((p/'layered-arrays.npz').read_bytes()).hexdigest()==j['array_sha256'],'passed':j['passed'],'count':j['count'],'failed':[(k,v['metric']) for k,v in j['tests'].items() if not v['pass']],'independent_actual_array_budgets':rows,'source_review_results':j['results']}
(Path(__file__).parent/'primary-review.json').write_text(json.dumps(out,indent=2)+'\n')
print('checks',out['passed'],out['count'],out['failed'],'SHA',out['npz_sha_verified'])
for k,row in rows.items():print(k,row['total_mass_water_dry_rel_change'],row.get('axial_ledger_relative_closure'),row['kinetic_energy_relative_change'],row['initial_barotropic_isothermal_free_energy_J'],row['final_barotropic_isothermal_free_energy_J'])
