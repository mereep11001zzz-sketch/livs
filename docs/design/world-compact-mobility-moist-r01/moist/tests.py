from pathlib import Path
import numpy as np, json,hashlib
import moist as m
P=Path(__file__).resolve().parent
checks=[];cases=[];arrays={}
def check(name,ok,**kw):checks.append(dict(name=name,passed=bool(ok),**kw))
def scalar(x):return float(x)
def rel(a,b,scale=1.):return float(np.max(abs(np.asarray(a)-np.asarray(b))/np.maximum(scale,abs(np.asarray(a)))))
def audit(a):
    # Absolute and normalized residual; closure uses all 3 water phases.
    return dict(water_abs=float(np.max(abs(a['v']+a['l']+a['i']-a['w']))),energy_abs=float(np.max(abs(a['E_after']-a['E_before']))),energy_scaled=float(np.max(abs(a['E_after']-a['E_before'])/np.maximum.reduce([np.ones_like(a['w']),abs(a['E_before']),a['d']*m.CVD*a['T'],a['w']*m.UV0]))),minimum_phase_density=float(min(np.min(a[k]) for k in ['v','l','i'])),max_RH=float(np.max(a['RH'])))

def case(name,T,rh,L,I,spec):
    d=1.08;v=rh*m.rsat(T);a=m.state_adjust(d,v,L,I,T,z=1250,ux=.4,uz=.2);q=audit(a);out={k:scalar(a[k]) for k in ['T_before','T','p_before','p','RH_before','RH','v_before','v','l_before','l','i_before','i','w','E_before','E_after','residual']}
    cases.append(dict(name=name,**out,audit=q));check(name,max(q['energy_scaled'],q['water_abs'])<2e-12 and q['minimum_phase_density']>=0 and q['max_RH']<=1+1e-12 and spec(a),**out,audit=q)
case('warm supersaturated condensation',295,1.5,0,0,lambda a:a['T']>a['T_before'] and a['l']>0 and a['i']==0 and abs(a['RH']-1)<1e-12)
case('warm dry evaporation complete',300,.2,.002,0,lambda a:a['T']<a['T_before'] and a['l']==0 and a['i']==0 and a['v']>a['v_before'])
case('warm dry evaporation residual liquid',300,.65,.02,0,lambda a:a['T']<a['T_before'] and 0<a['l']<a['l_before'] and abs(a['RH']-1)<1e-12)
case('cold supersaturated deposition',250,2.0,0,0,lambda a:a['T']>a['T_before'] and a['i']>0 and a['l']==0 and abs(a['RH']-1)<1e-12)
case('cold sublimation complete',255,.2,0,.0003,lambda a:a['T']<a['T_before'] and a['l']==0 and a['i']==0 and a['v']>a['v_before'])
case('cold sublimation residual ice',250,.5,0,.01,lambda a:a['T']<a['T_before'] and a['l']==0 and 0<a['i']<a['i_before'] and abs(a['RH']-1)<1e-12)
case('cold liquid freezing on adjustment',260,1.,.005,0,lambda a:a['T']>a['T_before'] and a['l']==0 and a['i']>0)
case('warm ice melting on adjustment',285,.8,0,.003,lambda a:a['T']<a['T_before'] and a['i']==0)
# Melting plateau exact and bounded fractions including endpoints.
d=1.1; v=float(m.rsat(m.T0));c=.012;w=v+c
fs=np.linspace(0,1,17); Us=m.internal(m.T0,d,v,c*fs,c*(1-fs));q=m.equilibrium(d,w,Us)
check('triple point phase fractions by total energy at constant T',np.max(abs(q['T']-m.T0))<1e-12 and np.max(abs(q['l']-c*fs))<1e-12 and np.max(abs(q['i']-c*(1-fs)))<1e-12 and np.max(abs(q['p']-m.pressure(m.T0,d,v)))<1e-8,plateau_fractions=fs.tolist(),liquid=q['l'].tolist(),temperature=q['T'].tolist(),energy_range_J_m3=[scalar(Us[0]),scalar(Us[-1])])
# Clausius Clapeyron integrability / latent reference and phase derivative sign.
errs=[]
for phase,cp,L0,ts in [('ice',m.CI,m.LS0,np.linspace(220,270,20)),('liquid',m.CL,m.LV0,np.linspace(275,325,20))]:
    der=(np.log(m.esat(ts+.0001,phase))-np.log(m.esat(ts-.0001,phase)))/.0002
    true=(L0+(m.CPV-cp)*(ts-m.T0))/(m.RV*ts**2)
    errs.append(rel(true,der,1e-6))
    sat=m.esat(ts,phase)
    assert np.all(np.diff(sat)>0)
check('Clausius-Clapeyron slope and exact triple anchor',max(errs)<1e-8 and abs(m.esat(m.T0,'ice')-m.ET)<1e-12 and abs(m.esat(m.T0,'liquid')-m.ET)<1e-12,scale_relative=errs,esat_at_273_16_Pa=float(m.esat(m.T0)))
check('latent enthalpy matches internal formulation',abs(m.UV0+m.RV*m.T0-m.LV0)<1e-10 and abs(m.UV0+m.RV*m.T0+m.LF0-m.LS0)<1e-10)
# Dry and undersaturated exact regression independently at random temperatures and gas densities.
rng=np.random.default_rng(125)
T=rng.uniform(205,345,512);d=rng.uniform(.1,1.5,512); z=rng.uniform(0,9000,512)
q=m.state_adjust(d,0,0,0,T,z=z,ux=.4,uz=.2)
r=audit(q)
check('512 dry random EOS, T, and total energy',np.max(abs(q['T']-T))<2e-12 and rel(q['p'],d*m.RD*T)<2e-13 and r['energy_scaled']<2e-12,audit=r,max_T_error=float(np.max(abs(q['T']-T))))
v=.6*m.rsat(T);q=m.state_adjust(d,v,0,0,T,z=z,ux=.4,uz=.2)
check('512 unsaturated no phase change exact',np.max(abs(q['T']-T))<2e-12 and np.array_equal(v,q['v']) and np.all(q['l']==0) and np.all(q['i']==0) and audit(q)['energy_scaled']<2e-12,max_T_error=float(np.max(abs(q['T']-T))))
# Broad closed conserved tests: arbitrary mixed initial state within supported coexisting domain,
# not implying all initial phases are in thermodynamic equilibrium.
T=rng.uniform(225,315,1024);d=rng.uniform(.3,1.5,1024);v=rng.uniform(0.,2.,1024)*m.rsat(T);l=rng.uniform(0,.02,1024);i=rng.uniform(0,.02,1024);z=rng.uniform(0,5000,1024)
q=m.state_adjust(d,v,l,i,T,z=z,ux=.7,uz=-.2);r=audit(q)
check('1024 closed random phase mixtures',r['energy_scaled']<2e-12 and r['water_abs']<1e-15 and r['minimum_phase_density']>=0 and r['max_RH']<=1+1e-12,audit=r,min_T=float(q['T'].min()),max_T=float(q['T'].max()),triphasic=int(np.sum((q['l']>0)&(q['i']>0))))
# Independently check monotonic energy at specified T outside plateau for varied densities.
mono=[]
for d in [.1,.5,1.2]:
 for w in [0.,.001,.03,.1]:
    ice=m.energies_at(np.linspace(m.MIN_T,m.T0,100),d,w,'ice')
    liq=m.energies_at(np.linspace(m.T0,m.MAX_T,100),d,w,'liquid')
    assert np.min(np.diff(ice))>0 and np.min(np.diff(liq))>0 and liq[0]>=ice[-1]
    mono.append(float(min(np.min(np.diff(ice)),np.min(np.diff(liq)))))
check('equilibrium energy branches monotonic; fusion plateau nonnegative',min(mono)>0,min_increment_J_m3=min(mono))
# Negative inputs and unsupported thermal range rejected.
for name,f in [('negative dry',lambda:m.equilibrium(-1,0,0)),('negative water',lambda:m.equilibrium(1,-1,0)),('nonfinite energy',lambda:m.equilibrium(1,0,np.nan)),('too cold',lambda:m.equilibrium(1,0,-1e9)),('too hot',lambda:m.equilibrium(1,0,1e9)),('negative phase',lambda:m.state_adjust(1,-.2,0,0,300)),('nonfinite motion',lambda:m.state_adjust(1,0,0,0,300,ux=np.inf))]:
    try:f();ok=False
    except ValueError:ok=True
    check('negative '+name,ok)
# Actual W124 repaired wall archive and independent source decode.
gas=P.parent/'w124-air-growth';src=gas/'wall-traces.npz';arch=np.load(src)
keys=[k for k in arch.files if k.endswith(('initial','end'))];bridge=[]
for k in keys:
    S=arch[k];nz,nx,_=S.shape;z=(np.arange(nz)+.5)[:,None]*2400/nz
    rho,mx,mz,E,Q=np.moveaxis(S,-1,0);u=mx/rho;w=mz/rho;K=.5*rho*(u*u+w*w);G=rho*m.G*z
    oldU=E-K-G;oldT=oldU/(rho*m.CVD);oldp=(m.CPD/m.CVD-1)*oldU
    # Explicit dry reference shift; archived total E had internal energy zero at 0 K.
    eq=m.equilibrium(rho,0,oldU-rho*m.CVD*m.T0)
    oldE_from_moist=eq['U']+rho*m.CVD*m.T0+G+K
    dre=rel(oldE_from_moist,E);dpe=rel(eq['p'],oldp);dte=rel(eq['T'],oldT)
    assert max(dre,dpe,dte)<1e-12 and np.all(eq['l']==0) and np.all(eq['i']==0)
    for name,humidity,replacement in [('injected_RH50',.5,False),('injected_RH150',1.5,False),('replace_same_density_pressure',1.5,True)]:
        vap=humidity*m.rsat(oldT)
        d=rho-vap if replacement else rho
        TT=oldp/(m.RD*d+m.RV*vap) if replacement else oldT
        a=m.state_adjust(d,vap,0,0,TT,z=z,ux=u,uz=w);r=audit(a)
        assert r['energy_scaled']<2e-12 and r['water_abs']<1e-15 and r['minimum_phase_density']>=0
        mass_before=d+vap
        if replacement:assert rel(mass_before,rho)<1e-12 and rel(a['p_before'],oldp)<1e-12
        else:assert np.array_equal(TT,oldT) and np.array_equal(d,rho)
        # Water addition/removal's contribution to original reference energy; local adjustment closed.
        addE=a['E_before']+d*m.CVD*m.T0-E
        tag_ratio=Q/rho;tag_dry=d*tag_ratio;assert np.min(tag_dry)>=0 and np.max(tag_dry-d)<1e-12
        dx=100. if k.startswith('exchange') else 4800/nx;dz=2400/nz
        row=dict(source=k,case=name,cell_count=nz*nx,dx_m=dx,dz_m=dz,original_archive_energy_roundtrip_rel=dre,dry_pressure_rel=dpe,dry_T_rel=dte,pre_pressure_difference_Pa_min=float(np.min(a['p_before']-oldp)),pre_pressure_difference_Pa_max=float(np.max(a['p_before']-oldp)),pre_density_difference_kg_m3_min=float(np.min(mass_before-rho)),pre_density_difference_kg_m3_max=float(np.max(mass_before-rho)),original_T_mean_K=float(oldT.mean()),pre_T_mean_K=float(TT.mean()),after_T_mean_K=float(a['T'].mean()),phase_T_change_K_mean=float(np.mean(a['T']-TT)),phase_T_change_K_min=float(np.min(a['T']-TT)),phase_T_change_K_max=float(np.max(a['T']-TT)),condensed_liquid_kg=float(np.sum(a['l'])*dx*dz),condensed_ice_kg=float(np.sum(a['i'])*dx*dz),total_water_kg=float(np.sum(vap)*dx*dz),mixture_mass_change_kg=float(np.sum(mass_before-rho)*dx*dz),mapped_reference_energy_change_J=float(np.sum(addE)*dx*dz),dry_origin_tag_mass_change_from_explicit_replacement_kg=float(np.sum(tag_dry-Q)*dx*dz),audit=r)
        bridge.append(row)
        arrays[k+'_'+name]=np.stack([a['T'],a['v'],a['l'],a['i'],a['p'],a['RH'],a['E_before'],a['E_after'],tag_dry],-1)
check('all archived W124 repaired-wall dry states roundtrip and bounded moisture cases',max(max(x['original_archive_energy_roundtrip_rel'],x['dry_pressure_rel'],x['dry_T_rel'],x['audit']['energy_scaled']) for x in bridge)<2e-12,source_state_count=len(keys),source_cell_count=sum(arch[k].shape[0]*arch[k].shape[1] for k in keys),case_count=len(bridge),total_bridge_case_cells=sum(x['cell_count'] for x in bridge),source_archive_sha256=hashlib.sha256(src.read_bytes()).hexdigest())
np.savez_compressed(P/'bridge-fields.npz',**arrays)
report=dict(scope='Fixed-volume local equilibrium dry+water vapor+liquid+ice, phase retained, no transport or precipitation. T range 200–350 K. No coupling to Euler flux, radiation, cloud or climate solver.',constants={k:getattr(m,k) for k in ['T0','ET','RD','RV','CPD','CVD','CPV','CVV','CL','CI','LV0','LF0','LS0','UV0','MIN_T','MAX_T']},passed=sum(q['passed'] for q in checks),total=len(checks),checks=checks,cases=cases,bridge=bridge,bridge_fields_sha256=hashlib.sha256((P/'bridge-fields.npz').read_bytes()).hexdigest(),source_sha256=hashlib.sha256((P/'moist.py').read_bytes()).hexdigest(),numpy=np.__version__)
(P/'review.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'passed':report['passed'],'total':report['total'],'failed':[q['name'] for q in checks if not q['passed']], 'bridge_cases':len(bridge)},indent=2))
assert report['passed']==report['total']
