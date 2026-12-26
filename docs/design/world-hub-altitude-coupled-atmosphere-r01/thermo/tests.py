import json, hashlib, io, zipfile
from pathlib import Path
import numpy as np
from numpy.polynomial.legendre import leggauss
import coupling as x
import thermo119 as t
OUT=Path(__file__).resolve().parent
checks=[];arrays={}
def chk(name,ok,**details):checks.append(dict(name=name,passed=bool(ok),**details))
def rel(a,b):
    return float(np.max(abs(np.asarray(a)-b)/np.maximum(1.,abs(np.asarray(b)))))
def U(cols):return np.array([c['U'] for c in cols])
def totals(cols):
    s=U(cols).sum(axis=(0,1));return np.r_[s,s[0]-s[1]]
def init(n=3):
    return [x.make(t.state([2000+100*i,4000-100*i],[320+3*i,308-i],[.004+.002*i,.012+.001*i],[.1+.12*i,.8-.08*i]),7000.) for i in range(n)]
def readback(cols):
    max_h=max_rel=0.;min_val=1e99
    for c in cols:
        C=t.column(c['a'],c['p']);max_h=max(max_h,abs(C['height']-c['height']))
        max_rel=max(max_rel,rel(x.extent(c['a'],c['p']),c['U']),abs(C['E']-(C['enthalpy'].sum()-c['p']*C['height']))/C['E'])
        min_val=min(min_val,*C['Ttop'],*C['Tbottom'],*C['rho_top'],*C['rho_bottom'],*C['dz'],*c['a'][:,0])
    return max_h,max_rel,min_val
def independent(old,new,L,dt,h,dn,up,heat):
    prev=U(old);post=prev.copy();n=len(old);fluxerr=flow_workerr=displacementerr=0.
    C=[t.column(c['a'],c['p']) for c in old];D=[t.column(c['a'],c['p']) for c in new]
    # Independent specific static enthalpy using mass-average elevation, not solver energy variable.
    def f(src,j,rate,vertical=None):
        c=C[src];a=old[src]['a'];m,theta,q,r=a[j]
        if vertical is None:
            avgT=c['Tmean'][j];avgz=c['potential'][j]/(t.G*m)
        else:
            face=1 if vertical=='down' else 0
            avgT=c['Tbottom'][j] if face==1 else c['Ttop'][j]
            avgz=c['z'][1]
        F=dt*rate*np.array([1,q,r,c['cp'][j]*avgT+t.EV*q+t.G*avgz])
        return F,dt*rate*c['R'][j]*avgT
    for i in range(n):
        j=(i+1)%n
        for layer in range(2):
            src=i if h[i,layer]>=0 else j
            F,W=f(src,layer,h[i,layer])
            fluxerr=max(fluxerr,rel(F,L['horizontal'][i,layer]))
            flow_workerr=max(flow_workerr,rel(W,L['horizontal_flow_work'][i,layer]))
            post[i,layer]-=F;post[j,layer]+=F
        for src,dst,rate,name,s in [(0,1,dn[i],'down','down'),(1,0,up[i],'up','up')]:
            F,W=f(i,src,rate,s)
            fluxerr=max(fluxerr,rel(F,L['vertical_'+name][i]))
            flow_workerr=max(flow_workerr,rel(W,L['vertical_'+name+'_flow_work'][i]))
            post[i,src]-=F;post[i,dst]+=F
        pm=(C[i]['p'][1]+D[i]['p'][1])/2;dz=D[i]['z'][1]-C[i]['z'][1]
        W=pm*dz
        # Near-zero W cancellation is judged against layer energy scale, not tiny interface work.
        displacementerr=max(displacementerr,abs(W-L['interface_displacement_work'][i])/max(1.,prev[i,:,3].sum()))
        post[i,0,3]+=W;post[i,1,3]-=W
        post[i,:,3]+=dt*heat[i]
    loc=rel(U(new),post);tot=totals(old);tot[3]+=dt*heat.sum()
    glob=rel(totals(new),tot)
    mrel=rel(totals(new)[[0,1,2,4]],tot[[0,1,2,4]])
    return loc,glob,mrel,fluxerr,flow_workerr,displacementerr
A=init();B,L=x.step(A,60)
chk('rest exact extensive and hydrostatic state',np.array_equal(U(A),U(B)) and all(np.array_equal(a['a'],b['a']) and a['p']==b['p'] for a,b in zip(A,B)))
a=x.make(t.state([2000,4000],[315,315],.009,.7),7000.);A=[a for _ in range(4)]
h=np.tile([.2,-.3],(4,1));dn=np.full(4,.2);up=np.full(4,.2);heat=np.zeros((4,2))
B,L=x.step(A,90,h,dn,up,heat)
# Same theta and composition at common vertical face; opposing mass flows cancel. 
chk('uniform periodic horizontal counterflow + balanced vertical exchange',rel(U(B),U(A))<1e-12 and max(readback(B)[:2])<1e-7,error=rel(U(B),U(A)))
# Explicit horizontal unequal states + periodic transport both signs; vertical-only with zero horizontal path separately.
A=init(3);cases={}
for name,h,dn,up,heat in [
 ('horizontal',np.array([[.2,-.3],[-.1,.4],[.3,-.2]]),np.zeros(3),np.zeros(3),np.zeros((3,2))),
 ('vertical',np.zeros((3,2)),np.array([.2,.1,.15]),np.array([.05,.2,.08]),np.zeros((3,2))),
 ('forced',np.zeros((3,2)),np.zeros(3),np.zeros(3),np.array([[30.,-40.],[50.,10.],[-20.,5.]]))]:
 B,L=x.step(A,90,h,dn,up,heat);e=independent(A,B,L,90,h,dn,up,heat)
 hh,er,mi=readback(B);cases[name]=e
 chk(name+' actual coupled independent local/global/shared-work ledgers',max(e)<1e-11 and e[2]<1e-12 and hh<1e-7 and er<1e-11 and mi>0 and not np.array_equal(U(A),U(B)),local=e[0],global_=e[1],mass=e[2],flux=e[3],flow_work=e[4],displacement_work=e[5],height_error_m=hh,hydrostatic=er,max_abs_displacement_work_J_m2=float(np.max(abs(L['interface_displacement_work']))))
 arrays[name+'_state_before']=U(A);arrays[name+'_state_after']=U(B);arrays[name+'_displacement_work']=L['interface_displacement_work']
# Random repeated columns with prescribed low CFL; forced heat on alternate cases; actual trace.
rng=np.random.default_rng(12001);worst=np.zeros(6);height=hydro=0.;min_pos=1e99;cfl=0.;trace=[];drivers=[]
for case in range(16):
 n=int(rng.integers(2,6));A=[]
 for _ in range(n):
    A.append(x.make(t.state(rng.uniform([1500,3000],[3000,5000]),rng.uniform([300,290],[345,320]),rng.uniform(.001,.022,2),rng.uniform(.02,.98,2)),7000.))
 if case==0:trace.append(U(A))
 for it in range(12):
    dt=60.;h=rng.uniform(-.15,.15,(n,2));dn=rng.uniform(0,.12,n);up=rng.uniform(0,.12,n);heat=rng.uniform(-200,300,(n,2)) if case%2 else np.zeros((n,2))
    B,L=x.step(A,dt,h,dn,up,heat);worst=np.maximum(worst,independent(A,B,L,dt,h,dn,up,heat))
    he,hy,mi=readback(B);height=max(height,he);hydro=max(hydro,hy);min_pos=min(min_pos,mi);cfl=max(cfl,L['CFL'].max())
    if case==0:
        trace.append(U(B));drivers.append(np.c_[h,dn,up,heat])
    A=B
arrays['random_trace_case0']=np.array(trace);arrays['random_drivers_case0']=np.array(drivers)
chk('192 random multi-column steps closed/forced with independent ledgers',np.max(worst)<1e-11 and worst[2]<1e-12 and height<1e-7 and hydro<1e-11 and min_pos>0,local=worst[0],global_=worst[1],mass=worst[2],donor_flux=worst[3],flow_pressure_work=worst[4],interface_work=worst[5],height_error_m=height,hydrostatic=hydro,min_positive=min_pos,max_CFL=float(cfl))
# Numerical pressure remap independent 64-point integration over old pressure intervals.
g,w=leggauss(64);worst_loc=worst_g=worst_m=worst_h=0.;rtrace=[]
for k in range(32):
 a=t.state(rng.uniform([1500,3000],[3000,5000]),rng.uniform([300,290],[345,320]),rng.uniform(.001,.025,2),rng.uniform(.02,.98,2))
 C=x.make(a,7000.);P=t.column(a,C['p']);m=a[:,0];new_top=m[0]*rng.uniform(.8,1.2)
 N,L=x.remap(C,new_top);ps=P['p'];tar=[ps[0],ps[0]+t.G*new_top,ps[-1]]
 S=np.zeros((2,2,4))
 for j in range(2):
  for i in range(2):
   lo=max(tar[j],ps[i]);hi=min(tar[j+1],ps[i+1])
   if hi<=lo:continue
   pp=(lo+hi)/2+(hi-lo)/2*g;ww=w*(hi-lo)/2/t.G;T=a[i,1]*(pp/t.P0)**P['k'][i]
   z=P['z'][i+1]+P['cp'][i]/t.G*(P['Tbottom'][i]-T)
   S[j,i]=[ww.sum(),ww.sum()*a[i,2],ww.sum()*a[i,3],ww@(P['cv'][i]*T+t.EV*a[i,2]+t.G*z)]
 worst_loc=max(worst_loc,rel(N['U'],S.sum(axis=1)),rel(L['overlap_U'],S))
 worst_g=max(worst_g,rel(N['U'].sum(axis=0),C['U'].sum(axis=0)))
 worst_m=max(worst_m,rel(N['U'][:,0],L['target_mass']))
 worst_h=max(worst_h,readback([N])[0])
 rtrace.append(np.stack([C['U'],N['U']]))
arrays['remap_32']=np.array(rtrace)
chk('32 remaps independent pressure interval quadrature and conservation',max(worst_loc,worst_g)<1e-11 and worst_m<1e-12 and worst_h<1e-7,local=worst_loc,global_=worst_g,target_mass=worst_m,height_error_m=worst_h)
A=init()[0];B,L=x.remap(A,A['U'][0,0]);chk('same mass partition remap exact',np.array_equal(A['U'],B['U']))
# Actual multi-stage flow/remap/mix coupling in same run. Remap is a numerical
# partition change, not physical exchange. Recompute independent hydrostatic ledgers after remap.
worst_ledger=worst_total=worst_mass=worst_height=0.;seq=[]
for k in range(12):
 A=init(3);h=rng.uniform(-.12,.12,(3,2));zeros=np.zeros(3);heat=rng.uniform(-50,100,(3,2));dt=60.
 B,L=x.step(A,dt,h,zeros,zeros,heat)
 worst_ledger=max(worst_ledger,*independent(A,B,L,dt,h,zeros,zeros,heat))
 C=[x.remap(b,b['U'][0,0]*rng.uniform(.9,1.1))[0] for b in B]
 worst_total=max(worst_total,rel(totals(C),totals(B)))
 down=rng.uniform(0,.12,3);up=rng.uniform(0,.12,3)
 D,L=x.step(C,dt,np.zeros((3,2)),down,up,np.zeros((3,2)))
 worst_ledger=max(worst_ledger,*independent(C,D,L,dt,np.zeros((3,2)),down,up,np.zeros((3,2))))
 expect=totals(A);expect[3]+=dt*heat.sum()
 worst_total=max(worst_total,rel(totals(D),expect))
 worst_mass=max(worst_mass,rel(totals(D)[[0,1,2,4]],expect[[0,1,2,4]]))
 worst_height=max(worst_height,readback(D)[0]);seq.append(np.array([U(A),U(B),U(C),U(D)]))
arrays['sequential_transport_remap_exchange']=np.array(seq)
chk('12 sequential horizontal heat/remap/vertical exchange integrations',worst_ledger<1e-11 and worst_total<1e-11 and worst_mass<1e-12 and worst_height<1e-7,independent_local_ledger=worst_ledger,total=worst_total,mass=worst_mass,height_error_m=worst_height)
# Exact permitted mass-CFL at uniform periodic through-flow, both columns and layers.
a=x.make(t.state([2000,4000],[315,315],.009,.7),7000.);AA=[a for _ in range(3)]
h=np.tile(.9*a['U'][:,0]/60,(3,1));BB,LL=x.step(AA,60,h)
chk('90 percent donor CFL uniform through-flow',rel(U(AA),U(BB))<1e-12 and np.max(LL['CFL'])<=.9,relative=rel(U(AA),U(BB)),CFL=float(np.max(LL['CFL'])))

def reject(name,cols,fn):
 before=U(cols).copy();ok=False
 try:fn()
 except ValueError:ok=True
 chk(name,ok and np.array_equal(U(cols),before))
A=init(2)
reject('combined horizontal/vertical donor CFL rejection',A,lambda:x.step(A,60,[[30.,0.],[0.,0.]],down=[10.,0.]))
reject('infeasible negative total energy rejected',A,lambda:x.step(A,60,heat=-1e12))
reject('negative vertical flux rejected',A,lambda:x.step(A,60,up=-1.))
reject('nonfinite flux rejected',A,lambda:x.step(A,60,horizontal=np.nan))
reject('invalid remap partition rejected',A,lambda:x.remap(A[0],0.))
# Time refinement under fixed flows, same physical end time. No exact dynamic solution claimed.
ends=[];works=[]
for dt in [60.,30.,15.,7.5]:
 A=init(3);Wtot=np.zeros(3)
 for _ in range(round(360/dt)):
    A,L=x.step(A,dt,np.array([[.15,-.1],[-.1,.12],[.1,-.08]]),[.09,.05,.08],[.04,.08,.06],[[20.,-40.],[50.,10.],[-20.,5.]])
    Wtot+=L['interface_displacement_work']
 ends.append(U(A));works.append(Wtot)
errs=[float(np.mean(abs(ends[i+1]-ends[i])/np.maximum(1.,abs(ends[i+1])))) for i in range(3)]
orders=np.log2(np.array(errs[:-1])/errs[1:])
chk('prescribed exchange + midpoint work time refinement diagnostic',np.all(np.diff(errs)<0) and np.min(orders)>.7,L1_adjacent=errs,orders=orders.tolist(),work_endpoints_J_m2=np.array(works).tolist())
arrays['refined_endpoints']=np.array(ends);arrays['refined_work']=np.array(works)
path=OUT/'traces.npz'
with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for key in sorted(arrays):
    b=io.BytesIO();np.save(b,arrays[key],allow_pickle=False);zi=zipfile.ZipInfo(key+'.npy',(1980,1,1,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b.getvalue())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
report=dict(checks=checks,passed=sum(c['passed'] for c in checks),total=len(checks),trace_sha256=sha(path),source_sha256=sha(OUT/'coupling.py'),dependency_sha256=sha(OUT/'thermo119.py'),contract_sha256=sha(OUT/'contract.md'),numpy=np.__version__,scipy=__import__('scipy').__version__)
(OUT/'review.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
if not all(c['passed'] for c in checks):raise SystemExit(1)
