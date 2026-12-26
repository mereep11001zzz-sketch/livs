"""Independent periodic prescribed transport; exact cell-average and phase stratification.
No pressure/momentum/gradient response, no physical diffusion: diagnostic not Euler.
"""
import numpy as np
import json
from pathlib import Path
import moist125 as m
L=1600.; SPEED=20.; END=14.4
def state(T,rh,cond=0):
    d=1.; v=rh*float(m.rsat(T)); l=cond if T>=m.T0 else 0.; i=cond-l
    return np.array([d,v+cond,m.internal(T,d,v,l,i),v,l,i])
cases={"dry_smooth":(state(280,.05),state(295,.08),"smooth"),"wet_contact":(state(260,1,.0005),state(290,1,.001),"contact"),"wet_smooth":(state(260,1,.0005),state(290,1,.001),"smooth")}
# Coordinate is affine fraction of endpoint conserved quantities, so common flux preserves all.
def theta_exact(n,t,kind):
    x=np.linspace(0,L,n+1); dx=L/n; xx=x-SPEED*t
    if kind=="smooth":
        # theta=0.5+0.4 sin(2pi x/L)
        k=2*np.pi/L
        return .5+.4*(np.cos(k*xx[:-1])-np.cos(k*xx[1:]))/(k*dx)
    def primitive(y):
        # periodic unit step over [137, 937); interfaces deliberately not cell-aligned
        y=y-137
        return np.floor(y/L)*800+np.clip(y%L,0,800)
    return np.diff(primitive(xx))/dx
def mm(a,b):
    return np.where(a*b>0,np.sign(a)*np.minimum(abs(a),abs(b)),0)
def rhs(theta,dx,scheme):
    s=0 if scheme=="upwind" else mm(theta-np.roll(theta,1),np.roll(theta,-1)-theta)
    F=SPEED*(theta+0.5*s)
    return -(F-np.roll(F,1))/dx
def advect(n,dt,scheme,kind):
    dx=L/n; q=theta_exact(n,0,kind); q0=q.copy()
    steps=round(END/dt); assert abs(steps*dt-END)<1e-10
    worstmass=0; minq=float(q.min()); maxq=float(q.max())
    for _ in range(steps):
        v=q+dt*rhs(q,dx,scheme)
        q=.5*(q+v+dt*rhs(v,dx,scheme))
        worstmass=max(worstmass,abs(q.sum()-q0.sum())*dx)
        minq=min(minq,float(q.min()));maxq=max(maxq,float(q.max()))
    return q,worstmass,minq,maxq
def phases(theta,A,B):
    x=A[None,:]+theta[:,None]*(B-A)[None,:]
    E=m.equilibrium(x[:,0],x[:,1],x[:,2])
    return np.column_stack([E["v"],E["l"],E["i"]]), x
def inventory(ph,dx):
    return (ph.sum(0)*dx)
def main():
    rows=[]; profiles={}
    for name,(A,B,kind) in cases.items():
        # Contact's true subcell inventory = separately transported phases of both endpoint parcels.
        # Smooth exact physical inventory from high-accuracy fine subcell quadrature: instantaneous local equilibrium of continuous theta.
        nq=8192; truth=inventory(phases(theta_exact(nq,END,kind),A,B)[0],L/nq) if kind=="smooth" else .5*L*(A[3:]+B[3:])
        init_truth=truth # uniform periodic advection preserves phase absent mixing
        for dx in (200,100,50):
            n=round(L/dx); exact=theta_exact(n,END,kind)
            exact_phase,ex=phases(exact,A,B); base_inv=inventory(exact_phase,dx)
            init=theta_exact(n,0,kind); initial=inventory(phases(init,A,B)[0],dx)
            for dt in (.6,.3):
                for scheme in ("upwind","muscl"):
                    q,res,mn,mx=advect(n,dt,scheme,kind)
                    p,x=phases(q,A,B); val=inventory(p,dx)
                    init_x=A[None,:]+init[:,None]*(B-A)[None,:]
                    err=np.abs((x[:,:3].sum(0)-init_x[:,:3].sum(0))*dx)
                    # Vapor deficiency means artificial condensation (positive); negate evaporation.
                    row=dict(case=name,dx_m=dx,dt_s=dt,scheme=scheme,steps=round(END/dt),
                       theta_L1=float(np.mean(abs(q-exact))),theta_maxabs=float(np.max(abs(q-exact))),
                       min_theta=mn,max_theta=mx,theta_integral_residual=res,
                       dry_water_energy_abs_residual=err.tolist(),
                       true_vapor_kg_m2=float(truth[0]),exact_cell_vapor_kg_m2=float(base_inv[0]),initial_cell_vapor_kg_m2=float(initial[0]),
                       simulated_vapor_kg_m2=float(val[0]),averaging_condensation_kg_m2=float(truth[0]-base_inv[0]),
                       numerical_condensation_kg_m2=float(base_inv[0]-val[0]),
                       simulated_net_condensation_kg_m2=float(initial[0]-val[0]),
                       true_net_condensation_kg_m2=0.,
                       phase_inventory_kg_m2=val.tolist(),truth_phase_inventory_kg_m2=truth.tolist(),
                       no_phase_max=float(np.max(p[:,1:])),
                       mixed_cells=float(np.count_nonzero((q>1e-8)&(q<1-1e-8))))
                    rows.append(row)
                    if dt==.3:
                        profiles[f"{name}_{dx}_{scheme}"]=q
                        profiles[f"{name}_{dx}_exact"]=exact
    out=Path(__file__).parent
    (out/'results.json').write_text(json.dumps({"config":{"domain_m":L,"speed_m_s":SPEED,"duration_s":END,"scheme_time":"SSPRK2","case_endpoints":{k:[a.tolist(),b.tolist(),c] for k,(a,b,c) in cases.items()},"units":"integrated per unit cross-sectional area, kg/m² or J/m²; suffix kg_m2 represents one-dimensional per-area integral"},"rows":rows},indent=2))
    np.savez(out/'profiles.npz',**profiles)
if __name__=='__main__':main()
