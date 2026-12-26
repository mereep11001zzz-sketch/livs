"""Independent archive readback without invoking fluid update or phase-equilibrium root."""
from pathlib import Path
import numpy as np,json,hashlib
P=Path(__file__).resolve().parent
d=json.loads((P/'review.json').read_text());z=np.load(P/'traces.npz')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(P/'traces.npz')==d['trace_sha256'] and all(sha(P/k)==v for k,v in d['source_sha256'].items())
RD=287.05;CPD=1004.;CVD=CPD-RD;RV=461.5;CPV=1850.;CVV=CPV-RV;CL=4186.;CI=2106.;T0=273.16;LV0=2.5008e6;LF0=333550.;G=9.81;ET=611.657
def rsat(T):
    cp=np.where(T>=T0,CL,CI);L0=np.where(T>=T0,LV0,LV0+LF0);dc=CPV-cp
    return ET*np.exp((L0-dc*T0)/RV*(1/T0-1/T)+dc/RV*np.log(T/T0))/(RV*T)
checks=[]
for r in d['moist_runs']:
    key=r['key'];nz=r['nz'];nx=r['nx'];zz=(np.arange(nz)+.5)*1600/nz;dA=3200/nx*1600/nz
    for name in ['initial','end']:
        U=z[key+'_'+name];phase=z[key+'_'+name+'_phase'];T=z[key+'_'+name+'_T'];p=z[key+'_'+name+'_p']
        M,mx,mz,E,Q,W=np.moveaxis(U,-1,0);dry,v,l,i=np.moveaxis(phase,-1,0)
        dT=T-T0
        I=dry*CVD*T+v*(LV0-RV*T0+CVV*dT)+l*CL*dT+i*(-LF0+CI*dT)
        expected=I+.5*(mx*mx+mz*mz)/M+M*G*zz[:,None]
        pp=(dry*RD+v*RV)*T;sat=rsat(T)
        err=dict(M=float(np.max(abs(phase.sum(-1)-M))),W=float(np.max(abs(v+l+i-W))),dry=float(np.max(abs(dry-(M-W)))),p_relative=float(np.max(abs(pp-p)/p)),E_relative=float(np.max(abs(expected-E)/np.maximum(1,abs(E)))),maxRH=float(np.max(v/sat)),condensed_sat_abs=float(np.max(np.where(l+i>1e-10,abs(v-sat),0.))),phase_nonnegative=bool(phase.min()>=0))
        assert err['M']<1e-12 and err['W']<1e-12 and err['dry']<1e-12 and err['p_relative']<1e-12 and err['E_relative']<1e-11 and err['maxRH']<=1+1e-12 and err['condensed_sat_abs']<1e-10 and err['phase_nonnegative']
        checks.append(dict(key=key,name=name,**err))
    a=z[key+'_initial'];b=z[key+'_end']
    qa=lambda U:np.array([U[...,0].sum(),(U[...,0]-U[...,5]).sum(),U[...,5].sum(),U[...,3].sum(),U[...,4].sum()])*dA
    initial=qa(a);end=qa(b);assert np.max(abs(initial-end)/np.maximum(1,abs(initial)))<1e-12
    s=z[key+'_series'];assert np.max(abs(s[:,4]+s[:,5]+s[:,6]-s[:,3]))<1e-7
    # Global phase conversion difference equals vapor change in absence of boundary mass.
    assert abs(s[-1,4]-s[0,4]-(s[-1,12]-s[-1,11]))<1e-6
assert np.array_equal(z['dry_final'][...,:5],z['dry_B_final']) and np.all(z['dry_final'][...,5]==0)
result={'source_hash_verified':True,'archive_hash_verified':True,'state_checks':checks,'dry_exact_match':True}
(P/'independent-audit.json').write_text(json.dumps(result,indent=2)+'\n')
print('independent readback',len(checks),'moist states and exact dry limit')
