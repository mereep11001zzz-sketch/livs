"""W116 effective hydrostatic water column. SI units; pressure/geopotential proxy, not dynamical atmosphere."""
import numpy as np
G=9.80665; RD=287.05; EPS=0.62198; CP=1004.; P0=101325.; GAMMA=.006
SIGMA=np.array([1.,.70,.30]); K=RD*GAMMA/G
NODES,WEIGHTS=np.polynomial.legendre.leggauss(5)
LV=2.5e6; LS=2.834e6
def saturation_vapour_pressure_Pa(T_K,*,phase="equilibrium"):
    """Murphy & Koop 2005 eqs 7/10, equilibrium over ice below 273.15 K, liquid above. 110–332K."""
    t=np.asarray(T_K,dtype=np.float64)
    if not np.isfinite(t).all() or np.min(t)<110 or np.max(t)>332:raise ValueError('temperature outside saturation equation domain')
    ice=9.550426-5723.265/t+3.53068*np.log(t)-.00728332*t
    liquid=54.842763-6763.22/t-4.210*np.log(t)+.000367*t+np.tanh(.0415*(t-218.8))*(53.878-1331.22/t-9.44523*np.log(t)+.014025*t)
    if phase=="equilibrium": loge=np.where(t<273.15,ice,liquid)
    elif phase=="liquid": loge=liquid
    elif phase=="ice": loge=ice
    else: raise ValueError("unknown saturation phase")
    return np.exp(loge)
def qsat(T_K,p_Pa,*,phase="equilibrium"):
    """Saturation specific humidity kg H2O / kg moist air, not dry-air mixing ratio."""
    e=saturation_vapour_pressure_Pa(T_K,phase=phase);p=np.asarray(p_Pa,dtype=np.float64)
    if not np.isfinite(p).all() or np.any(p<=e):raise ValueError('total pressure must exceed saturation vapour pressure')
    return EPS*e/(p-(1-EPS)*e)
def pressure_ground(T_ground_K,z_m):
    """Assumed constant sea-level pressure and dry lapse GAMMA: hydrostatic exact for linear T(z)."""
    T=np.asarray(T_ground_K,dtype=np.float64);z=np.asarray(z_m,dtype=np.float64)
    T0=T+GAMMA*z
    if np.any(T<=0) or np.any(T0<=0) or np.any(z<0):raise ValueError('invalid elevation/absolute T')
    return P0*(T/T0)**(1/K)
def pressure_level_profile(T_ground_C,z_m,levels_Pa=(92500,85000,70000,50000)):
    """Fixed pressure observations available only at/above local surface; NaN below ground or out of active (.30ps) column."""
    T,z=np.broadcast_arrays(np.asarray(T_ground_C,dtype=np.float64)+273.15,np.asarray(z_m,dtype=np.float64))
    ps=pressure_ground(T,z);p=np.asarray(levels_Pa,dtype=np.float64).reshape((-1,)+(1,)*T.ndim)
    valid=(p<=ps)&(p>=SIGMA[-1]*ps)
    frac=np.where(valid,p/ps,1.)
    tp=T*frac**K;zp=z+(T-tp)/GAMMA
    qp=qsat(tp,np.where(valid,p,ps))
    return {'surface_pressure_Pa':ps,'valid':valid,'temperature_K':np.where(valid,tp,np.nan),'height_m':np.where(valid,zp,np.nan),'qsat_kgkg':np.where(valid,qp,np.nan)}
def _column(T,z):
    ps=pressure_ground(T,z)
    out={'surface_pressure_Pa':ps}
    interfaces=SIGMA.reshape((-1,)+(1,)*T.ndim)*ps
    lower,upper=interfaces[:-1],interfaces[1:]
    mass=(lower-upper)/G;mid=np.sqrt(lower*upper);ratio=mid/ps
    tm=T*ratio**K;zm=z+(T-tm)/GAMMA
    qmid=qsat(tm,mid)
    # Integrate q_sat dp/g rather than multiply midpoint qsat by mass;
    # physical saturation-profile column equivalent; split layer humidity must be interpreted accordingly.
    effective=np.zeros_like(tm)
    for xi,wi in zip(NODES,WEIGHTS):
        pn=(lower+upper)/2+xi*(lower-upper)/2
        tn=T*(pn/ps)**K
        effective+=wi*qsat(tn,pn)/2
    capacity=effective*mass
    return dict(surface_pressure_Pa=ps,p_interfaces_Pa=interfaces,air_mass_kg_m2=mass,temperature_K=tm,pressure_mid_Pa=mid,height_mid_m=zm,qsat_kgkg=effective,qsat_mid_kgkg=qmid,capacity_mm=capacity,height_interfaces_m=z+(T-T*SIGMA.reshape((-1,)+(1,)*T.ndim)**K)/GAMMA)
def build_column(T_ground_C,L,h_land_m,*,native_height_m=None,native_land=None,tland_C=None,tsea_C=None):
    """Inputs 2D coarse arrays or scalars; output first axis 2 layers, 3 interfaces. 
    Optional native 5:1 columns exact mass-area aggregation, land/sea T required. If used, 
    temperature/pressure/height mid diagnostics mass-weighted rather than unique column.
    """
    Tc,L,h=np.broadcast_arrays(np.asarray(T_ground_C,dtype=np.float64),np.asarray(L,dtype=np.float64),np.asarray(h_land_m,dtype=np.float64))
    if not np.isfinite(Tc).all() or np.any(L<0) or np.any(L>1) or np.any(h<0):raise ValueError('invalid coarse ground fields')
    if native_height_m is None and native_land is None:
        a=_column(Tc+273.15,L*h)
        # Fixed pressure diagnostic: conservative mixed coarse effective geometry only.
        a['surface_height_m']=L*h
    else:
        if native_height_m is None or native_land is None or tland_C is None or tsea_C is None or Tc.ndim!=2:raise ValueError('native mode requires two native arrays and land/sea coarse ground temperatures')
        n=np.asarray(native_height_m); land=np.asarray(native_land,dtype=bool)
        H,W=Tc.shape
        if n.shape!=land.shape or n.shape[0]%H or n.shape[1]%W:raise ValueError('inconsistent native coarse size')
        r,c=n.shape[0]//H,n.shape[1]//W; N=r*c
        tland=np.asarray(tland_C);tsea=np.asarray(tsea_C)
        agg_land=land.reshape(H,r,W,c).mean((1,3))
        if not np.allclose(agg_land,L,rtol=0,atol=1e-14):raise ValueError('native land fractions disagree')
        a=None; weighted=('temperature_K','pressure_mid_Pa','height_mid_m','qsat_mid_kgkg')
        for i in range(r):
            for j in range(c):
                l=land[i::r,j::c]
                z=np.where(l,np.maximum(n[i::r,j::c],0),0.)
                tk=np.where(l,tland+GAMMA*(h-z),tsea)+273.15
                d=_column(tk,z)
                for key in weighted:d[key]=d[key]*d['air_mass_kg_m2']
                d['surface_height_m']=z
                if a is None:a={key:v.copy()/N for key,v in d.items()}
                else:
                    for key,v in d.items():a[key]+=v/N
        for key in weighted:a[key]/=a['air_mass_kg_m2']
        a['qsat_kgkg']=a['capacity_mm']/a['air_mass_kg_m2']
    mass=a['air_mass_kg_m2']; ps=a['surface_pressure_Pa']; cap=a['capacity_mm']
    assert np.all(mass>0) and np.all(cap>0) and np.isfinite(cap).all()
    assert np.allclose(mass.sum(axis=0),ps*(1-SIGMA[-1])/G,rtol=2e-14,atol=1e-9)
    assert np.allclose(cap,a['qsat_kgkg']*mass,rtol=2e-14,atol=1e-11)
    return a
def condense(water_mm,capacity_mm,air_mass_kg_m2,T_K,*,fraction=1.0):
    """Prescribed-temperature saturation adjustment. Kg/m² = mm, latent energy J/m² diagnostic only.
    fraction in [0,1] enables explicit finite relaxation, default removes all excess; no sub-saturated rain.
    """
    q,cap,m,T=np.broadcast_arrays(*map(lambda x:np.asarray(x,dtype=np.float64),(water_mm,capacity_mm,air_mass_kg_m2,T_K)))
    if not all(np.isfinite(x).all() for x in (q,cap,m,T)) or np.any(q<0) or np.any(cap<0) or np.any(m<=0) or not 0<=fraction<=1:raise ValueError('invalid state')
    rain=fraction*np.maximum(q-cap,0.);vapour=q-rain
    latent=rain*np.where(T<273.15,LS,LV)
    return dict(vapour_mm=vapour,condensate_mm=rain,latent_J_m2=latent,potential_temperature_rise_K=latent/(m*CP))
