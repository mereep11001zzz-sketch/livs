from run import *
import sys
n=int(sys.argv[1]);P=OUT/f'R15-release-320-{n}.json';R=json.loads(P.read_text());assert R['completed'];q=np.array(R['endpoint']);v=np.array(R['velocity']);new=q[3:6].copy();old=q[6:].copy()
# Use full 9DOF inverse dynamics with NEW floor foot as reference, instead of lifted OLD foot.
src=loop.replace("dt=T/n;q0=np.r_[hx[:3]-hx[6:]+A,hx[3:6]-hx[6:]+A];q1=np.r_[hy[:3]-hy[6:]+A,hy[3:6]-hy[6:]+A]","dt=T/n;q0=hx;q1=hy")
start=src.index('r,rv,ra=ref');end=src.index(';Pn,gn=foot_bounds',start)
src=src[:start]+'''r,rv,ra=ref(t,T,q0,q1);M,b,dat=dyn9(q,v);des=ra+16*(r-q)+8*(rv-v);des[3:6]=0.;Q=M@des+b;Q[3:6]-=Q.reshape(3,3).sum(0);af=np.linalg.solve(M,Q-b);vfree=v+dt*af;rel=np.r_[q[:3]-q[6:]+A,q[3:6]-q[6:]+A];relv=np.r_[v[:3]-v[6:],v[3:6]-v[6:]];r=np.r_[r[:3]-r[6:]+A,r[3:6]-r[6:]+A];rv=np.r_[rv[:3]-rv[6:],rv[3:6]-rv[6:]]'''+src[end:]
exec('def anchored(n,limit,q,v,phases):\n J=np.eye(9)[3:9];rows=[];events=[];active=[True,False]\n'+src+' return rows,events,q,v\n')
cnear=np.array([.665,-.0725]);oldgoal=np.array([.5,.082,.0725]);stop=centered(.53,np.r_[new,oldgoal],cnear,q[[0,2]]);awayold=oldgoal.copy();awayold[0]=.712;away=centered(.53,np.r_[new,awayold],cnear,stop[[0,2]])
downold=awayold.copy();downold[1]=.038;down=centered(.53,np.r_[new,downold],cnear,away[[0,2]])
targets=[('anchor-stop',3.6,q,stop,0.,0.,'auto'),('anchor-hold',2.4,stop,stop,0.,0.,'auto'),('old-clear',4.8,stop,away,0.,0.,'auto'),('old-floor',2.4,away,down,0.,0.,'auto'),('both-terminal',2.4,down,down,0.,0.,'auto')]
rows,events,q1,v1=anchored(n,20,q.copy(),v.copy(),targets);full=len(rows)==len(targets) and all(p['completed'] for p in rows);dwell=[h for h in rows[-1]['history'] if h['k']>=n*(1-.5/rows[-1]['duration_s'])];terminal=bool(full and rows[-1]['active_samples']==[n,n] and max(np.max(abs(np.array(h['v']))) for h in dwell)<=.001)
r=dict(steps=n,case='anchor',limit_N=20,initial_q=q.tolist(),initial_v=v.tolist(),completed=full,terminal_hold_pass=terminal,events=events,phases=rows,endpoint=q1.tolist(),velocity=v1.tolist(),prior_sha256=hashlib.sha256(P.read_bytes()).hexdigest());(OUT/f'R15-anchor-{n}.json').write_text(json.dumps(r,indent=2,default=lambda x:x.item())+'\n');print(n,terminal,events,q1,v1,flush=True)
