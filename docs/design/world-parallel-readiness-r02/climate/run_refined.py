import numpy as np
from scipy.sparse import coo_matrix,diags,eye,kron
from scipy.sparse.linalg import factorized
from pathlib import Path
import json,hashlib
from run import geometry,unit,norm,rotate,C,order
P=Path(__file__).resolve().parent
def refined(mesh,negative=False,uniform=False,nmult=1,angle=2*np.pi):
    p,A,B,R,a,b,q0,q1,theta=[mesh[k] for k in ['p','A','B','R','a','b','q0','q1','theta']]
    axis=unit(np.array([.3,.86,-.42])); w=unit(np.array([-.05,.04,1.]))
    normal=unit(p[b]-p[a]); midpoint=unit(q0+q1); ri=(q0+q1)*np.tan(theta[:,None]/2)
    F=R*R*np.sum(np.cross(axis,ri)*normal,axis=1)
    if negative: F[0]*=-1
    n=len(p)
    A0=np.r_[a,b]; A1=np.r_[b,a]
    d=p[A1]-p[A0]; d-=np.sum(d*p[A0],axis=1)[:,None]*p[A0]
    wd=1/np.sum(d*d,axis=1)
    MM=np.einsum('ni,nj->nij',p,p)
    np.add.at(MM,A0,wd[:,None,None]*np.einsum('ni,nj->nij',d,d))
    coef=np.einsum('nij,nj->ni',np.linalg.inv(MM)[A0],wd[:,None]*d)
    # Local tangent gradient operator, exact for affine local increments.
    G=[coo_matrix((np.r_[coef[:,k],-coef[:,k]],(np.r_[A0,A0],np.r_[A1,A0])),shape=(n,n)).tocsr() for k in range(3)]
    oa=midpoint-p[a];ob=midpoint-p[b]; out=(B.maximum(0)@np.maximum(F,0)+(-B).maximum(0)@np.maximum(-F,0))/A
    nstep=int(np.ceil(angle*np.max(out)/.25))*nmult; dt=angle/nstep
    def f(x): return 1+.4*(x@w)+.25*(x@w)**2
    h=np.ones(n) if uniform else f(p); h0=h.copy(); low=h.copy(); high=h.copy(); minstate=h.min()
    def rhs(h):
        lo=h.copy(); hi=h.copy()
        np.minimum.at(lo,A0,h[A1]);np.maximum.at(hi,A0,h[A1])
        grad=np.stack([op@h for op in G],axis=-1)
        da=np.sum(grad[a]*oa,axis=1);db=np.sum(grad[b]*ob,axis=1)
        limit=np.ones(n)
        eps=1e-15
        ra=np.where(da>eps,(hi[a]-h[a])/np.maximum(da,eps),np.where(da<-eps,(lo[a]-h[a])/np.minimum(da,-eps),1.))
        rb=np.where(db>eps,(hi[b]-h[b])/np.maximum(db,eps),np.where(db<-eps,(lo[b]-h[b])/np.minimum(db,-eps),1.))
        np.minimum.at(limit,a,ra);np.minimum.at(limit,b,rb)
        flux=F*np.where(F>=0,h[a]+limit[a]*da,h[b]+limit[b]*db)
        return -(B@flux)/A
    for _ in range(nstep):
        t=h+dt*rhs(h);h=.5*(h+t+dt*rhs(t));minstate=min(minstate,h.min())
    exact=np.ones(n) if uniform else f(rotate(p,axis,-angle))
    return {'error':float(np.max(abs(h-1))) if uniform else norm(h-exact,A)/norm(exact-1,A),'mass':float(abs(np.dot(A,h-h0))/np.dot(A,h0)), 'minimum_all_steps':float(minstate),'steps':nstep,'angle':angle}
def direct(mesh,cfg):
    A,B,L,D,R,p,Lap=[mesh[k] for k in ['A','B','L','D','R','p','Lap']]
    H=np.array(cfg['depth_m']);g=cfg['gravity_m_s2'];gp=cfg['reduced_gravity_m_s2'];M=np.array([[g,g],[g,g+gp]])
    W=np.diag(np.sqrt(H));Wi=np.diag(1/np.sqrt(H))
    lamb,V=np.linalg.eigh(W@M@W)
    x,y,z=p.T; s=np.array([x+.4*y+.3*z,x*y+.5*z*x+.2*(x*x-y*y)])
    h= (W@V@s)*.01; h0=h.copy()
    vel=np.zeros((2,len(L))); omega=np.sqrt(lamb*np.array([2,6]))/R
    t=.25*2*np.pi/omega[1];n=512;dt=t/n
    # Coupled layer solve directly, not modal integration. Layer velocities dimensions m/s.
    I=eye(2*len(A),format='csc'); K=(dt*dt/4)*kron(np.diag(H)@M,Lap,format='csc')
    solve=factorized(I+K);minus=I-K
    def energy(h,u):
        return .5*(np.sum(A*np.sum(h*(M@h),axis=0))+np.sum((L*D)*np.sum(H[:,None]*u*u,axis=0)))
    E0=energy(h,vel); e=m=0.
    for _ in range(n):
        div=(B@(L*vel).T).T/A
        hn=solve(minus@h.ravel()-dt*(H[:,None]*div).ravel()).reshape(h.shape)
        vel+=dt*(B.T@(M@((h+hn)*.5)).T).T/D
        h=hn
        e=max(e,abs(energy(h,vel)-E0)/E0)
        m=max(m,float(np.max(abs((h-h0)@A)/np.sum(abs(h0)*A,axis=1))))
    exact=W@V@(s*np.cos(omega*t)[:,None])*.01
    err=np.sqrt(np.sum((h-exact)**2*A)/np.sum(h0*h0*A))
    # pressure matrix creates genuine layer coupling in direct system; independent layer model not equivalent
    return {'relative_l2':float(err),'energy':float(e),'mass':float(m),'dt_world_s':dt,'steps':n,'h0_amplitude_m':float(abs(h0).max())}
def main():
    original=json.loads((P/'RESULTS.json').read_text())
    out={'source_results_sha256':hashlib.sha256((P/'RESULTS.json').read_bytes()).hexdigest(),'frozen_gate_hash':hashlib.sha256((P/'GATES-FROZEN.json').read_bytes()).hexdigest(),'runs':[],'checks':[],'method':'linear reconstruction tangent least squares, local extrema limiter, SSPRK2; direct two-layer coupled midpoint'}
    def check(name,ok,data):out['checks'].append(dict(name=name,passed=bool(ok),evidence=data))
    for R in C['world_radii_m']:
        rr=[]
        for lev in C['refinement_levels']:
            mesh=geometry(lev,R); r={'radius_m':R,'level':lev,'transport':refined(mesh),'quarter_turn':refined(mesh,angle=np.pi/2),'uniform':refined(mesh,uniform=True),'direct_layers':direct(mesh,C)}
            rr.append(r);out['runs'].append(r)
            print(R,lev,r['transport']['error'],r['direct_layers'],flush=True)
            g=C['gates'];tr=r['transport'];q=r['quarter_turn'];d=r['direct_layers']
            check('conservation-'+str(R)+'-'+str(lev),max(tr['mass'],q['mass'])<g['tracer_mass_relative'] and min(tr['minimum_all_steps'],q['minimum_all_steps'])>=g['tracer_min'] and r['uniform']['error']<g['tracer_uniform_linf'] and d['mass']<g['mass_error_relative_to_initial_absolute_integral'] and d['energy']<g['midpoint_energy_relative'],r)
        er=[r['transport']['error'] for r in rr];orders=[order(a,b) for a,b in zip(er,er[1:])]
        check('transport-refinement-'+str(R),er[-1]<g['tracer_finest_l2'] and min(orders)>g['tracer_space_orders_min'],dict(errors=er,orders=orders))
        er=[r['direct_layers']['relative_l2'] for r in rr];orders=[order(a,b) for a,b in zip(er,er[1:])]
        check('direct-layer-refinement-'+str(R),er[-1]<g['wave_finest_relative_l2'] and min(orders)>g['wave_space_orders_min'],dict(errors=er,orders=orders))
        n=refined(geometry(2,R),negative=True,uniform=True)
        check('negative-'+str(R),n['error']>g['tracer_uniform_linf'],n)
    out['summary']={'pass':sum(x['passed'] for x in out['checks']),'fail':sum(not x['passed'] for x in out['checks']),'Q01':'PARTIAL_LOCAL_NOT_QUALIFIED','qualified_global':False}
    (P/'REFINED-RESULTS.json').write_text(json.dumps(out,indent=2)+'\n')
    print(out['summary'])
if __name__=='__main__':main()
