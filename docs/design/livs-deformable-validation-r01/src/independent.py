"""Offline checks on saved world coordinates, with no calls into the solver."""
import csv, sys, hashlib, json, math
from itertools import combinations
from pathlib import Path as P
import numpy as np
from audit import curv, guides, norm, segment, dot, tri_dist, guide_gap, clean, drape, triangles
from study import writecsv, sha, load_frames

HOME=P(__file__).resolve().parents[1]

def rows(p):
    with open(p) as f:
        return list(csv.DictReader(f))

def topology(nx,ny):
    f=[]
    for a in range(nx*ny):
        if a%nx<nx-1 and a//nx<ny-1:f.extend([(a,a+1,a+nx+1),(a,a+nx+1,a+nx)])
    return np.array(f)

def closest_curves(q):
    # Each distinct guide pair. Interior common normal + four clamped end cases.
    best=np.full(len(q),np.inf)
    for i,j in combinations(range(4),2):
        a,b=q[:,i,:-1,None],q[:,i,1:,None]
        c,d=q[:,j,None,:-1],q[:,j,None,1:]
        v,w=b-a,d-c
        r=c-a
        normal=np.cross(v,w)
        den=dot(normal,normal)
        t=dot(np.cross(r,w),normal)/np.maximum(den,1.e-32)
        u=dot(np.cross(r,v),normal)/np.maximum(den,1.e-32)
        ok=(den>1.e-28)&(t>0)&(t<1)&(u>0)&(u<1)
        sep=np.where(ok,abs(dot(r,normal))/np.sqrt(np.maximum(den,1.e-32)),np.inf)
        for m in [segment(a,b,c),segment(a,b,d),segment(c,d,a),segment(c,d,b)]:
            sep=np.minimum(sep,m)
        best=np.minimum(best,sep.min((1,2)))
    return best

def hits(x, y):
    # Intersections of open edges with an open face, in double precision.
    out=[]
    for p0,p1 in zip(x,np.roll(x,-1,axis=0)):
        A=np.stack([p1-p0,y[0]-y[1],y[0]-y[2]],axis=1)
        if abs(np.linalg.det(A))<1.e-18:continue
        t,u,v=np.linalg.solve(A,y[0]-p0)
        if min(t,1-t,u,v,1-u-v)>1.e-8:
            out.append(p0+t*(p1-p0))
    return out

def check_crossings(cpu,out):
    tri=topology(33,29)
    v=load_frames(cpu/'raw/cloth_fine/frames.f64',33,29).reshape(-1,957,6)[:,:,:3]
    details=[]
    for r in rows(out/'cloth_intersections.csv'):
        if int(r['nonadjacent_triangle_pairs'])==0:continue
        assert r['trial']=='fine'
        frame=v[round(float(r['t_s'])*60)]
        geom=frame[tri]
        lo,hi=geom.min(axis=1),geom.max(axis=1)
        n=0
        for i in range(len(tri)):
            candidates=np.where(((hi[i]>=lo)&(lo[i]<=hi)).all(1))[0]
            for j in candidates[candidates>i]:
                if set(tri[i])&set(tri[j]):continue
                q=hits(geom[i],geom[j])+hits(geom[j],geom[i])
                if len(q)<2:continue
                n+=1
                details.append(clean(dict(t_s=float(r['t_s']),i=i,j=j,
                                           **{str(z)+a+'_mm':q[z][k]*1000 for k,a in enumerate('xyz') for z in (0,1)},
                                           span_mm=1000*norm(q[0]-q[1]))))
        assert n==int(r['nonadjacent_triangle_pairs']),(r,n)
    writecsv(out/'fine_overlap.csv',details)
    print('Independent double-sided edge/face test confirmed',len(details),'pairs')

def physical(cpu,out):
    figures=[];strands=[];timing=[];response=[]
    base={}
    for r in rows(HOME/'native/trials.csv'):
        kind,trial=r['kind'],r['trial']
        hair=kind=='hair'
        p=cpu/'raw'/(kind+'_'+trial)
        shape=HOME/'native/input'/r['shape']
        header=shape.read_text().splitlines()[0].split()
        center=np.array(header[5:8],float)
        R=float(header[8])
        data=np.loadtxt(shape,skiprows=1)
        lock=data[:,1]==1
        nx,ny=int(r['nx']),int(r['ny'])
        rest=data[:,2:].reshape(ny,nx,3)
        src=p/'frames.f64'
        assert sha(src)==r['trajectory_sha']
        a=load_frames(src,nx,ny)
        assert np.isfinite(a).all()
        q=a[...,:3]
        trace=np.genfromtxt(p/'trace.csv',names=True,delimiter=',')
        step=int(r['hz'])//60
        samples=trace[(trace['step']%step)==0]
        offset=len(a)-len(samples)
        assert offset in (0,1)
        v=q[offset:]
        assert np.allclose(samples['t_s'],np.arange(offset,len(q))/60+float(r['start_s']),atol=1.e-10,rtol=0)
        sphere=center+np.stack([samples['o'+k] for k in 'xyz'],axis=1)
        support=np.stack([samples['p'+k] for k in 'xyz'],axis=1)
        pins=(v-rest).reshape(len(v),-1,3)[:,lock]
        pin_error=norm(pins-support[:,None]).max()
        length=lambda f,i:norm(np.diff(f,axis=i))
        stretch=(length(v,2)/length(rest,1)).max((1,2))-1.
        if hair:
            gap=guide_gap(v,sphere[:,None,None],R)
            gap_min=gap.min(axis=1)
            clearance=closest_curves(v)
            assert clearance[0]>.000105 or float(r['start_s'])>0
            arc,curvature=curv(v)
            arc0,k0=curv(rest)
            if trial in ('base','bend_soft','bend_hard','thick','dt60','no_wind'):
                for j,h in enumerate(samples):
                    for g in range(4):
                        strands.append(clean(dict(trial=trial,t_s=h['t_s'],id=g+101,
                            rest_mm=arc0[g]*1000,rest_turn_per_m=k0[g],arc_mm=arc[j,g]*1000,
                            arc_delta_pct=(arc[j,g]/arc0[g]-1)*100,turn_per_m=curvature[j,g],
                            tip_x_mm=v[j,g,-1,0]*1000,tip_y_mm=v[j,g,-1,1]*1000,tip_z_mm=v[j,g,-1,2]*1000,
                            gap_mm=gap[j,g]*1000,pair_centerline_min_all_mm=1000*clearance[j])))
        else:
            stretch=np.maximum(stretch,(length(v,1)/length(rest,0)).max((1,2))-1.)
            faces=topology(nx,ny)
            gap_min=np.array([tri_dist(x.reshape(-1,3)[faces],y).min()-R for x,y in zip(v,sphere)])
        eg=abs(gap_min-samples['gap_m']).max()
        es=abs(np.maximum(0,stretch)-samples['stretch']).max()
        assert eg<1e-9 and es<1e-8 and pin_error<1e-9,(kind,trial,eg,es,pin_error)
        tt=trace[trace['step']>0]
        bucket=tt['cpu_us'].reshape(-1,step).sum(1)
        energy=tt['kinetic_J']
        end=tt['t_s']>=1.58
        figures.append(clean(dict(kind=kind,trial=trial,rechecked=len(v),max_gap_delta_m=eg,
            max_strain_delta=es,max_pin_m=pin_error,min_pair_centerline_mm=clearance.min()*1000 if hair else '',
            max_ke_J=energy.max(),tail_start_ke_J=energy[end][0],tail_max_ke_J=energy[end].max(),
            tail_end_ke_J=energy[-1],max_elastic_J=tt['elastic_J'].max(),
            frame60_cpu_p50_ms=np.percentile(bucket,50)/1000,frame60_cpu_p95_ms=np.percentile(bucket,95)/1000,
            frame60_cpu_max_ms=bucket.max()/1000,frame60_cpu_over_16ms67=int((bucket>1.e6/60).sum()),
            frames60=len(bucket),mean_friction_travel_mm=tt['friction_sum_m'].mean()*1000)))
        if trial=='base':
            base[kind]=q
            for fival,cost in enumerate(bucket):
                seg=tt[fival*step:(fival+1)*step]
                timing.append(clean(dict(kind=kind,t_end_s=(fival+1)/60,n=step,cpu_ms=cost/1000,
                    wall_ms=seg['wall_us'].sum()/1000,max_stretch_pct=seg['stretch'].max()*100,
                    min_gap_mm=seg['gap_m'].min()*1000,max_residual_mm=seg['residual_m'].max()*1000,
                    end_kinetic_J=seg['kinetic_J'][-1],end_elastic_J=seg['elastic_J'][-1])))
        if float(r['start_s'])==.5:
            w=(q-base[kind][30:]).reshape(len(q),-1,3)[:,~lock]
            assert np.max(abs(w[0]))==0
            for j,x in enumerate(norm(w)):
                response.append(clean(dict(kind=kind,trial=trial,t_s=.5+j/60,max_free_mm=x.max()*1000,
                                           rms_free_mm=np.sqrt(np.mean(x**2))*1000)))
    for name,data in [('independent',figures),('strand_samples',strands),('buckets60',timing),('response',response)]:
        writecsv(out/(name+'.csv'),data)
    print('Independent 60 Hz check:',sum(r['rechecked'] for r in figures),'states across',len(figures),'conditions')
    for r in figures:
        if r['trial']=='base': print(r)

def geometry(saved,out):
    data=[]
    for c in ['disk_soft','disk_firm']:
        contract=json.loads((saved/'contract'/(c+'.json')).read_text())
        f=triangles(np.array(contract['faces']))
        xyz=np.fromfile(saved/'raw'/(c+'.f32'),'<f4').reshape(61,-1,3).astype(float)
        for j in [0,3,30,60]:
            for h in [.25,.125,.0625]:
                kd,n=drape(xyz[j],f,h*.001)
                data.append(clean(dict(case=c,frame=j+1,pixel_mm=h,Kd=kd,lobes=n)))
    writecsv(out/'drape_sampling.csv',data)
    print('Drape pixel sensitivity:',len(data),'samples')

if __name__=='__main__':
    cpu,saved,out=map(lambda x:P(x).resolve(),sys.argv[1:])
    check_crossings(cpu,out)
    physical(cpu,out)
    geometry(saved,out)
