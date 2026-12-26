"""Exact W124 B flux and state solver copied without modification for full regression.
New audit runs every timestep; no new physics, no retuned gates."""
from pathlib import Path
import json,hashlib,io,zipfile,concurrent.futures
import numpy as np
import air124_wall as a
import w123_air as b
OUT=Path(__file__).resolve().parent
LAPS={'stable':.0065,'neutral':a.G/a.CP,'unstable':.013}
CASES=[('unstable',24,48,.045,180),('stable',24,48,.045,180),('neutral',24,48,.045,180),('unstable',48,96,.0225,54),('unstable',12,24,.09,54),('unstable',24,48,.0225,54),('unstable',24,48,.045,54)]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rel(x,y):return float(np.max(abs(np.asarray(x)-y)/np.maximum(1,abs(np.asarray(y)))))
def vals(U,R):
    T=a.totals(U,R);return np.array([T[k] for k in ['mass','mx','mz','E','tracer']])
def budget(U,V,R,L):
    dt=L['dt'];X=L['Fx'];Z=L['Fz'];dA=R['dx']*R['dz']
    pred=U-dt/R['dx']*(X-np.roll(X,1,axis=1))-dt/R['dz']*(Z[1:]-Z[:-1]);pred[...,2]+=dt*L['gravity']
    v0=vals(U,R);v1=vals(V,R)
    target=v0+np.array([0,0,dt*(L['gravity'].sum()*dA-R['dx']*(Z[-1,:,2].sum()-Z[0,:,2].sum())),0,0])
    ms=max(1.,float(np.sum(abs(U[...,1:3]))*dA),float(np.sum(abs(V[...,1:3]))*dA),abs(L['gravity'].sum()*dt*dA),dt*R['dx']*np.sum(abs(Z[[0,-1],:,2])))
    ef=max(rel(X[...,3],L['Lx']['energy_adv_no_pressure']+L['Lx']['pressure_work']+L['Lx']['energy_diff']),rel(Z[...,3],L['Lz']['energy_adv_no_pressure']+L['Lz']['pressure_work']+L['Lz']['energy_diff']))
    wall=float(np.max(abs(Z[[0,-1]][:,:,[0,1,3,4]])))
    return np.array([rel(V,pred),rel(v1[[0,3,4]],target[[0,3,4]]),float(np.max(abs(v1[1:3]-target[1:3])))/ms,ef,wall])
def run(case):
    label,nz,nx,dt,dur=case
    R=a.refs(nz,nx,dx=4800/nx,dz=2400/nz,lapse=LAPS[label])
    U=a.initial_wave(R);origin=U.copy();z=R['zc'][:,None];v0=a.primitive(U,z)[2];base=a.theta(U,R);T0=a.totals(U,R)
    n=round(dur/dt);series=[];worst=np.zeros(5);mins=np.full(3,np.inf);tag=[1.,0.];energy_errors=[];mass_errors=[];tracer_errors=[];sample=max(1,round(4.5/dt))
    acc_adv=acc_diff=acc_tag=acc_mass=0.;mid=nz//2
    for i in range(n+1):
        rho,u,w,p,r=a.primitive(U,z);T=a.totals(U,R)
        mins=np.minimum(mins,[rho.min(),(p/(rho*a.R)).min(),p.min()]);tag=[min(tag[0],float(r.min())),max(tag[1],float(r.max()))]
        energy_errors.append(abs(T['E']-T0['E'])/T0['E']);mass_errors.append(abs(T['mass']-T0['mass'])/T0['mass']);tracer_errors.append(abs(T['tracer']-T0['tracer'])/T0['tracer'])
        if i%sample==0 or i==n:
            proj=float(np.sum(w*v0)/np.sum(v0*v0));series.append([i*dt,float(np.sqrt(np.mean(w**2))),proj,float(np.sqrt(np.mean((a.theta(U,R)-base)**2))),T['kinetic'],T['gravity'],T['internal'],float(np.sqrt(np.mean(u**2))),T['E'],T['mass'],T['tracer']])
        if i==n:break
        V,L=a.step(U,R,dt)
        worst=np.maximum(worst,budget(U,V,R,L))
        f=dt*R['dx']
        acc_adv+=float(np.sum(abs(L['Lz']['mass_adv'][mid])))*f
        acc_diff+=float(np.sum(abs(L['Lz']['mass_diff'][mid])))*f
        acc_tag+=float(np.sum(L['Fz'][mid,:,4]))*f
        acc_mass+=float(np.sum(L['Fz'][mid,:,0]))*f
        U=V
    series=np.array(series);T1=a.totals(U,R)
    dA=R['dx']*R['dz'];dm=float((U[:mid,:,0].sum()-origin[:mid,:,0].sum())*dA)+acc_mass;dq=float((U[:mid,:,4].sum()-origin[:mid,:,4].sum())*dA)+acc_tag
    key=f'hllc_2_rk2_{label}_{nz}x{nx}_{dt}_{dur}'.replace('.','p')
    row=dict(key=key,label=label,nz=nz,nx=nx,dt=dt,duration=dur,steps=n,rms_w_start=float(series[0,1]),rms_w_end=float(series[-1,1]),mode_end=float(series[-1,2]),worst_ledger=worst.tolist(),max_global_M_Q_E_rel=[max(mass_errors),max(tracer_errors),max(energy_errors)],min_rho_T_p=mins.tolist(),tag_bounds=tag,kinetic_change_J_per_m=T1['kinetic']-T0['kinetic'],gravity_change_J_per_m=T1['gravity']-T0['gravity'],internal_change_J_per_m=T1['internal']-T0['internal'],tag_half_layer_balance_kg_per_m=dq,mass_half_layer_balance_kg_per_m=dm,gross_central_advective_kg_per_m=acc_adv,gross_noncentral_kg_per_m=acc_diff,net_up_tag_kg_per_m=acc_tag,net_up_mass_kg_per_m=acc_mass)
    arrays={key+'_initial':origin,key+'_end':U,key+'_series':series}
    print('done',key,row['rms_w_end'],row['mode_end'],row['worst_ledger'],flush=True)
    return row,arrays
def main():
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--workers',type=int,default=3);args=parser.parse_args()
    oldA=json.loads((OUT/'w124-A-review.json').read_text());oldB=json.loads((OUT/'w124-B-short-review.json').read_text())
    # Hash match against W124 B record rather than merely filename.
    assert sha(OUT/'air124_wall.py')==oldB['source_sha256']['air124_wall.py']
    assert sha(OUT/'w123_air.py')==oldB['source_sha256']['w123_air.py']
    arrays={};rows=[];checks=[]
    def ck(n,v,**kw):checks.append(dict(name=n,passed=bool(v),**kw))
    with concurrent.futures.ProcessPoolExecutor(max_workers=args.workers) as pool:
        tasks=[pool.submit(run,case) for case in CASES]
        for job in concurrent.futures.as_completed(tasks):
            r,a0=job.result();rows.append(r);arrays.update(a0)
    rows.sort(key=lambda r:CASES.index((r['label'],r['nz'],r['nx'],r['dt'],r['duration'])))
    for r in rows:
        old=next(a0 for a0 in oldA['trials'] if a0['key']==r['key'])
        r['A_relative_boundary_failure']=old['worst_ledger'][-1]
        r['A_rms_w_end']=old['rms_w_end'];r['A_mode_end']=old['mode_end']
        r['B_minus_A_rms_w_m_s']=r['rms_w_end']-old['rms_w_end'];r['B_minus_A_mode']=r['mode_end']-old['mode_end']
        ck(r['key']+' all-step strict wall, budgets, positivity and tag limit',max(r['worst_ledger'])<1e-10 and max(r['max_global_M_Q_E_rel'])<1e-10 and r['worst_ledger'][-1]==0 and min(r['min_rho_T_p'])>0 and r['tag_bounds'][0]>=0 and r['tag_bounds'][1]<=1)
        ck(r['key']+' matches A mode and RMS at predeclared absolute tolerance 1e-10',max(abs(r['B_minus_A_rms_w_m_s']),abs(r['B_minus_A_mode']))<1e-10)
    q={r['label']:r for r in rows if r['duration']==180}
    ck('actual 180s physical stable/neutral/unstable separation',q['stable']['mode_end']<.9 and abs(q['neutral']['mode_end']-1)<.1 and q['unstable']['mode_end']>1.3)
    S=sorted([r for r in rows if r['duration']==54 and (r['nz'],r['dt']) in [(12,.09),(24,.045),(48,.0225)]],key=lambda r:r['nz'])
    m=[r['mode_end'] for r in S]
    ck('spatial convergence projected 200/100/50m',abs(m[2]-m[1])<abs(m[1]-m[0]),mode=m)
    half=next(r for r in rows if r['nz']==24 and r['dt']==.0225)
    ck('halved dt matched same 100m grid',abs(half['mode_end']-m[1])<.001 and half['mode_end']>1.03,mode=[m[1],half['mode_end']])
    path=OUT/'traces.npz'
    with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as zz:
        for key in sorted(arrays):
            buf=io.BytesIO();np.save(buf,arrays[key],allow_pickle=False);zi=zipfile.ZipInfo(key+'.npy',(1980,1,1,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;zz.writestr(zi,buf.getvalue())
    report=dict(scope='Exact W124 B wall revision, rerun of longer/ finer dry-gas tests. No new physics or global climate.',cases=rows,total=len(checks),passed=sum(c['passed'] for c in checks),checks=checks,trace_sha256=sha(path),source_sha256={k:sha(OUT/k) for k in ['air124_wall.py','w123_air.py','replay.py','w124-A-review.json','w124-B-short-review.json']},prior_W124_B_source_match=True,numpy=np.__version__)
    (OUT/'review.json').write_text(json.dumps(report,indent=2)+'\n');print('gates',report['passed'],report['total'],flush=True)
if __name__=='__main__':main()
