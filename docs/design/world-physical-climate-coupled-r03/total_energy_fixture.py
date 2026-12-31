"""Independent periodic 1D moist compressible total-energy flux proposal.
No condensation, gravity, ocean coupling or global adoption. Tests pressure work/KE
budget with dry mass and vapor separately conserved. Column analogy, not full atmosphere.
"""
import numpy as np,json
RD=287.; RV=461.5; CVD=718.; CVV=1410.; LV=2.5e6
def primitive(U):
    d,q,m,H=U; mass=d+q; u=m/mass
    cv=CVD*d+CVV*q
    T=(H-.5*mass*u*u-LV*q)/cv
    p=(RD*d+RV*q)*T; gamma=1+(RD*d+RV*q)/cv
    c=np.sqrt(gamma*p/mass)
    if min(d.min(),q.min(),T.min())<=0 or not np.all(np.isfinite(c)):raise FloatingPointError('invalid primitive')
    F=np.array([d*u,q*u,m*u+p,(H+p)*u])
    return u,T,p,c,F
def run(n,step_factor=.4):
    L=1e6;dx=L/n;x=(np.arange(n)+.5)*dx
    dry=np.full(n,8000.); q=np.full(n,10.);mass=dry+q
    T=280.;cv=CVD*dry+CVV*q;p=(RD*dry+RV*q)*T;gamma=1+(RD*dry+RV*q)/cv
    c0=float(np.sqrt(gamma[0]*p[0]/mass[0]));amp=.0001
    # Right-moving linear acoustic eigenmode; compare with exact linear one-period translation.
    d=dry*(1+amp*np.sin(2*np.pi*x/L));w=q*(1+amp*np.sin(2*np.pi*x/L))
    temp=T*(1+(gamma-1)*amp*np.sin(2*np.pi*x/L));u=c0*amp*np.sin(2*np.pi*x/L)
    M=d+w;U=np.array([d,w,M*u,(CVD*d+CVV*w)*temp+LV*w+.5*M*u*u])
    U0=U.copy(); initial=U.sum(axis=1); period=L/c0;time=0.;count=0
    def rhs(U):
        u,T,p,c,F=primitive(U)
        a=np.maximum(abs(u)+c,np.roll(abs(u)+c,-1))
        flux=.5*(F+np.roll(F,-1,axis=1)-a*(np.roll(U,-1,axis=1)-U))
        return (np.roll(flux,1,axis=1)-flux)/dx
    max_error=np.zeros(4)
    while time<period:
        u,T,p,c,F=primitive(U);dt=min(step_factor*dx/float(np.max(abs(u)+c)),period-time)
        A=U+dt*rhs(U);U=.5*(U+A+dt*rhs(A));time+=dt;count+=1
        max_error=np.maximum(max_error,abs(U.sum(axis=1)-initial)/np.maximum(abs(initial),np.array([1.,1.,M.sum()*c0,1.])))
    d=U[0];q=U[1];err=float(np.sqrt(np.mean((d-U0[0])**2))/dry.mean()/amp)
    return {'nx':n,'step_factor':step_factor,'steps':count,'period_s':period,'normalized_wave_rms_error':err,'max_relative_dry_vapor_momentum_total_energy':max_error.tolist(),'positive':bool(d.min()>0 and q.min()>0),'min_temperature_K':float(primitive(U)[1].min())}
if __name__=='__main__':
    a,b,c,d=[run(n,f) for n,f in [(64,.4),(128,.4),(256,.4),(128,.2)]]
    res={'results':[a,b,c,d],'ledger_pass':all(max(x['max_relative_dry_vapor_momentum_total_energy'])<1e-12 for x in [a,b,c,d]),'refinement_pass':a['normalized_wave_rms_error']>b['normalized_wave_rms_error']>c['normalized_wave_rms_error'],'scope':'1D small-amplitude periodic moist gas; no phase change, surface stress, or sphere; not integrated into R03 global simulation'}
    print(json.dumps(res,indent=2));open('total-energy-fixture.json','w').write(json.dumps(res,indent=2)+'\n')
