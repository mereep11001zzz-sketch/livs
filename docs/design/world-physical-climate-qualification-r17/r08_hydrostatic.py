"""R08 hydrostatic pressure-coordinate dry column and limited vapor/liquid equilibrium.

Each layer has constant composition and potential temperature (dry/unsaturated
isentropic sub-profile). Exact analytical pressure mass/energy integrals, not a
resolved vertical momentum solver. Liquid-vapor equilibrium is a separate,
representative-pressure thermodynamic cell closure, not a saturated parcel path.
"""
import numpy as np
G=9.81; PREF=100000.; TR=273.15
CPD=1004.;CPV=1850.;CPL=4180.;RD=287.05;RV=461.5;LV0=2.5008e6
DLCP=CPV-CPL;LOFF=LV0-DLCP*TR
def interfaces(m,ptop=100.):
    m=np.asarray(m,dtype=float)
    if m.ndim!=1 or np.any(m<=0) or ptop<0:raise ValueError("invalid masses or lid")
    return ptop+G*np.r_[np.cumsum(m[::-1])[::-1],0.]
def mean_factor(pb,pt,k):
    """mass average (p/pref)^k, accurate with finite pressure thickness."""
    return (pb*(pb/PREF)**k-pt*(pt/PREF)**k)/((1+k)*(pb-pt))
def mixture(md,mv,ml,cpd=CPD,rd=RD):
    m=md+mv+ml;cp=(cpd*md+CPV*mv+CPL*ml)/m;r=(rd*md+RV*mv)/m
    return m,cp,r
def from_theta(md,theta,ptop=100.,mv=None,ml=None,cpd=CPD,rd=RD):
    md=np.asarray(md,dtype=float);mv=np.zeros_like(md) if mv is None else np.asarray(mv,dtype=float)
    ml=np.zeros_like(md) if ml is None else np.asarray(ml,dtype=float)
    if np.any(md<=0) or np.any(mv<0) or np.any(ml<0):raise ValueError("negative mass or no dry gas")
    m,cp,r=mixture(md,mv,ml,cpd,rd);p=interfaces(m,ptop);k=r/cp;fm=mean_factor(p[:-1],p[1:],k)
    return cp*m*fm*np.asarray(theta)+LOFF*mv
def diagnose(md,mv,ml,H,ptop=100.,cpd=CPD,rd=RD):
    md,mv,ml,H=map(lambda v:np.asarray(v,dtype=float),(md,mv,ml,H))
    if np.any(md<=0) or np.any(mv<0) or np.any(ml<0):raise ValueError("negative mass or no dry gas")
    m,cp,r=mixture(md,mv,ml,cpd,rd);p=interfaces(m,ptop);k=r/cp
    fm=mean_factor(p[:-1],p[1:],k);tmean=(H-LOFF*mv)/(cp*m);theta=tmean/fm
    if np.any(theta<=0) or not np.isfinite(theta).all():raise ValueError("nonpositive temperature")
    tb=theta*(p[:-1]/PREF)**k;tt=theta*(p[1:]/PREF)**k
    # Hydrostatic geopotential rise cp*(T_bottom-T_top) for constant-composition adiabat.
    phi=np.r_[0.,np.cumsum(cp*(tb-tt))];pm=.5*(p[:-1]+p[1:])
    tm=theta*(pm/PREF)**k;phim=phi[:-1]+cp*(tb-tm)
    # Exact average grav. potential over each layer, plus finite lid pressure work.
    pea=m*(phi[:-1]+cp*(tb-tmean));U=m*(cp-r)*tmean+LOFF*mv
    lid=ptop*phi[-1]/G
    return {"p":p,"pm":pm,"Tmean":tmean,"theta":theta,"Tmid":tm,"phi":phi,"z":phi/G,"zmid":phim/G,
            "mass":m,"cp":cp,"r":r,"k":k,"energy":H,"internal_energy":U,"potential_energy":pea,"lid_work":lid,
            "energy_closure":float(U.sum()+pea.sum()+lid-H.sum())}
def dry_adjust(md,H,ptop=100.,cpd=CPD,rd=RD):
    """Dry convective adjustment by weighted adjacent-block merging (not physical rate).
    Exact dry enthalpy preservation; nondecreasing potential temperature upward."""
    md=np.asarray(md,dtype=float);H=np.asarray(H,dtype=float)
    z=np.zeros_like(md);d=diagnose(md,z,z,H,ptop,cpd,rd);a=cpd*md*mean_factor(d["p"][:-1],d["p"][1:],rd/cpd)
    blocks=[]
    for i in range(len(md)):
        blocks.append([i,i+1,a[i],H[i]])
        while len(blocks)>1 and blocks[-2][3]/blocks[-2][2] > blocks[-1][3]/blocks[-1][2]+1e-12:
            b=blocks.pop();l=blocks.pop();blocks.append([l[0],b[1],l[2]+b[2],l[3]+b[3]])
    theta=d["theta"].copy()
    for lo,hi,w,h in blocks:
        if hi-lo>1:theta[lo:hi]=h/w
    return a*theta
def saturation_pressure(T):
    """Constant heat capacities and Kirchhoff-consistent latent heat, liquid only."""
    T=np.asarray(T,dtype=float)
    return 611.21*np.exp((LOFF/RV)*(1/TR-1/T)+(DLCP/RV)*np.log(T/TR))
def saturation_mass(md,T,p):
    e=saturation_pressure(T)
    if np.any(e>=p):raise ValueError("outside dilute equilibrium pressure domain")
    return md*(RD/RV)*e/(p-e)
def phase_adjust(md,mv,ml,H,p):
    """Representative-pressure local liquid-vapor equilibrium; conserve total enthalpy.
    Solve H=cp_total(T)*T+LOFF*mv(T), with fixed dry and total water mass.
    Valid only liquid-water range 250–340 K and e_s < p.
    """
    wt=mv+ml
    if md<=0 or wt<0 or mv<0 or ml<0:raise ValueError("mass")
    def at(T):
        v=min(wt,float(saturation_mass(md,T,p)));l=wt-v
        return (CPD*md+CPV*v+CPL*l)*T+LOFF*v,v,l
    lo=250.;hi=340.
    if not (at(lo)[0]<=H<=at(hi)[0]):raise ValueError("enthalpy outside supported liquid range")
    for _ in range(70):
        mid=.5*(lo+hi)
        if at(mid)[0]<H:lo=mid
        else:hi=mid
    t=.5*(lo+hi);hh,v,l=at(t);sat=float(saturation_mass(md,t,p))
    return {"T":t,"mv":v,"ml":l,"H":hh,"saturation_ratio":v/sat,"water_error":v+l-wt,"H_error":hh-H}
