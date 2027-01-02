import pathlib,json,hashlib,numpy as np,sys,importlib.util
OUT17=pathlib.Path(__file__).resolve().parent;P16=OUT17.parents[1]/'parallel-r16/body';LOCK17=[]
def lock16(name):
 p=P16/name;h=hashlib.sha256(p.read_bytes()).hexdigest();rec=next(x for x in json.load(open(P16.parent/'PUBLICATION-MANIFEST.json'))['files'] if x['path']=='body/'+name)
 assert h==rec['sha256']==hashlib.sha256((P16.parent/'readback/restored/body'/name).read_bytes()).hexdigest()
 LOCK17.append(dict(path=str(p.relative_to(OUT17.parents[1])),sha256=h,bytes=p.stat().st_size));return p
for x in ('run.py','reciprocal.py','R16-CHAIN-CHECK.json','TRACK-SUMMARY.json','R16-RISE-DIAGNOSIS.json','R16-CONTROLS.json','audit.py'):lock16(x)
spec16=importlib.util.spec_from_file_location('r16_locked_run',P16/'run.py');P16MOD=importlib.util.module_from_spec(spec16);spec16.loader.exec_module(P16MOD)
assert pathlib.Path(P16MOD.__spec__.origin).resolve()==P16/'run.py'
for key in dir(P16MOD):
 if not key.startswith('_') and key not in ('OUT17','P16','LOCK17','lock16','P16MOD','sys'):globals()[key]=getattr(P16MOD,key)
R16END={n:json.loads(lock16(f'R16-reciprocal-{n}.json').read_text()) for n in (120,240,480)}
# Original full 9-DOF contact solver is unchanged. Select support anchor and physical action time only.
SRC17=src
srcold=SRC17.replace('des[3:6]=0.;Q=M@des+b;Q[3:6]-=Q.reshape(3,3).sum(0)','des[6:9]=0.;Q=M@des+b;Q[6:9]-=Q.reshape(3,3).sum(0)').replace('Q[7]-=load;Q[4]+=load','Q[4]-=load;Q[7]+=load')
assert srcold!=SRC17
exec('def integrate_new(n,limit,q,v,phases,active,fallback=False):\n J=np.eye(9)[3:9];rows=[];events=[]\n'+SRC17+' return rows,events,q,v\n')
exec('def integrate_old(n,limit,q,v,phases,active,fallback=False):\n J=np.eye(9)[3:9];rows=[];events=[]\n'+srcold+' return rows,events,q,v\n')
def target17(q,moving,scale,variant):
 new=q[3:6].copy();old=q[6:].copy();feet=np.r_[new,old];ind=6 if moving=='old' else 3;stance=new if moving=='old' else old;swing=old if moving=='old' else new
 dest=np.array([.665 if moving=='old' else .675,stance[2]])
 sole=centered(.532,feet,dest,[.62,stance[2]+(-.02 if moving=='old' else .02)])
 up=swing.copy();up[1]+=.025;fup=np.r_[new,up] if moving=='old' else np.r_[up,old]
 lift=centered(.532,fup,dest,sole[[0,2]])
 shifted=up.copy();shifted[2]+=.10;fs=np.r_[new,shifted] if moving=='old' else np.r_[shifted,old]
 side=centered(.532,fs,dest,lift[[0,2]])
 down=shifted.copy();down[1]=.038;fd=np.r_[new,down] if moving=='old' else np.r_[down,old]
 land=centered(.532,fd,dest,side[[0,2]])
 mid=np.array([.672,(stance[2]+down[2])/2]);end=centered(.532,fd,mid,[.62,mid[1]])
 # Dwell last 0.5 s must remain testable; no shorter than 0.8s for terminal. Other phases same original movement targets.
 times=[4.8,2.4,3.6,2.4,4.8,2.4]
 if variant=='profile-tight':times=[1.2,.6,1.62,.6,2.16,1.8]
 elif variant=='optimized':times=[1.2,.6,1.8,1.2,2.4,1.8]
 elif variant=='optimized-fast':times=[1.2,.6,1.8,.9,1.8,2.4]
 elif variant=='profile':
  # Independent time allocation: soften the large support shift and final stop while speeding lift/translation/descent.
  times=[4.8*scale,2.4*scale,3.6*max(scale,.45),2.4*scale,4.8*max(scale,.45),max(.8,2.4*scale)]
 else:times=[t*scale for t in times];times[-1]=max(.8,times[-1])
 # Use initial actual support load as preload rather than resetting predefined 156N (difference small).
 lstart=156. if moving=='old' else 156.
 targets=[('unload',times[0],q,sole,lstart,-5.,'auto'),('lift',times[1],sole,lift,-5.,-5.,'auto'),('side',times[2],lift,side,0.,0.,'auto'),('land',times[3],side,land,0.,5.,'auto'),('rebalance',times[4],land,end,5.,156.,'auto'),('terminal',times[5],end,end,156.,156.,'auto')]
 return targets
def run17(n,scale,variant,moving='old',source=None):
 if source is None:r=R16END[n];prior=P16/f'R16-reciprocal-{n}.json'
 else:prior=source;r=json.load(open(prior))
 assert r['balanced_terminal_pass'];q=np.array(r['endpoint']);v=np.array(r['velocity']);initial=q.copy();v0=v.copy()
 t=target17(q,moving,scale,variant);f=integrate_new if moving=='old' else integrate_old
 rows,events,q1,v1=f(n,20,q,v,t,[True,True],True)
 full=len(rows)==len(t) and all(x['completed'] for x in rows);last=rows[-1];dw=[h for h in last['history'] if (1-(h['k']+1)/n)*last['duration_s']<=.5];terminal=bool(full and last['active_samples']==[n,n] and max(np.max(abs(np.array(h['v']))) for h in dw)<=.001 and all(min(h['normal_force_N'])>=.4*32*9.81 and max(h['normal_force_N'])<=.6*32*9.81 for h in dw))
 return dict(steps=n,scale=scale,variant=variant,moving=moving,case=f'{variant}-{scale:g}-{moving}',limit_N=20,initial_q=initial.tolist(),initial_v=v0.tolist(),completed=full,balanced_terminal_pass=terminal,events=events,phases=rows,endpoint=q1.tolist(),velocity=v1.tolist(),targets=[dict(phase=x[0],duration_s=x[1],q=x[3].tolist()) for x in t],prior_sha256=hashlib.sha256(prior.read_bytes()).hexdigest(),prior_file=str(prior.relative_to(OUT17.parents[1])))
if __name__=='__main__':
 n=int(sys.argv[1]);scale=float(sys.argv[2]);variant=sys.argv[3];moving=sys.argv[4] if len(sys.argv)>4 else 'old';srcpath=OUT17/f'R17-{variant}-{scale:g}-old-{n}.json' if moving=='new' else None
 R=run17(n,scale,variant,moving,srcpath)
 pp=OUT17/f"R17-{R['case']}-{n}.json";pp.write_text(json.dumps(R,indent=2,default=lambda x:x.item())+'\n');(OUT17/'SOURCE-LOCK.json').write_text(json.dumps(LOCK17,indent=2)+'\n');print(n,scale,variant,moving,R['completed'],R['balanced_terminal_pass'],[(x['name'],x['accepted_steps'],x['active_samples'],x['first_fail']['reason'] if x['first_fail'] else None) for x in R['phases']],flush=True)
