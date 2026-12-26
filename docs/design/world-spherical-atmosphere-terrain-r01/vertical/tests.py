"""Run deterministic and independent loop-ledger verification; save compact traces."""
import json, hashlib, io, zipfile
from pathlib import Path
import numpy as np
import vertical as v
OUT=Path(__file__).resolve().parent
checks=[]; arrays={}
def check(name,ok,**details):
    checks.append(dict(name=name,passed=bool(ok),**details))
def extent(U):return np.r_[U.sum(axis=0), (U[:,0]-U[:,1]).sum()]
def relative(x,y):
    return float(np.max(np.abs(x-y)/np.maximum(1.,np.abs(y))))
def budget(a,b,L):
    # independent explicit face-by-face ledger, no vector algebra from solver implementation
    e=a.copy()
    for i in range(len(a)-1):
        x=L['down'][i]-L['up'][i]
        e[i]-=x;e[i+1]+=x
        e[i,3]-=L['heat_face'][i];e[i+1,3]+=L['heat_face'][i]
    e[0]+=L['top'];e[-1]+=L['bottom'];e[:,3]+=L['heat_external']
    x=L['top']+L['bottom'];x=x.copy();x[3]+=L['heat_external'].sum()
    global_expected=extent(a)+np.r_[x,x[0]-x[1]]
    return relative(b,e),relative(extent(b),global_expected)
def rejection(name,U,fn):
    old=U.copy(); rejected=False
    try: fn()
    except ValueError:rejected=True
    check(name,rejected and np.array_equal(U,old),reject=rejected)
U=v.state([800,1200,2500,4600],[225,245,270,295],[.0002,.002,.008,.015],[.1,.4,.8,.2])
Y,L=v.step(U,600.)
check('zero flux exact rest',np.array_equal(U,Y))
check('pressure monotonic and closure',np.all(np.diff(v.pressure(U))>0) and relative(np.diff(v.pressure(U)),v.G*U[:,0])<1e-12)
# Independent analytic two-box verification. Symmetric exchange exact exponential intensive decay,
# heat conductance separately tested to isolate each numerical operator.
ana={}
for kind in ['mix','heat']:
    start=v.state([1000,1000],[230,300],[.001,.019],[.2,.8])
    rate=.1 if kind=='mix' else 100.
    k=2*rate/1000 if kind=='mix' else 2*rate/(1000*v.CP)
    T0=v.intensive(start)
    target=T0.copy(); use=[1,2,3] if kind=='mix' else [3]
    for j in use:target[:,j]=T0[:,j].mean()+np.exp(-k*3600)*(T0[:,j]-T0[:,j].mean())
    errs=[]
    for dt in [300.,150.,75.,37.5]:
        Y=start.copy();series=[Y.copy()]
        for _ in range(round(3600/dt)):
            Y,_=v.step(Y,dt,down=rate if kind=='mix' else 0,up=rate if kind=='mix' else 0,conductance=rate if kind=='heat' else 0)
            series.append(Y.copy())
        e=np.mean(abs(v.intensive(Y)[:,use]-target[:,use])/np.maximum(1e-12,np.abs(target[:,use])))
        errs.append(float(e));arrays[f'{kind}_{dt:g}s']=np.array(series)
    orders=np.log2(np.array(errs[:-1])/errs[1:]);ana[kind]={'error':errs,'order':orders.tolist()}
    check(kind+' analytic refinement',np.all(np.diff(errs)<0) and np.min(orders)>.8,**ana[kind])
# Closed many-layer random transport, donor-cell flux recomputation and finite/bounded values
rng=np.random.default_rng(11801)
worst_local=worst_global=worst_donor=worst_q=worst_r=worst_bounds=0.
worst_heat_independent=0.
closed_max_cfl=0.
closed_series=[]
for case in range(64):
    n=int(rng.integers(2,12)); m=rng.uniform(100,2000,n)
    initial=v.state(m,rng.uniform(190,325,n),rng.uniform(.0001,.022,n),rng.uniform(.02,.98,n))
    U=initial.copy(); uni=v.state(m,np.linspace(200,300,n),.012,.6)
    for i in range(20):
        dt=60.;rate=.07*min(U[:,0].min(),uni[:,0].min())/dt
        down=rng.uniform(0,rate,n-1);up=rng.uniform(0,rate,n-1);K=rng.uniform(0,60,n-1)
        Y,L=v.step(U,dt,down,up,K); Z,_=v.step(uni,dt,down,up,K)
        loc,glob=budget(U,Y,L)
        worst_local=max(worst_local,loc);worst_global=max(worst_global,glob)
        original_intens=v.intensive(U)
        # Independent donor reconstruction: q,r,H from original m and source T.
        post=U.copy()
        for j in range(n-1):
            for d,src,dst,actual in [(down[j],j,j+1,L['down'][j]),(up[j],j+1,j,L['up'][j])]:
                _,q,r,T=original_intens[src]
                x=dt*d*np.array([1,q,r,v.CP*T+v.LV*q])
                worst_donor=max(worst_donor,relative(actual,x))
                post[src]-=x;post[dst]+=x
        for j in range(n-1):
            T1=(post[j,3]-v.LV*post[j,1])/(v.CP*post[j,0]);T2=(post[j+1,3]-v.LV*post[j+1,1])/(v.CP*post[j+1,0])
            hx=dt*K[j]*(T1-T2)
            worst_heat_independent=max(worst_heat_independent,abs(hx-L['heat_face'][j])/max(1.,abs(hx),abs(L['heat_face'][j])))
        ints=v.intensive(Y)[:,1:]
        ref=v.intensive(initial)[:,1:]
        worst_bounds=max(worst_bounds,float(np.max(np.maximum(ref.min(axis=0)-ints,ints-ref.max(axis=0)))))
        worst_q=max(worst_q,float(np.max(abs(v.intensive(Z)[:,1]-.012))))
        worst_r=max(worst_r,float(np.max(abs(v.intensive(Z)[:,2]-.6))))
        closed_max_cfl=max(closed_max_cfl,L['mass_CFL'].max(),L['heat_CFL'].max())
        U=Y;uni=Z
        if case==0:closed_series.append(Y.copy())
arrays['closed_case0']=np.array(closed_series)
check('1280 closed layer and global ledgers',max(worst_local,worst_global,worst_donor)<1e-12,local=worst_local,global_=worst_global,donor=worst_donor)
# Conductive comparison normalized by thermal energy flux, not by near-zero tiny cancellation
check('independent sensible heat face reconstruction',worst_heat_independent<1e-9,relative=worst_heat_independent)
check('1280 uniform tracer and closed convex envelope',max(worst_q,worst_r,worst_bounds)<1e-12,q_error=worst_q,r_error=worst_r,bound_excess=worst_bounds,max_CFL=float(closed_max_cfl))
# independent forced budget with top/bottom direction switches and atmosphere pressure response
U=v.state([800,1200,2500,4600],[225,245,270,295],[.0002,.002,.008,.015],[.1,.4,.8,.2])
worst_local=worst_global=worst_pressure=worst_bnd=0.; series=[U.copy()]; forced=[]
for i in range(100):
    dt=60.;top,bottom=rng.uniform(-.2,.2,2);Ti,qi,ri=rng.uniform(235,320),rng.uniform(.001,.02),rng.uniform(.02,.98)
    bT,bq,br=rng.uniform(235,320),rng.uniform(.001,.02),rng.uniform(.02,.98)
    inp=(Ti,qi,ri);inp2=(bT,bq,br)
    heat=rng.uniform(-300,600,len(U));down=rng.uniform(0,.3,len(U)-1);up=rng.uniform(0,.3,len(U)-1)
    Y,L=v.step(U,dt,down,up,ranK:=rng.uniform(0,50,len(U)-1),heat,top,bottom,inp,inp2)
    for mdot,own,compose,actual in [(top,U[0],inp,L['top']),(bottom,U[-1],inp2,L['bottom'])]:
        a=dt*mdot*(np.array([1,compose[1],compose[2],v.CP*compose[0]+v.LV*compose[1]]) if mdot>0 else own/own[0])
        worst_bnd=max(worst_bnd,relative(a,actual))
    local,glob=budget(U,Y,L)
    worst_local=max(worst_local,local);worst_global=max(worst_global,glob)
    actual=v.pressure(Y)[-1]-v.pressure(U)[-1];expected=v.G*dt*(top+bottom)
    worst_pressure=max(worst_pressure,abs(actual-expected))
    series.append(Y.copy())
    forced.append(np.r_[top,bottom,inp,inp2,heat,down,up,ranK])
    U=Y
arrays['forced_trace']=np.array(series);arrays['forced_drivers']=np.array(forced)
check('100 forced global/local/boundary ledgers',max(worst_local,worst_global,worst_bnd)<1e-12,local=worst_local,global_=worst_global,boundary=worst_bnd)
check('100 forced surface pressure closure',worst_pressure<1e-8,max_Pa=worst_pressure)
# CFL limiting, energy positivity, invalid composition rejection
U=v.state([100.,100.],[250.,300.],[.01,.02],[.1,.2])
Y,L=v.step(U,60,down=1.5)
check('mass exact 90% limiter',abs(L['mass_CFL'][0]-.9)<1e-14 and np.min(Y[:,0])>0 and relative(extent(Y),extent(U))<1e-12,CFL=L['mass_CFL'].tolist())
Y,L=v.step(U,60,conductance=.9*v.CP*100/60)
check('heat exact 90% limiter',np.min(v.intensive(Y)[:,3])>=250 and np.max(v.intensive(Y)[:,3])<=300 and relative(extent(Y),extent(U))<1e-12,CFL=L['heat_CFL'].tolist())
rejection('mass CFL reject',U,lambda:v.step(U,60,down=1.5001))
rejection('combined dual-face outgoing mass CFL reject',v.state([100]*3,[250]*3,[.01]*3),lambda:v.step(v.state([100]*3,[250]*3,[.01]*3),60,down=[0,1],up=[1,0]))
rejection('heat CFL reject',U,lambda:v.step(U,60,conductance=.9001*v.CP*100/60))
rejection('negative heat reject',U,lambda:v.step(U,60,heat=[-1e8,0]))
rejection('inflow no composition reject',U,lambda:v.step(U,60,top=1))
rejection('invalid composition reject',U,lambda:v.step(U,60,top=.1,top_in=(280,1.1,.1)))
rejection('negative flux reject',U,lambda:v.step(U,60,up=-1))
# remap independent pressure overlap by loop; remap same state, uniform and sharp layers
U=v.state([200.,1000.,800.,3000.,4000.],[210,230,270,290,305],[0.,.001,.004,.01,.02],[.1,.2,.8,.3,.9])
sp=v.pressure(U); target=np.linspace(sp[0],sp[-1],17);target[1]=target[0]+.01
V,L=v.remap(U,target)
W=np.zeros_like(V)
for j in range(len(W)):
    for i in range(len(U)):
        overlap=max(0.,min(target[j+1],sp[i+1])-max(target[j],sp[i]))
        W[j]+=overlap/(sp[i+1]-sp[i])*U[i]
uniform=v.state(U[:,0],275.,.012,.6); uni,L2=v.remap(uniform,target)
same,_=v.remap(U,sp)
split=np.sort(np.r_[sp,(sp[:-1]+sp[1:])/2]);R,_=v.remap(U,split);combined,_=v.remap(R,sp)
arrays['remap_source']=U;arrays['remap_target']=V;arrays['remap_pressure']=target
check('remap 5→16 incl 0.01Pa thin layer local integral',relative(V,W)<1e-12 and relative(extent(V),extent(U))<1e-12 and relative(v.pressure(V),target)<1e-12,local=relative(V,W),global_=relative(extent(V),extent(U)),pressure=relative(v.pressure(V),target))
check('remap uniform composition',np.max(abs(v.intensive(uni)-[1,.012,.6,275]))<1e-10)
check('remap same grid exact',np.array_equal(same,U))
check('remap split then aligned merge',relative(combined,U)<1e-12,error=relative(combined,U))
rejection('remap wrong surface pressure reject',U,lambda:v.remap(U,np.linspace(sp[0],sp[-1]+1,17)))
# 128 independent random pressure grids, varying layer count, mass range.
remap_worst=0.; pressure_worst=0.
for _ in range(128):
    n=int(rng.integers(2,18));m=10**rng.uniform(-1,3,n)
    U=v.state(m,rng.uniform(200,320,n),rng.uniform(.001,.03,n),rng.uniform(.01,.99,n))
    source=v.pressure(U)
    new=np.sort(np.r_[source[0],rng.uniform(source[0],source[-1],rng.integers(1,24)),source[-1]])
    V,_=v.remap(U,new)
    remap_worst=max(remap_worst,relative(extent(V),extent(U)))
    pressure_worst=max(pressure_worst,relative(v.pressure(V),new))
check('128 randomized conservative remaps',max(remap_worst,pressure_worst)<1e-12,global_=remap_worst,pressure=pressure_worst)
# No random or wall-clock data in saved output. npz deterministic timestamps, sorted members.
path=OUT/'traces.npz'
with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for key in sorted(arrays):
        buf=io.BytesIO();np.save(buf,arrays[key],allow_pickle=False)
        zi=zipfile.ZipInfo(key+'.npy',(1980,1,1,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED
        z.writestr(zi,buf.getvalue())
report=dict(checks=checks,passed=sum(x['passed'] for x in checks),total=len(checks),numpy=np.__version__,trace_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),source_sha256=hashlib.sha256((OUT/'vertical.py').read_bytes()).hexdigest(),contract_sha256=hashlib.sha256((OUT/'contract.md').read_bytes()).hexdigest())
(OUT/'review.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
print(json.dumps(report,indent=2))
if not all(x['passed'] for x in checks):raise SystemExit(1)
