"""Three-layer reduced hydrostatic thermodynamics and two-stream LW transport."""
import numpy as np
LV=2.5e6; LF=334000.; G=9.81; CP=1000.; RD=287.; SIG=5.670374419e-8
PRESSURES=np.array([8200.,4200.,1100.])*G
HEIGHTS=-RD*260/G*np.log(PRESSURES/(10200*G))
def rad(T):
    return SIG*np.maximum(T+273.15,0)**4
def saturation(T,p,m):
    es=611.2*np.exp(np.clip(17.67*T/(T+243.5),-30,8))
    return m*.622*es/np.maximum(p-es,5000)
def longwave(temps,q,m,LW,mode='band',transparent=False,opaque=False):
    """Return surface downward LW, TOA upward LW, layer net heating.
    Gray optical mass distribution and two-band sensitivity are not spectral calibration."""
    m=np.stack([np.broadcast_to(x,temps[0].shape) for x in m])
    d=(1.71-np.log(1-.82))*m/m.sum(axis=0); wet=.037*np.stack(q)
    if transparent:d*=0;wet*=0
    bands=[(1.,1.,1.)] if mode=='grey' else [(.25,.07,.18),(.75,(1-.25*.07)/.75,(1-.25*.18)/.75)]
    B=np.stack([rad(T) for T in temps])
    down=np.zeros_like(LW);out=np.zeros_like(LW);heat=np.zeros_like(B)
    for w,sd,sw in bands:
      eps=-np.expm1(-(sd*d+sw*wet))
      if opaque:eps=np.ones_like(eps)
      D=np.zeros_like(B);U=np.zeros_like(B)
      fd=np.zeros_like(LW)
      for i in [2,1,0]:
       D[i]=fd;fd=(1-eps[i])*fd+eps[i]*B[i]*w
      fu=LW*w
      for i in [0,1,2]:
       U[i]=fu;fu=(1-eps[i])*fu+eps[i]*B[i]*w
      heat+=eps*(D+U-2*B*w);down+=fd;out+=fu
    return down,out,heat
def vertical(A,q,m,dt):
    """Equal reference mass swap on moist static energy instability.
    Fixed heights and representative pressures: no resolved vertical momentum.
    Compute parcel energy incl. potential, latent. Opposing energy & mass fluxes exactly conserve reduced ledger."""
    A=np.array(A,copy=True);q=np.array(q,copy=True);m=np.stack([np.broadcast_to(x,A[0].shape) for x in m])
    exchanges=[]
    for i,j in [(0,1),(1,2)]:
      ti=A[i]/(CP*m[i])+273.15;tj=A[j]/(CP*m[j])+273.15
      ri=q[i]/m[i];rj=q[j]/m[j]
      hi=CP*ti+G*HEIGHTS[i]+LV*ri;hj=CP*tj+G*HEIGHTS[j]+LV*rj
      unstable=hi>hj
      # reduced turbulent exchange time constant 6h, with bounded half-layer swap.
      red=m[i]*m[j]/(m[i]+m[j]);swap=np.where(unstable,red*(-np.expm1(-dt/21600)),0)
      du=swap*(ri-rj);de=swap*(hi-hj)-LV*du
      q[i]-=du;q[j]+=du;A[i]-=de;A[j]+=de
      exchanges.append(float(np.mean(swap)))
    return A,q,exchanges
def condense(A,q,m,dt,orog=1):
    A=np.array(A,copy=True);q=np.array(q,copy=True)
    precip=[]
    for i in range(3):
      T=A[i]/(CP*m[i]);cap=saturation(T,PRESSURES[i],m[i])
      if i==0:cap*=orog
      dm=np.minimum(q[i],np.maximum(q[i]-.86*cap,0)*min(1.,.4*dt/21600))
      q[i]-=dm;A[i]+=LV*dm;precip.append(dm)
    return A,q,np.stack(precip)
