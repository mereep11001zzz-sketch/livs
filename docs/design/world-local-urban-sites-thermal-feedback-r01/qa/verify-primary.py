import sys,json,hashlib,numpy as np
from pathlib import Path
root=Path(__file__).resolve().parents[1]/'w121-sphere';j=json.load(open(root/'energy-review.json'));a=np.load(root/'energy-arrays.npz')
sys.path.insert(0,str(root));from energy import *
area=a['area'];r=a['r'];m=EnergyMesh(2);assert np.array_equal(m.r,r)
def integrate(X):
 b=np.einsum('n,knf->f',area,X);b[3]*=R;return b
def parts(X,rot):
 kk=np.stack([m.decode_energy(x,rot)[3] for x in X]);T=np.stack([m.decode_energy(x,rot)[2] for x in X]);ee=X[:,:,4]-kk
 return float(np.dot(area,kk.sum(0))),float(np.dot(area,ee.sum(0))),T
results={}
for name,rot in [('uniform_rest',1),('thermal_pressure',0),('mix',1),('coupled_forced',1)]:
 A=a[name+'_initial'];B=a[name+'_final'];I=integrate(A);F=integrate(B);I1=I.copy();row=j['results'].get(name,{})
 heat=row.get('external_heat_J',0);I1[4]+=heat
 scale=np.maximum(1,np.abs(I1));scale[3]=max(abs(I1[3]),R*I1[0]*300)
 k0,e0,T0=parts(A,rot);k1,e1,T1=parts(B,rot)
 results[name]={'integrated_initial':I.tolist(),'integrated_final':F.tolist(),'relative_mass_water_A_energy_ledger_error':((F-I1)/scale)[[0,2,3,4]].tolist(),'relative_dry_error':float(((F[0]-F[2])-(I[0]-I[2]))/(I[0]-I[2])),'kinetic_energy_delta_J':k1-k0,'internal_energy_delta_J':e1-e0,'T_final_range_K':[float(T1.min()),float(T1.max())],'T_initial_range_K':[float(T0.min()),float(T0.max())],'min_mass':float(B[:,:,0].min()),'q_final_range':[float((B[:,:,2]/B[:,:,0]).min()),float((B[:,:,2]/B[:,:,0]).max())]}
 if name=='mix':
  h=j['results']['pure_vertical_mix']['analytic_return_J'];results[name]['independent_mixing_heat_rel_error']=[float(abs(k0-k1-h)/h),float(abs(e1-e0-h)/h)]
out={'npz_sha_verified':hashlib.sha256((root/'energy-arrays.npz').read_bytes()).hexdigest()==j['array_sha256'],'primary_passed':j['passed'],'primary_count':j['count'],'primary_fails':[(k,v['metric']) for k,v in j['tests'].items() if not v['pass']],'independent_arrays':results,'source_hashes':{p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in ('energy.py','sphere.py','axial.py','run.py')},'primary_acoustic_results':j['results']['acoustic']}
(Path(__file__).parent/'primary-review.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
