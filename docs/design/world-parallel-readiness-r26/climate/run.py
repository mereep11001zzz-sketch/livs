import numpy as np
from scipy.spatial import ConvexHull,SphericalVoronoi
from scipy.sparse import coo_matrix,diags,eye
from scipy.sparse.linalg import factorized
from pathlib import Path
import json,hashlib,time,platform
P=Path(__file__).resolve().parent
C=json.loads((P/'GATES-FROZEN.json').read_text())
def unit(x): return x/np.linalg.norm(x,axis=-1,keepdims=True)
def ico(level):
    phi=(1+5**.5)/2
    p=unit(np.array([(0,s,t*phi) for s in [-1,1] for t in [-1,1]]+[(s,t*phi,0) for s in [-1,1] for t in [-1,1]]+[(t*phi,0,s) for s in [-1,1] for t in [-1,1]]))
    for k in range(level):
        faces=ConvexHull(p).simplices
        e=np.unique(np.sort(np.vstack([faces[:,[0,1]],faces[:,[1,2]],faces[:,[0,2]]]),axis=1),axis=0)
        p=np.vstack([p,unit(p[e[:,0]]+p[e[:,1]])])
    return p
def geometry(level,R):
    p=ico(level); hull=ConvexHull(p); faces=hull.simplices
    # ConvexHull outward unit normals are circumcentres on the sphere.
    q=hull.equations[:,:3]
    ed={}
    for k,t in enumerate(faces):
        for a,b in [(t[0],t[1]),(t[1],t[2]),(t[2],t[0])]:
            ed.setdefault(tuple(sorted([a,b])),[]).append(k)
    assert all(len(v)==2 for v in ed.values())
    edges=np.array(list(ed)); pair=np.array(list(ed.values())); a,b=edges.T
    q0,q1=q[pair[:,0]],q[pair[:,1]]
    theta=np.arccos(np.clip(np.sum(q0*q1,axis=1),-1,1))
    L=R*theta
    D=R*np.arccos(np.clip(np.sum(p[a]*p[b],axis=1),-1,1))
    A=SphericalVoronoi(p).calculate_areas()*R**2
    n=len(p); e=len(a); B=coo_matrix((np.r_[np.ones(e),-np.ones(e)],(np.r_[a,b],np.r_[np.arange(e),np.arange(e)])),shape=(n,e)).tocsr()
    # B outward flux sign; gradient is - B^T/D.
    Lap=diags(1/A)@B@diags(L/D)@B.T
    return dict(p=p,a=a,b=b,q0=q0,q1=q1,L=L,D=D,A=A,B=B,Lap=Lap,theta=theta,R=R,faces=len(faces))
def norm(x,A):return float(np.sqrt(np.sum(A*x*x)))
def wave(mesh,c,ell,Nperiod,steps,neg=False):
    p,A,B,L,D,R,Lap=[mesh[k] for k in ['p','A','B','L','D','R','Lap']]
    x,y,z=p.T
    initial=x+0.4*y+0.3*z if ell==1 else x*y+.5*z*x+.2*(x*x-y*y)
    # Wave equation h''=-c² L h; mode depth H absorbed into u and pressure variables.
    omega=c*np.sqrt(ell*(ell+1))/R; t=Nperiod*2*np.pi/omega; dt=t/steps
    hh=initial.copy(); u=np.zeros(len(L))
    # Implicit midpoint of two coupled conservative first-order equations.
    # h'=-B L u/A, u'=+c² B^T h/D.
    # solve (I+dt² c²/4 Lap) h_new=(I-dt²c²/4 Lap)h_old -dt Div(u)
    c2=c*c*(-1 if neg else 1)
    Id=eye(len(A),format='csc'); K=(dt*dt*c2/4)*Lap
    solve=factorized((Id+K).tocsc()); minus=Id-K
    H0=.5*c*c*np.sum(A*hh**2)
    m0=np.dot(A,hh); ma=np.dot(A,np.abs(hh))
    er=mr=0.; initialu=u.copy()
    for k in range(steps):
        hn=solve(minus@hh-dt*(B@(L*u))/A)
        un=u+dt*c2*(B.T@((hh+hn)*.5))/D
        hh,u=hn,un
        E=.5*(c*c*np.dot(A,hh**2)+np.dot(L*D,u*u))
        er=max(er,abs(E-H0)/H0); mr=max(mr,abs(np.dot(A,hh)-m0)/ma)
    exact=initial*np.cos(omega*t)
    err=norm(hh-exact,A)/norm(initial,A)
    # reverse exact same steps of midpoint (autonomous reversibility)
    for k in range(steps):
        hn=solve(minus@hh+dt*(B@(L*u))/A)
        un=u-dt*c2*(B.T@((hh+hn)*.5))/D
        hh,u=hn,un
    back=norm(hh-initial,A)/norm(initial,A)
    return dict(error=err,mass=mr,energy=er,reversal=back,steps=steps,world_s=t)
def rotate(p,axis,t):
    return p*np.cos(t)+np.cross(axis,p)*np.sin(t)+np.outer(p@axis,axis)*(1-np.cos(t))
def advection(mesh,neg=False,stepsmult=1,uniform=False):
    p,A,B,L,D,R,a,b,q0,q1,theta=[mesh[k] for k in ['p','A','B','L','D','R','a','b','q0','q1','theta']]
    # tilted solid-body velocity; rotation parameter radians. flux exact line integral.
    axis=unit(np.array([.3,.86,-.42]))
    normal=unit(p[b]-p[a])
    ri=(q0+q1)*np.tan(theta[:,None]/2)
    F=R*R*np.sum(np.cross(axis,ri)*normal,axis=1)
    if neg: F[0]*=-1
    div=B@F/A
    # equivalent sparse outgoing coefficients
    out=(B.maximum(0)@np.maximum(F,0)+(-B).maximum(0)@np.maximum(-F,0))/A
    w=unit(np.array([-.05,.04,1.])) # trajectory begins near geographic pole
    def field(z):return 1+0.4*(z@w)+.25*(z@w)**2
    h=np.ones(len(p)) if uniform else field(p)
    h0=h.copy(); end=2*np.pi; nstep=int(np.ceil(end*np.max(out)/.5))*stepsmult; dt=end/nstep
    def rhs(x):
        flux=F*np.where(F>=0,x[a],x[b]); return -(B@flux)/A
    for _ in range(nstep):
        q=h+dt*rhs(h); h=.5*(h+q+dt*rhs(q))
    exact=h0 # complete revolution
    mass=abs(np.dot(A,h-h0))/np.dot(A,h0)
    return dict(error=norm(h-exact,A)/norm(exact-1,A) if not uniform else float(np.max(abs(h-1))),mass=float(mass),minimum=float(h.min()),velocity_div_linf=float(np.max(abs(div))),steps=nstep,center_path_sample=rotate(w[None],axis,np.pi)[0].tolist())
def order(a,b):return float(np.log(a/b)/np.log(2))
def run():
    out={'config_sha256':hashlib.sha256((P/'GATES-FROZEN.json').read_bytes()).hexdigest(),'runs':[],'checks':[],'scope':'two-layer linear hydrostatic mode system on rotating-advection mesh; no Coriolis coupling, nonlinear momentum or compressible closure'}
    H=np.array(C['depth_m']); g=C['gravity_m_s2']; gp=C['reduced_gravity_m_s2']; M=np.array([[g,g],[g,g+gp]])
    K=np.sqrt(H)[:,None]*M*np.sqrt(H)[None,:]
    lam,V=np.linalg.eigh(K); speed=np.sqrt(lam)
    out['layer_mode_matrix']={'M':M.tolist(),'eigenvalues':lam.tolist(),'eigenvectors':V.tolist(),'speeds_m_s':speed.tolist(),'transformation_error':float(np.max(abs(V.T@K@V-np.diag(lam))))}
    for R in C['world_radii_m']:
        for lev in C['refinement_levels']:
            mesh=geometry(lev,R); A=mesh['A']; B=mesh['B']; p=mesh['p']
            rec=dict(radius_m=R,level=lev,cells=len(A),edges=len(mesh['L']),vertices=mesh['faces'],euler=len(A)-len(mesh['L'])+mesh['faces'],area_relative=float(abs(A.sum()-4*np.pi*R**2)/(4*np.pi*R**2)),rest_gradient=float(np.max(abs(B.T@np.ones(len(A))))),seam_edges=int(np.sum(np.abs(np.arctan2(p[mesh['a'],1],p[mesh['a'],0])-np.arctan2(p[mesh['b'],1],p[mesh['b'],0]))>np.pi)),pole_cells=int(np.sum(np.abs(p[:,2])>.9)))
            rec['waves']=[dict(mode=m,ell=l,**wave(mesh,c,l,.38,512)) for m,c in enumerate(speed) for l in [1,2]]
            rec['tracer']=advection(mesh);rec['uniform']=advection(mesh,uniform=True)
            out['runs'].append(rec)
            print('mesh',R,lev,'wave', [round(x['error'],6) for x in rec['waves']], 'tracer',round(rec['tracer']['error'],6),flush=True)
        mesh=geometry(3,R)
        # fixed grid independent temporal limit via spatial discrete exact eigenvector is handled below
        out.setdefault('negative',[]).append({'radius_m':R,'wave_sign':wave(mesh,speed[1],1,.08,128,neg=True),'tracer_flux_sign':advection(mesh,neg=True,uniform=True)})
    # temporal order: exact same semi-discrete matrix eigenfrequency; initial vector is a numerical eigenvector.
    from scipy.sparse.linalg import eigsh
    mesh=geometry(2,C['world_radii_m'][0]); A=mesh['A']; B=mesh['B']; L=mesh['L']; D=mesh['D']; R=mesh['R']; c=speed[1]
    sym=diags(1/np.sqrt(A))@B@diags(L/D)@B.T@diags(1/np.sqrt(A))
    eig,Z=eigsh(sym*R**2,k=8,which='SM',tol=1e-12,v0=np.linspace(.25,1.25,len(A)))
    # RK/CN scalar phase numerical solution exact when projected onto discrete eigenmode.
    i=np.argsort(eig)[1]; initial=Z[:,i]/np.sqrt(A); freq=c*np.sqrt(eig[i])/R
    # Integrate actual midpoint matrix and compare exact semi-discrete eigenmode.
    terr=[]
    for n in [16,32,64,128]:
        t=.37*2*np.pi/freq; dt=t/n; Id=eye(len(A),format='csc'); K=(dt*dt*c*c/4)*mesh['Lap']; solve=factorized((Id+K).tocsc())
        h=initial.copy();u=np.zeros(len(L))
        for _ in range(n):
            hh=solve((Id-K)@h-dt*(B@(L*u))/A)
            u+=dt*c*c*(B.T@((h+hh)/2))/D; h=hh
        terr.append({'steps':n,'error':norm(h-initial*np.cos(freq*t),A)/norm(initial,A)})
    out['time_convergence']=terr
    G=C['gates']; ck=out['checks']
    def check(name,ok,evidence): ck.append(dict(name=name,passed=bool(ok),evidence=evidence))
    for R in C['world_radii_m']:
        rr=[r for r in out['runs'] if r['radius_m']==R]
        for r in rr:
            suffix=f"{R}-{r['level']}"
            check('geometry-'+suffix,r['area_relative']<G['sphere_area_relative'] and r['euler']==2 and r['seam_edges']>0 and r['pole_cells']>0,{k:r[k] for k in ['area_relative','euler','seam_edges','pole_cells']})
            check('rest-'+suffix,r['rest_gradient']==0,r['rest_gradient'])
            check('wave-conservation-'+suffix,all(w['energy']<G['midpoint_energy_relative'] and w['mass']<G['mass_error_relative_to_initial_absolute_integral'] and w['reversal']<1e-11 for w in r['waves']),r['waves'])
            check('advection-'+suffix,r['uniform']['error']<G['tracer_uniform_linf'] and r['tracer']['mass']<G['tracer_mass_relative'] and r['tracer']['minimum']>=G['tracer_min'],[r['uniform'],r['tracer']])
        for j in range(4):
            errors=[r['waves'][j]['error'] for r in rr]; orders=[order(a,b) for a,b in zip(errors,errors[1:])]
            check('wave-space-'+str(R)+'-'+str(j),errors[-1]<G['wave_finest_relative_l2'] and min(orders)>G['wave_space_orders_min'],{'errors':errors,'orders':orders})
        errors=[r['tracer']['error'] for r in rr]; orders=[order(a,b) for a,b in zip(errors,errors[1:])]
        check('tracer-space-'+str(R),errors[-1]<G['tracer_finest_l2'] and min(orders)>G['tracer_space_orders_min'],{'errors':errors,'orders':orders})
    orders=[order(a['error'],b['error']) for a,b in zip(terr,terr[1:])]
    check('wave-time',min(orders)>G['wave_time_orders_min'],orders)
    for r in out['negative']:
        check('negative-detection-'+str(r['radius_m']),r['wave_sign']['energy']>G['midpoint_energy_relative'] and r['tracer_flux_sign']['error']>G['tracer_uniform_linf'],r)
    out['summary']={'pass':sum(x['passed'] for x in ck),'fail':sum(not x['passed'] for x in ck),'Q01':'PARTIAL_LOCAL_NOT_QUALIFIED','qualified_global':False}
    (P/'RESULTS.json').write_text(json.dumps(out,indent=2)+'\n')
    print(out['summary'])
if __name__=='__main__':run()
