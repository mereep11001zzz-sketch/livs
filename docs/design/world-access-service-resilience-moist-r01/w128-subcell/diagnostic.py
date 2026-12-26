"""Pure translation benchmark: transport phase separate from invariant total water,
and measure the local phase adjustment after each conservative SSPRK2 step.
Retained-state parcels have exact geometric overlap remap, no physical diffusion."""
from benchmark import *
import time
def step(q,dx,dt,scheme):
    v=q+dt*rhs(q,dx,scheme)
    return .5*(q+v+dt*rhs(v,dx,scheme))
def fixed_advect(n,dt,scheme,kind,A,B):
    dx=L/n; q=theta_exact(n,0,kind)
    p,_=phases(q,A,B); init=q.copy(); p0=p.copy()
    gross=np.zeros(2); ledger=0.; mn=q.min(); mx=q.max(); phase_mn=float(p.min())
    for _ in range(round(END/dt)):
        qq=step(q,dx,dt,scheme)
        vap=step(p[:,0],dx,dt,scheme)
        pp,_=phases(qq,A,B)
        delta=vap-pp[:,0]
        gross+=dx*np.array([np.maximum(delta,0).sum(),np.maximum(-delta,0).sum()])
        ledger=max(ledger,abs((p[:,0]-vap).sum()*dx))
        mn=min(mn,float(qq.min())); mx=max(mx,float(qq.max()))
        phase_mn=min(phase_mn,float(pp.min()),float(vap.min()))
        q,p=qq,pp
    return q,p,p0,gross,ledger,mn,mx,phase_mn,init
def primitive_phase(a,b,t,n,kind,A,B):
    # Parcel intervals are retained (geometric overlap, no mixing).
    if kind=='contact':
        edges=np.array([0.,137.,937.,L]); theta=np.array([0.,1.,0.])
    else:
        edges=np.linspace(0,L,n*8+1); theta=theta_exact(n*8,0,kind)
    p,_=phases(theta,A,B); dx=L/n
    # Compute equivalent periodic integral of piecewise constant state for each output cell.
    val=np.column_stack([theta,p])
    c=np.vstack([np.zeros(4),np.cumsum(val*np.diff(edges)[:,None],axis=0)])
    def integrate(z):
        k=np.floor(z/L); r=z%L; j=np.searchsorted(edges,r,side='right')-1
        return k[:,None]*c[-1]+c[j]+(r-edges[j])[:,None]*val[j]
    targets=np.linspace(0,L,n+1)-SPEED*t
    return np.diff(integrate(targets),axis=0)/dx,theta,p
def run_subcell(n,dt,kind,A,B):
    init,_,_=primitive_phase(0,0,0,n,kind,A,B)
    prev=init; gross=np.zeros(2); ledger=0; mn=1;mx=0; pmn=1
    # Explicit remap each time from retained segments. Gross local phase source is zero:
    # each parcel has immutable thermodynamic state, no equilibration of overlaps.
    for j in range(1,round(END/dt)+1):
        new,theta,pp=primitive_phase(0,0,j*dt,n,kind,A,B)
        ledger=max(ledger,abs((new[:,1]-prev[:,1]).sum()*L/n))
        mn=min(mn,float(theta.min()),float(new[:,0].min()))
        mx=max(mx,float(theta.max()),float(new[:,0].max()))
        pmn=min(pmn,float(pp.min()),float(new[:,1:].min()))
        prev=new
    return new[:,0],new[:,1:],init[:,1:],gross,ledger,mn,mx,pmn,init[:,0]
def main():
    rows=[]; arrays={}
    for name,(A,B,kind) in cases.items():
        nq=16384
        true=inventory(phases(theta_exact(nq,END,kind),A,B)[0],L/nq) if kind=='smooth' else .5*L*(A[3:]+B[3:])
        for dx in [200,100,50]:
            n=round(L/dx)
            truth_q=theta_exact(n,END,kind)
            exactp,_=phases(truth_q,A,B); exactv=inventory(exactp,dx)[0]
            for dt in [.6,.3]:
                for scheme in ['upwind','muscl','retained']:
                    f=run_subcell(n,dt,kind,A,B) if scheme=='retained' else fixed_advect(n,dt,scheme,kind,A,B)
                    q,p,p0,gross,led,mn,mx,pmn,init=f
                    v=inventory(p,dx); initv=inventory(p0,dx); net=initv[0]-v[0]
                    xx=A[None,:]+q[:,None]*(B-A)[None,:]; x0=A[None,:]+init[:,None]*(B-A)[None,:]
                    er=np.max(np.abs((xx[:,:3].sum(0)-x0[:,:3].sum(0))*dx)/np.maximum(np.abs(x0[:,:3].sum(0)*dx),1))
                    rs=dict(case=name,dx_m=dx,dt_s=dt,scheme=scheme,steps=round(END/dt),min_theta=float(mn),max_theta=float(mx),min_phase=float(pmn),max_condensed=float(p[:,1:].max()),dry_water_energy_relative=float(er),phase_transport_ledger=float(led),theta_L1=float(np.abs(q-truth_q).mean()),true_vapor_kg_m2=float(true[0]),cell_average_vapor_kg_m2=float(exactv),final_vapor_kg_m2=float(v[0]),initial_vapor_kg_m2=float(initv[0]),gross_cond_kg_m2=float(gross[0]),gross_evap_kg_m2=float(gross[1]),net_cond_kg_m2=float(net),gross_net_residual_kg_m2=float(net-(gross[0]-gross[1])),truth_inventory_kg_m2=true.tolist(),final_inventory_kg_m2=v.tolist(),true_condensation_kg_m2=0.,final_vapor_error_kg_m2=float(true[0]-v[0]),exact_cell_average_error_kg_m2=float(true[0]-exactv),initial_representation_error_kg_m2=float(true[0]-initv[0]))
                    rows.append(rs)
                    if dt==.3:
                        qkey=f'{name}_{dx}_{scheme}'
                        arrays[qkey+'_theta']=q; arrays[qkey+'_phase']=p;arrays[qkey+'_truth_theta']=truth_q
    out=Path(__file__).parent
    (out/'results.json').write_text(json.dumps(dict(config=dict(domain_m=L,speed_m_s=SPEED,duration_s=END,dt_s=[.6,.3],smooth_retained_subcells_per_coarse=8,units="kg or J per m² cross-sectional area; phase source from vapor transport to equilibrium"),rows=rows),indent=2))
    np.savez(out/'profiles.npz',**arrays)
if __name__=='__main__':main()
