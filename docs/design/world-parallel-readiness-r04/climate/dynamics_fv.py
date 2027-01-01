"""Cell-centred spherical vector-invariant shallow-water prototype; explicit RK3.
Independent exact moving tilted solid-body equilibrium via inertial-frame transform
with a fixed centrifugal-equivalent topography. No moist physics or production."""
import numpy as np,json
from pathlib import Path
from scipy.sparse import coo_matrix
from run import geometry,unit,rotate
P=Path(__file__).parent; cfg=json.loads((P/'DYNAMIC-GATES.json').read_text());g=cfg['gravity_m_s2']
axis=unit(np.array([.3,.86,-.42])); tilt=unit(np.array([-.05,.04,1.]))
def rms(x,A):
    if x.ndim>1:x=np.sum(x*x,axis=1)
    else:x=x*x
    return np.sqrt(np.sum(A*x)/np.sum(A))
def regression(a,b):return np.log(a/b)/np.log(2)
class Model:
 def __init__(self,m,omega):
    self.m=m;p,A,B,R,a,b,L,D,q0,q1=[m[k] for k in ['p','A','B','R','a','b','L','D','q0','q1']]
    self.p=p;self.A=A;self.B=B;self.R=R;self.a=a;self.b=b;self.L=L
    self.mid=unit(q0+q1);self.n=unit(p[b]-p[a]);self.t=np.cross(self.mid,self.n)
    self.omega=omega;self.f=2*omega*(p@axis)
    # area-weighted least-squares tangent gradient; exactly zero on constants.
    ii=np.r_[a,b];jj=np.r_[b,a];d=p[jj]-p[ii];d-=np.sum(d*p[ii],axis=1)[:,None]*p[ii]
    wd=1/np.sum(d*d,axis=1);M=np.einsum('ni,nj->nij',p,p)
    np.add.at(M,ii,wd[:,None,None]*np.einsum('ni,nj->nij',d,d))
    c=np.einsum('nij,nj->ni',np.linalg.inv(M)[ii],wd[:,None]*d)/R
    self.G=[coo_matrix((np.r_[c[:,k],-c[:,k]],(np.r_[ii,ii],np.r_[jj,ii])),shape=(len(p),len(p))).tocsr() for k in range(3)]
    # Ambient linear fit: all three components reconstructed on spherical face
    # midpoint, then averaged. Exact for smooth solid-body velocity u=W x p.
    da=p[jj]-p[ii];wa=1/np.sum(da*da,axis=1);Ma=np.zeros((len(p),3,3))
    np.add.at(Ma,ii,wa[:,None,None]*np.einsum('ni,nj->nij',da,da))
    ca=np.einsum('nij,nj->ni',np.linalg.inv(Ma)[ii],wa[:,None]*da)
    self.VG=[coo_matrix((np.r_[ca[:,k],-ca[:,k]],(np.r_[ii,ii],np.r_[jj,ii])),shape=(len(p),len(p))).tocsr() for k in range(3)]
    self.oa=self.mid-p[a];self.ob=self.mid-p[b]
 def edge_velocity(self,u):
    grad=np.stack([G@u for G in self.VG],axis=1)
    return .5*(u[self.a]+u[self.b]+np.einsum('ni,nij->nj',self.oa,grad[self.a])+np.einsum('ni,nij->nj',self.ob,grad[self.b]))
 def vert(self,u):
    uf=self.edge_velocity(u)
    return (self.B@(self.L*np.sum(uf*self.t,axis=1)))/self.A
 def rhs(self,h,u,bottom,control=None):
    a,b=self.a,self.b;p=self.p
    uf=self.edge_velocity(u)
    f=self.f if control!='no_coriolis' else 0.
    vort=self.vert(u);zeta=vort if control!='no_relative_vorticity' else 0.
    d=-(self.B@(self.L*np.sum(uf*self.n,axis=1)*(h[a]+h[b])*.5))/self.A
    bern=g*(h+bottom)+.5*np.sum(u*u,axis=1)
    # Finite-volume face pressure gradient, consistent shared face metric
    # with correction for constant field on curved cells.
    face=.5*(bern[a]+bern[b]);grad=np.stack([(self.B@(self.L*face*self.n[:,k])-bern*(self.B@(self.L*self.n[:,k])))/self.A for k in range(3)],axis=-1)
    w=-(zeta+f)*np.cross(p,u).T;w=w.T-grad
    w-=np.sum(w*p,axis=1)[:,None]*p
    return d,w
 def step(self,h,u,bottom,dt,control):
    dh,du=self.rhs(h,u,bottom,control);a=h+dt*dh;b=u+dt*du
    dh,du=self.rhs(a,b,bottom,control);a=.75*h+.25*(a+dt*dh);b=.75*u+.25*(b+dt*du)
    dh,du=self.rhs(a,b,bottom,control);return h/3+2/3*(a+dt*dh),u/3+2/3*(b+dt*du)
 def invariants(self,h,u,bottom):
    z=self.vert(u)
    return np.array([np.sum(self.A*h),np.sum(self.A*(.5*h*np.sum(u*u,axis=1)+.5*g*h*h+g*h*bottom)),
       np.sum(self.A*(z+self.f)**2/(2*h)),np.sum(self.A*z)])
 def exact(self,t,case):
    p,R,om=self.p,self.R,self.omega;H=cfg['depth_m']
    if case=='moving':
        U=cfg['inertial_equatorial_speed_m_s'];a=rotate(tilt[None],axis,-om*t)[0]
        h=H-U*U/(2*g)*(p@a)**2
        u=U*np.cross(a,p)-om*R*np.cross(axis,p)
        bottom=(om*R)**2/(2*g)*(p@axis)**2
        absolute=2*U/R*(p@a)
    elif case=='steady':
        U=cfg['steady_equatorial_speed_m_s'];a=axis
        h=H-(om*R*U+.5*U*U)/g*(p@a)**2
        u=U*np.cross(a,p);bottom=np.zeros(len(p));absolute=2*(om+U/R)*(p@a)
    else:
        h=np.full(len(p),H);u=np.zeros_like(p);bottom=np.zeros(len(p));absolute=self.f
    return h,u,bottom,absolute/h
def run(m,case,nmult=1,control=None):
    R=m['R'];om=cfg['planet_equatorial_speed_m_s']/R;M=Model(m,om);A=m['A'];h,u,b,pv0=M.exact(0,case);h0=h.copy();u0=u.copy();I0=M.invariants(h,u,b)
    end=cfg['end_nondim']/om
    dt0=cfg['cfl']*np.min(m['D'])/(np.sqrt(g*h.max())+np.max(np.linalg.norm(u,axis=1)))
    steps=int(np.ceil(end/dt0))*nmult;dt=end/steps
    drift=np.zeros(4);min_h=float(h.min());max_energy_dynamic=0.
    vort_scale=np.sum(A*np.abs(M.f+M.vert(u)))+1e-30
    # Compare energy also against kinetic+height-anomaly energy (background hydrostatic offset masks drift).
    available=np.sum(A*(.5*h*np.sum(u*u,axis=1)+.5*g*(h-np.sum(A*h)/A.sum())**2))+1e-30
    for k in range(steps):
        h,u=M.step(h,u,b,dt,control)
        assert np.all(np.isfinite(h)) and min(h)>0,(case,k)
        I=M.invariants(h,u,b)
        delta=abs(I-I0); drift=np.maximum(drift,delta/np.array([I0[0],I0[1],I0[2]+1e-30,vort_scale]))
        max_energy_dynamic=max(max_energy_dynamic,float(delta[1]/available));min_h=min(min_h,float(h.min()))
    he,ue,be,pve=M.exact(end,case)
    hs=rms(he-np.sum(A*he)/A.sum(),A);us=rms(ue,A);ps=rms(pve,A)
    return dict(case=case,control=control,steps=steps,world_s=end,dt_s=dt,height_relative=float(rms(h-he,A)/max(hs,1)),velocity_relative=float(rms(u-ue,A)/max(us,1)),pv_relative=float(rms((M.vert(u)+M.f)/h-pve,A)/max(ps,1e-30)),height_absolute_m=float(rms(h-he,A)),velocity_absolute_m_s=float(rms(u-ue,A)),mass_relative=float(drift[0]),energy_relative=float(drift[1]),energy_dynamic_relative=max_energy_dynamic,potential_enstrophy_relative=float(drift[2]),vorticity_integral_relative=float(drift[3]),minimum_depth_m=min_h,tangent_velocity_max=float(np.max(abs(np.sum(u*M.p,axis=1)))),height_change_m=float(rms(h-h0,A)),velocity_change_m_s=float(rms(u-u0,A)))
def main():
 out={'scope':'rotating nonlinear shallow-water time stepping on spherical mesh; vector-invariant cell-centred discretization; no full atmosphere','runs':[],'controls':[],'checks':[],'global_qualified':False,'f06_qualified_rows_produced':0}
 def ck(n,ok,evidence):out['checks'].append(dict(name=n,passed=bool(ok),evidence=evidence))
 th=cfg['thresholds']
 for R in cfg['radius_m']:
    rows=[]
    for lev in cfg['levels']:
        m=geometry(lev,R);data={'radius_m':R,'level':lev,'cells':len(m['A']),'moving':run(m,'moving'),'steady':run(m,'steady'),'rest':run(m,'rest')};rows.append(data);out['runs'].append(data)
        print('run',R,lev,data['moving']['height_relative'],data['moving']['velocity_relative'],data['moving']['pv_relative'],flush=True)
        for c in ['moving','steady','rest']:
            r=data[c]
            for k in ['mass_relative','energy_relative','potential_enstrophy_relative','vorticity_integral_relative']:
                ck(f'{R}/{lev}/{c}/{k}',r[k]<th[k],r[k])
            ck(f'{R}/{lev}/{c}/positive_tangent',r['minimum_depth_m']>0 and r['tangent_velocity_max']<1e-10,[r['minimum_depth_m'],r['tangent_velocity_max']])
        r=data['rest'];ck(f'{R}/{lev}/rest',r['height_absolute_m']<1e-10 and r['velocity_absolute_m_s']<1e-10,[r['height_absolute_m'],r['velocity_absolute_m_s']])
    for c in ['moving','steady']:
        for k in ['height','velocity','pv']:
            vals=[row[c][k+'_relative'] for row in rows];orders=[float(regression(a,b)) for a,b in zip(vals,vals[1:])]
            ck(f'{R}/{c}/{k}_space',vals[-1]<th['finest_'+k+'_relative'] and min(orders)>th['minimum_space_order'],dict(values=vals,orders=orders))
    m=geometry(3,R);base=rows[1]['moving'];half=run(m,'moving',2);badc=run(m,'moving',control='no_coriolis');badv=run(m,'moving',control='no_relative_vorticity')
    out['controls'].append({'radius_m':R,'half_dt':half,'missing_coriolis':badc,'missing_relative_vorticity':badv})
    for name,r in [('no_coriolis',badc),('no_relative_vorticity',badv)]:
        ck(f'{R}/{name}',r['velocity_relative']>th['control_error_multiplier']*base['velocity_relative'],dict(baseline=base['velocity_relative'],control=r['velocity_relative']))
    ck(f'{R}/half_dt',abs(half['velocity_relative']-base['velocity_relative'])<.005,dict(baseline=base['velocity_relative'],half=half['velocity_relative']))
 out['passed']=sum(x['passed'] for x in out['checks']);out['failed']=len(out['checks'])-out['passed'];(P/'FV-RESULTS.json').write_text(json.dumps(out,indent=2)+'\n');print('checks',out['passed'],out['failed'])
if __name__=='__main__':main()
