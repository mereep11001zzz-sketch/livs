from run import *
import sys
n=int(sys.argv[1]);P=OUT16/f'R16-robust-step-{n}.json';R=json.loads(P.read_text());assert R['balanced_terminal_pass'];q=np.array(R['endpoint']);v=np.array(R['velocity']);new=q[3:6].copy();old=q[6:].copy();feet=np.r_[new,old]
# Mirror support anchor from new to old, transfer upward preload to the moving NEW foot.
S=src.replace('des[3:6]=0.;Q=M@des+b;Q[3:6]-=Q.reshape(3,3).sum(0)','des[6:9]=0.;Q=M@des+b;Q[6:9]-=Q.reshape(3,3).sum(0)').replace('Q[7]-=load;Q[4]+=load','Q[4]-=load;Q[7]+=load')
assert S!=src
exec('def reciprocal(n,limit,q,v,phases,active,fallback=False):\n J=np.eye(9)[3:9];rows=[];events=[]\n'+S+' return rows,events,q,v\n')
cOld=np.array([.675,old[2]])
sole=centered(.532,feet,cOld,[.63,.20]);newup=new.copy();newup[1]+=.025;lift=centered(.532,np.r_[newup,old],cOld,sole[[0,2]])
newside=newup.copy();newside[2]+=.10;side=centered(.532,np.r_[newside,old],cOld,lift[[0,2]])
newland=newside.copy();newland[1]=.038;land=centered(.532,np.r_[newland,old],cOld,side[[0,2]])
cmid=np.array([.672,(newland[2]+old[2])/2]);end=centered(.532,np.r_[newland,old],cmid,[.62,.10])
# Prior terminal new normal 157N, old normal 157N; preload target matches supported moving foot.
phases=[('reciprocal-unload',4.8,q,sole,156.,-5.,'auto'),('new-lift',2.4,sole,lift,-5.,-5.,'auto'),('new-side',3.6,lift,side,0.,0.,'auto'),('new-land',2.4,side,land,0.,5.,'auto'),('second-rebalance',4.8,land,end,5.,156.,'auto'),('second-terminal',2.4,end,end,156.,156.,'auto')]
rows,events,q1,v1=reciprocal(n,20,q.copy(),v.copy(),phases,[True,True],True);full=len(rows)==len(phases) and all(p['completed'] for p in rows);last=rows[-1];dwell=[h for h in last['history'] if (1-(h['k']+1)/n)*last['duration_s']<=.5];balanced=bool(full and last['active_samples']==[n,n] and max(np.max(abs(np.array(h['v']))) for h in dwell)<=.001 and all(min(h['normal_force_N'])>=.4*32*9.81 and max(h['normal_force_N'])<=.6*32*9.81 for h in dwell))
r=dict(steps=n,case='reciprocal',limit_N=20,initial_q=q.tolist(),initial_v=v.tolist(),completed=full,balanced_terminal_pass=balanced,events=events,phases=rows,endpoint=q1.tolist(),velocity=v1.tolist(),prior_sha256=hashlib.sha256(P.read_bytes()).hexdigest(),targets=[dict(phase=t[0],q=t[3].tolist()) for t in phases]);(OUT16/f'R16-reciprocal-{n}.json').write_text(json.dumps(r,indent=2,default=lambda x:x.item())+'\n');print(n,balanced,events,q1,v1,flush=True)
