from common import *
import numpy as np, importlib.util, sys, math
spec=importlib.util.spec_from_file_location('qa142climate',ROOT/'w142-climate/coupled-ice.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
r=[]
lf,cl,ci=334000.,4186.,2100.
# Build enthalpy from independently specified physical states rather than candidate's inverse.
rng=np.random.default_rng(14217)
for i in range(72):
    W=float(rng.uniform(.05,13000)); B=0. if i%2==0 else float(rng.uniform(1,1e6))
    branch=i%6
    if branch==0: I=0.;T=float(rng.uniform(0.01,59))
    elif branch==1:I=W;T=float(rng.uniform(-79,-0.01))
    elif branch==2:I=float(rng.uniform(.001,.999))*W;T=0.
    elif branch==3:I=0.;T=0.
    elif branch==4:I=W;T=0.
    else:I=W*(1-1e-9);T=0.
    L=W-I;H=B*T+cl*L*T+ci*I*T-lf*I
    try:
        t,l,s=m.phase(np.array([W]),np.array([H]),np.array([B]))
        h2=B*t+cl*l*t+ci*s*t-lf*s
        err=float(np.max(np.abs([t[0]-T,l[0]-L,s[0]-I])))
        ck(r,f'inverse {i}',err<1e-7 and abs(h2[0]-H)<1e-10*max(1.,abs(H)),{'branch':branch,'max_error':err})
    except BaseException as e:ck(r,f'inverse {i}',False,str(e))
for k,(w,h,b) in enumerate([(-1.,0.,10.),(float('nan'),0.,1.),(1.,float('inf'),1.),(1.,0.,float('nan')),(1.,0.,-1.),(0.,0.,0.)]):
    try:
        z=m.phase(np.array([w]),np.array([h]),np.array([b]));ck(r,'invalid phase '+str(k),False,str(z))
    except (ValueError,RuntimeError,AssertionError):ck(r,'invalid phase '+str(k),True)
# Paired latent heat exchange exact independent energy and mass bookkeeping.
W=np.array([8.,13.]); B=np.array([2e4,0.]); H=np.array([0.,-lf*13.]);initial=H.copy()
for i,d in enumerate([0.1,-0.1,lf*5,-lf*7,lf*3,lf*2,-lf*3]):
    H2=H+np.array([-d,d]);t,l,ice=m.phase(W,H2,B);candidate_h=B*t+cl*l*t+ci*ice*t-lf*ice
    ck(r,'paired exchange '+str(i),abs(candidate_h.sum()-initial.sum())<1e-6 and np.max(abs(l+ice-W))<1e-9 and min(l.min(),ice.min())>=0,{'temperatures':t.tolist(),'liquid':l.tolist(),'ice':ice.tolist()})
    H=H2
# Actual new irregular cold/mixed initialization and signed changing wind.
def tot(s):
    a,b=s['a'],s['b'];return np.array([a[0].sum()+b[0].sum(),a[1].sum()+b[1].sum()+s['W'].sum()+s['ro'].sum(),a[2].sum()+b[2].sum()+s['HS'].sum()+s['rh'].sum()])
def phase_ref(s):
    w=s['W'];h=s['HS'];bb=m.CB;t=[];ice=[]
    for ww,hh,bbb in zip(w,h,bb):
        if hh>=0:tt=hh/(bbb+cl*ww);ii=0.
        elif hh>-lf*ww:tt=0.;ii=-hh/lf
        else:tt=(hh+lf*ww)/(bbb+ci*ww);ii=ww
        t.append(tt);ice.append(ii)
    return np.array(t),np.array(ice)
def run_case(label,year,dtseq,capacity,cold,steps,irregular):
    try:s=m.initialise(capacity,cold)
    except BaseException as e:ck(r,label+' initialize',False,str(e));return
    # Mixed sea water and coastal soil explicitly set using the same state units.
    if irregular:
        t=np.where(np.arange(m.N)%4==0,-1.,2.)
        ice=np.where(np.arange(m.N)%4==1,s['W']*0.03,np.where(t<0,s['W'],0.))
        t=np.where(ice>0,np.where(ice==s['W'],t,0.),t)
        s['HS']=m.CB*t+cl*(s['W']-ice)*t+ci*ice*t-lf*ice
    base=tot(s);first_ice=phase_ref(s)[1];maxdef=np.zeros(3);sat=0.;error=None;max_phase_error=0.;max_ice=0.;frozen=0.;melted=0.;checkpoint=None
    for k in range(steps):
        dt=dtseq[k%len(dtseq)];u1,u2=((-5.,3.) if k%7>=3 else (4.,-2.)) if irregular else (5.,-3.)
        try:
            q=m.step(s,dt,year,u1,u2,ocap=capacity)
            if checkpoint is not None:m.step(checkpoint,dt,year,u1,u2,ocap=capacity)
        except BaseException as e:error={'step':k,'error':str(e)};break
        sat=max(sat,q['max_saturation_excess_mm'])
        diff=(tot(s)-base-np.array([0.,0.,s['SW']-s['OLR']]))/np.maximum(abs(base),1.)
        maxdef=np.maximum(maxdef,abs(diff))
        tref,iref=phase_ref(s);ta,li,ia=m.phase(s['W'],s['HS'],m.CB)
        max_phase_error=max(max_phase_error,float(np.max(abs(ta-tref))),float(np.max(abs(ia-iref))))
        max_ice=max(max_ice,float(ia.max()));frozen=max(frozen,float(s['freeze'].sum()));melted=max(melted,float(s['melt'].sum()))
        if k==47: checkpoint=m.load_bytes(m.state_bytes(s))
    detail={'steps_expected':steps,'steps_done':s['steps'],'max_relative_residual':maxdef.tolist(),'max_saturation_excess_mm':sat,'phase_error':max_phase_error,'max_ice':max_ice,'freeze':frozen,'melt':melted,'failure':error}
    ck(r,label+' actual complete',error is None and s['steps']==steps,detail)
    ck(r,label+' independent balances',all(maxdef<=np.array([1e-10,1e-10,1e-9])),detail)
    ck(r,label+' saturation',sat<=.001,detail)
    ck(r,label+' phase independent reconstruction',max_phase_error<1e-7,detail)
    ck(r,label+' finite mass',all(np.isfinite(x).all() for x in [s['W'],s['HS'],s['a'],s['b']]) and s['W'].min()>=0,detail)
    if checkpoint is not None:ck(r,label+' irregular split replay bit equal',all(np.array_equal(s[k],checkpoint[k]) for k in s),{'fields':len(s)})
    else:unknown(r,label+' replay','did not reach split checkpoint')
    if irregular:
        ck(r,label+' both phase directions exercised',frozen>0 and melted>0,detail)
    if not irregular and error is None:
        old=json.loads((ROOT/'w141-hydro/coupled-results.json').read_text())['cases']['56d_MUSCL_3600']
        ck(r,label+' old warm annual regression',abs(s['ev'].mean()-old['total_E_mm'])<1e-7 and abs(s['rain'].mean()-old['total_P_mm'])<1e-7,{'E':float(s['ev'].mean()),'P':float(s['rain'].mean()),'old_E':old['total_E_mm'],'old_P':old['total_P_mm']})
run_case('new heldout mixed irregular',56*86400,[900.,1800.,2700.,1200.],780.,True,360,True)
run_case('56d old annual',56*86400,[3600.],10000.,False,56*24,False)
# Independent 365 physical day previously not passed; a single new capacity + reversed tendency.
run_case('365d new long mixed holdout',365*86400,[3600.],2400.,True,365*24,True)
unknown(r,'actual global climate adoption','synthetic coastal ring only; no global flow, geography, fitted real climate, sea ice salinity/snow/motion')
write('climate',r)
