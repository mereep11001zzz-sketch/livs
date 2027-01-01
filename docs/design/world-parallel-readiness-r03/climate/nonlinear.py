"""Nonlinear scalar conservation on tilted spherical streamlines; rotating nonlinear momentum equilibrium residual."""
import json,numpy as np
from pathlib import Path
from scipy.sparse import coo_matrix
from run import geometry,unit,norm,order
P=Path(__file__).parent
axis=unit(np.array([.3,.86,-.42]));w=unit(np.array([-.05,.04,1.]))
def field(p):return 1+.2*(p@w)
def rotate_var(p,a,t):
    return p*np.cos(t)[:,None]+np.cross(a,p)*np.sin(t)[:,None]+np.outer(p@a,a)*(1-np.cos(t))[:,None]
def exact(p,t):
    # characteristic q=initial(Rot(-q*t)p), fixed point contraction <=0.2*t.
    q=field(p)
    for _ in range(64):q=field(rotate_var(p,axis,-t*q))
    return q,float(np.max(abs(q-field(rotate_var(p,axis,-t*q)))))
def adv(m,end=2.,nmult=1,linear=False,uniform=False,negative=False):
    p,A,B,R,a,b,q0,q1,theta=[m[k] for k in ['p','A','B','R','a','b','q0','q1','theta']]
    normal=unit(p[b]-p[a]);mid=unit(q0+q1);ri=(q0+q1)*np.tan(theta[:,None]/2)
    F=R*R*np.sum(np.cross(axis,ri)*normal,axis=1)
    if negative:F[0]*=-1
    ii=np.r_[a,b];jj=np.r_[b,a];d=p[jj]-p[ii];d-=np.sum(d*p[ii],axis=1)[:,None]*p[ii]
    wd=1/np.sum(d*d,axis=1);M=np.einsum('ni,nj->nij',p,p)
    np.add.at(M,ii,wd[:,None,None]*np.einsum('ni,nj->nij',d,d))
    c=np.einsum('nij,nj->ni',np.linalg.inv(M)[ii],wd[:,None]*d)
    G=[coo_matrix((np.r_[c[:,k],-c[:,k]],(np.r_[ii,ii],np.r_[jj,ii])),shape=(len(p),len(p))).tocsr() for k in range(3)]
    oa=mid-p[a];ob=mid-p[b]
    h0=np.ones(len(p)) if uniform else field(p);h=h0.copy()
    out=(B.maximum(0)@np.maximum(F,0)+(-B).maximum(0)@np.maximum(-F,0))/A
    ns=int(np.ceil(end*np.max(out)*1.2/.22))*nmult;dt=end/ns
    def rhs(h):
        lo=h.copy();hi=h.copy();np.minimum.at(lo,ii,h[jj]);np.maximum.at(hi,ii,h[jj])
        grad=np.stack([g@h for g in G],axis=-1);da=np.sum(grad[a]*oa,axis=1);db=np.sum(grad[b]*ob,axis=1)
        lim=np.ones(len(p));eps=1e-15
        for k,d in [(a,da),(b,db)]:
            r=np.where(d>eps,(hi[k]-h[k])/np.maximum(d,eps),np.where(d<-eps,(lo[k]-h[k])/np.minimum(d,-eps),1.)); np.minimum.at(lim,k,r)
        up=np.where(F>=0,h[a]+lim[a]*da,h[b]+lim[b]*db)
        flux=F*(up if linear else .5*up**2)
        return -(B@flux)/A
    minimum=float(h.min());maximum=float(h.max())
    for _ in range(ns):
        y=h+dt*rhs(h);h=.5*(h+y+dt*rhs(y));minimum=min(minimum,float(y.min()),float(h.min()));maximum=max(maximum,float(y.max()),float(h.max()))
    ex,res=exact(p,end) if not uniform else (np.ones(len(p)),0)
    return dict(error=float(np.max(abs(h-ex))) if uniform else norm(h-ex,A)/norm(ex-1,A),mass=float(abs(A@(h-h0))/(A@h0)),minimum=minimum,maximum=maximum,steps=ns,characteristic_residual=res,angle_time=end)
def balance(m,missing=None):
    # Williamson shallow-water steady zonal flow, rotated coordinate axis, no numerical integration.
    # u=U e_axis x p; h=h0 - (Omega*R*U + U²/2)/g (p·axis)^2.
    R=m['R'];p=m['p'];a,b=m['a'],m['b'];D=m['D'];U=25.;omega=2*np.pi/86400;g=9.81
    z=p@axis;h=3000-(omega*R*U+.5*U*U)/g*z*z
    mid=unit(p[a]+p[b]);zm=mid@axis;n=unit(p[b]-p[a]);grad=g*(h[b]-h[a])/D
    cor=2*omega*U*zm[:,None]*(axis-zm[:,None]*mid)
    adv=U*U/R*zm[:,None]*(axis-zm[:,None]*mid)
    force=np.sum((cor+adv)*n,axis=1);pred=np.sum((cor if missing=='advection' else adv if missing=='coriolis' else cor+adv)*n,axis=1)
    wt=m['L']*D;return dict(relative_residual=norm(grad+pred,wt)/norm(force,wt),absolute_rms=norm(grad+pred,wt)/np.sqrt(wt.sum()),min_depth_m=float(h.min()),Omega=omega,U=U,gravity=g)
def main():
    out={'scope':'nonlinear scalar PDE, steady nonlinear rotating shallow-water momentum residual only; no dynamic momentum or compressible closure','runs':[],'checks':[]}
    def ck(n,b,v):out['checks'].append(dict(name=n,passed=bool(b),evidence=v))
    for R in [1250000.,6371220.]:
        rr=[]
        for lev in [2,3,4]:
            m=geometry(lev,R);r=dict(radius=R,level=lev,transport=adv(m),uniform=adv(m,uniform=True),balance=balance(m))
            out['runs'].append(r);rr.append(r);print('run',r,flush=True)
            d=r['transport'];u=r['uniform'];ck(f'{R}-{lev}-mass',d['mass']<1e-12,d['mass']);ck(f'{R}-{lev}-positive',d['minimum']>.79 and d['maximum']<1.21,[d['minimum'],d['maximum']]);ck(f'{R}-{lev}-uniform',u['error']<1e-10,u['error']);ck(f'{R}-{lev}-characteristic',d['characteristic_residual']<1e-12,d['characteristic_residual'])
        errs=[r['transport']['error'] for r in rr];ords=[order(x,y) for x,y in zip(errs,errs[1:])];ck(f'{R}-nonlinear-convergence',errs[-1]<.025 and min(ords)>1,dict(errors=errs,orders=ords))
        errs=[r['balance']['relative_residual'] for r in rr];ords=[order(x,y) for x,y in zip(errs,errs[1:])];ck(f'{R}-momentum-residual',errs[-1]<.005 and min(ords)>1.7,dict(errors=errs,orders=ords))
        m=geometry(3,R);neg=adv(m,uniform=True,negative=True);lin=adv(m,linear=True);dif=adv(m,nmult=2);badA=balance(m,'advection');badC=balance(m,'coriolis')
        out.setdefault('controls',[]).append(dict(radius=R,wrong_face=neg,linear_flux=lin,half_dt=dif,missing_advective=badA,missing_coriolis=badC))
        ck(f'{R}-wrong-face',neg['error']>1e-3,neg);ck(f'{R}-linear-only',lin['error']>5*rr[1]['transport']['error'],lin);ck(f'{R}-missing-advection',badA['relative_residual']>5*rr[1]['balance']['relative_residual'],badA);ck(f'{R}-missing-coriolis',badC['relative_residual']>5*rr[1]['balance']['relative_residual'],badC);ck(f'{R}-half-dt',abs(dif['error']-rr[1]['transport']['error'])<.005,dif)
    out['passed']=sum(x['passed'] for x in out['checks']);out['failed']=len(out['checks'])-out['passed'];out['qualified_global']=False;(P/'NONLINEAR-RESULTS.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
