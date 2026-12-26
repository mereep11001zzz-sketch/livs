"""Independent NumPy re-read of actual source and archived moist outputs.
No import of moist.py or tests.py: independently decode energy, partial pressure,
water and origin tag, source geometry and phase-equilibrium constraints.
"""
import numpy as np,json,hashlib
from pathlib import Path
P=Path(__file__).resolve().parent
review=json.loads((P/'review.json').read_text())
src=P.parent/'w124-air-growth/wall-traces.npz';src_data=np.load(src)
out=np.load(P/'bridge-fields.npz');C=review['constants'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(src)==review['checks'][-1]['source_archive_sha256']
assert sha(P/'bridge-fields.npz')==review['bridge_fields_sha256']
assert sha(P/'moist.py')==review['source_sha256']
def sat_density(T):
    phase_c=np.where(T>=C['T0'],C['CL'],C['CI']);latent=np.where(T>=C['T0'],C['LV0'],C['LS0']);dc=C['CPV']-phase_c
    return C['ET']*np.exp((latent-dc*C['T0'])/C['RV']*(1/C['T0']-1/T)+dc/C['RV']*np.log(T/C['T0']))/(C['RV']*T)
def check_rel(A,B,scale=1):
    return float(np.max(abs(A-B)/np.maximum(scale,abs(A))))
results=[]
for r in review['bridge']:
    key=r['source'];case=r['case'];state=src_data[key];fields=out[key+'_'+case]
    rd0,mx,mz,E,tag=np.moveaxis(state,-1,0)
    T,v,l,i,p,RH,eb,ea,tag_dry=np.moveaxis(fields,-1,0)
    nz,nx=rd0.shape;dx=r['dx_m'];dz=r['dz_m'];z=(np.arange(nz)+.5)[:,None]*dz
    ke0=.5*(mx*mx+mz*mz)/rd0;u0=E-ke0-rd0*9.81*z;t0=u0/(rd0*C['CVD']);p0=rd0*C['RD']*t0
    factor=.5 if case=='injected_RH50' else 1.5
    water=factor*sat_density(t0)
    rd=rd0-water if case=='replace_same_density_pressure' else rd0
    t_before=p0/(rd*C['RD']+water*C['RV']) if case=='replace_same_density_pressure' else t0
    M=rd+water;K=ke0*M/rd0;G=M*9.81*z
    deltaT=T-C['T0']; dT=t_before-C['T0']
    # Direct sum of phase internal energies and kinetic/potential, no root-solver calls.
    ie=rd*C['CVD']*deltaT+v*(C['UV0']+C['CVV']*deltaT)+l*C['CL']*deltaT+i*(-C['LF0']+C['CI']*deltaT)
    be=rd*C['CVD']*dT+water*(C['UV0']+C['CVV']*dT)+K+G
    prest=(rd*C['RD']+v*C['RV'])*T
    RHcheck=v/sat_density(T)
    escale=np.maximum.reduce([np.ones_like(E),abs(be),M*C['CVD']*T,water*C['UV0']])
    errs=dict(water_max_abs=float(np.max(abs(v+l+i-water))),pressure_rel=check_rel(prest,p),RH_rel=check_rel(RHcheck,RH),energy_input_rel=check_rel(be,eb,escale),energy_out_rel=check_rel(ie+K+G,ea,escale),energy_closed_rel=check_rel(ie+K+G,be,escale),tag_max_abs=float(np.max(abs(tag_dry-rd*tag/rd0))),max_saturated_RH_excess=float(np.max(np.maximum(0,RH-1))),phase_violation=bool(np.any((T<C['T0']-1e-9)&(l>1e-12)) or np.any((T>C['T0']+1e-9)&(i>1e-12))),condensate_saturation_abs_error=float(np.max(abs(RH[(l+i)>1e-12]-1),initial=0.0)))
    assert max(x for x in errs.values())<1e-12
    assert np.all(v>=0) and np.all(l>=0) and np.all(i>=0) and np.all(T>0) and np.all(p>0)
    assert abs(float(l.sum()*dx*dz)-r['condensed_liquid_kg'])<1e-8
    assert abs(float(i.sum()*dx*dz)-r['condensed_ice_kg'])<1e-8
    results.append(dict(source=key,case=case,cells=T.size,**errs))
audit=dict(verified_cases=len(results),verified_cells=sum(r['cells'] for r in results),source_sha256=sha(src),bridge_sha256=sha(P/'bridge-fields.npz'),review_sha256=sha(P/'review.json'),max_errors={k:max(r[k] for r in results) for k in results[0] if k not in ('source','case','cells')},records=results)
(P/'independent-audit.json').write_text(json.dumps(audit,indent=2)+'\n')
print(json.dumps({k:v for k,v in audit.items() if k!='records'},indent=2))
