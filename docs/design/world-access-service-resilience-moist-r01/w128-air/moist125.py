"""Fixed-volume thermodynamic saturation adjustment, no momentum/transport.
All masses per volume kg/m³ and energies per volume J/m³.
Ideal dry/vapor gases, negligible volume of retained condensed phases.
"""
import numpy as np
T0=273.16; ET=611.657
RD=287.05; CPD=1004.; CVD=CPD-RD
RV=461.5; CPV=1850.; CVV=CPV-RV
CL=4186.; CI=2106.
LV0=2.5008e6; LF0=333550.; LS0=LV0+LF0
# liquid reference e_l(T0)=0; vapor enthalpy offset is L_v; internal offset subtract Rv*T0.
UV0=LV0-RV*T0
MIN_T=200.; MAX_T=350.
G=9.81
def esat(T,phase=None):
    T=np.asarray(T,float)
    if not np.isfinite(T).all() or np.any(T<=0):raise ValueError("nonpositive/nonfinite T")
    if phase=="liquid": cp=CL; L0=LV0
    elif phase=="ice":cp=CI;L0=LS0
    elif phase is None:cp=np.where(T>=T0,CL,CI);L0=np.where(T>=T0,LV0,LS0)
    else:raise ValueError("unknown condensed phase")
    dc=CPV-cp
    return ET*np.exp((L0-dc*T0)/RV*(1/T0-1/T)+dc/RV*np.log(T/T0))
def rsat(T,phase=None):return esat(T,phase)/(RV*np.asarray(T))
def specific_internal(T):
    D=np.asarray(T)-T0
    return CVD*D,UV0+CVV*D,CL*D,-LF0+CI*D
def internal(T,d,v,l,i):
    e=specific_internal(T)
    return d*e[0]+v*e[1]+l*e[2]+i*e[3]
def pressure(T,d,v):return (RD*d+RV*v)*T

def energies_at(T,d,w,phase):
    vs=np.minimum(w,rsat(T,phase)); c=w-vs
    return internal(T,d,vs,c if phase=='liquid' else 0,c if phase=='ice' else 0)

def equilibrium(d,w,U):
    """Fixed dry density d, total water w, internal energy U at fixed volume.
    Return T,v,l,i,p,RH and diagnosed original U residual; scalar or array.
    No clipping of input or one-phase thermodynamic root.
    """
    d,w,U=np.broadcast_arrays(np.asarray(d,float),np.asarray(w,float),np.asarray(U,float))
    if np.any(d<=0) or np.any(w<0) or not np.isfinite(np.stack([d,w,U])).all():
        raise ValueError("invalid dry/total water/internal energy")
    e0=energies_at(MIN_T,d,w,'ice'); e1=energies_at(MAX_T,d,w,'liquid')
    if np.any(U<e0) or np.any(U>e1):raise ValueError("outside supported 200–350 K energy interval")
    ui=energies_at(T0,d,w,'ice');ul=energies_at(T0,d,w,'liquid')
    # Choose cold/solid or warm/liquid branch. The discontinuity is a physical melting plateau.
    cold=U<ui;warm=U>ul; plateau=~cold&~warm
    low=np.where(warm,T0,MIN_T);high=np.where(cold,T0,MAX_T)
    for _ in range(64):
        mid=(low+high)/2
        E=np.where(cold,energies_at(mid,d,w,'ice'),energies_at(mid,d,w,'liquid'))
        low=np.where(E<U,mid,low);high=np.where(E>=U,mid,high)
    T=np.where(plateau,T0,(low+high)/2)
    # Exact unsaturated inversion (analytic linear all-vapor Cv) as differentiable dry limit.
    Tv=T0+(U-w*UV0)/(d*CVD+w*CVV)
    eligible=(Tv>=MIN_T)&(Tv<=MAX_T)
    unsat=eligible & (w<=rsat(np.where(eligible,Tv,T0)))
    T=np.where(unsat,Tv,T)
    v=np.where(unsat,w,np.minimum(w,rsat(T)))
    c=w-v
    # Only within the triple plateau can both phases coexist; use exact latent fusion ledger.
    liq_on_plateau=np.where(plateau,(U-ui)/LF0,0.)
    l=np.where(plateau,liq_on_plateau,np.where(warm,c,0.))
    l=np.where(unsat,0.,l);i=c-l
    # A few ulps may occur on plateau at exact endpoints; bound only roundoff.
    tol=8*np.spacing(np.maximum(c,1.))
    if np.any(l<-tol) or np.any(i<-tol):raise ArithmeticError('negative condensed mass in solve')
    l=np.minimum(c,np.maximum(0.,l));i=c-l
    p=pressure(T,d,v)
    RH=v/rsat(T)
    U_reconstructed=internal(T,d,v,l,i)
    residual=U_reconstructed-U
    if np.any(abs(residual)>5e-10*np.maximum.reduce([np.ones_like(U),abs(U),d*CVD*T,w*UV0])):
        raise ArithmeticError("energy closure")
    if not np.isfinite(T).all() or np.any(T<=0) or np.any(p<=0) or np.any(RH>1+1e-12):raise ArithmeticError("invalid equilibrium")
    return dict(T=T,v=v,l=l,i=i,p=p,RH=RH,U=U_reconstructed,residual=residual)

def state_adjust(d,v,l,i,T,z=0.,ux=0.,uz=0.):
    d,v,l,i,T,z,ux,uz=np.broadcast_arrays(*(np.asarray(x,float) for x in [d,v,l,i,T,z,ux,uz]))
    if np.any(d<=0) or any(np.any(a<0) for a in [v,l,i]) or np.any(T<MIN_T) or np.any(T>MAX_T) or not np.isfinite(np.stack([d,v,l,i,T,z,ux,uz])).all():
        raise ValueError('invalid initial mixture state')
    w=v+l+i;M=d+w
    U=internal(T,d,v,l,i)
    K=.5*M*(ux*ux+uz*uz); PE=M*G*z
    adj=equilibrium(d,w,U)
    adj.update(d=d,w=w,M=M,K=K,PE=PE,E_before=U+K+PE,E_after=adj['U']+K+PE,T_before=T,p_before=pressure(T,d,v),RH_before=v/rsat(T),v_before=v,l_before=l,i_before=i)
    return adj
