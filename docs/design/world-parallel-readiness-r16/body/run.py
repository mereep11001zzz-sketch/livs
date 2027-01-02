import pathlib,json,hashlib,numpy as np,sys
OUT16=pathlib.Path(__file__).resolve().parent
P15=OUT16.parents[1]/'parallel-r15/body'
LOCK16=[]
def lock15(name):
 p=P15/name;h=hashlib.sha256(p.read_bytes()).hexdigest();rec=next(x for x in json.load(open(P15.parent/'PUBLICATION-MANIFEST.json'))['files'] if x['path']=='body/'+name)
 assert h==rec['sha256']==hashlib.sha256((P15.parent/'readback/restored/body'/name).read_bytes()).hexdigest()
 LOCK16.append(dict(path=str(p.relative_to(OUT16.parents[1])),sha256=h,bytes=p.stat().st_size));return p
for name in ('base.py','run.py','anchor.py','release.py','R15-CHAIN-CHECK.json','TRACK-SUMMARY.json','R15-CONTROLS.json','audit.py'):lock15(name)
sys.path.insert(0,str(P15))
# Import locked R15 direct entry point; all ancestors checked by R15 code.
import importlib.util
spec15=importlib.util.spec_from_file_location('r15_locked_run',P15/'run.py');previous15=importlib.util.module_from_spec(spec15);spec15.loader.exec_module(previous15)
# module is found by file path; __main__ currently this file, run imported from explicit P15.
assert pathlib.Path(previous15.__spec__.origin).resolve()==P15/'run.py'
for key in dir(previous15):
 if not key.startswith('_') and key not in ('OUT16','P15','LOCK16','lock15','sys'):globals()[key]=getattr(previous15,key)
R15END={n:json.loads(lock15(f'R15-anchor-{n}.json').read_text()) for n in (120,240,480)}
SRC=lock15('anchor.py').read_text()
# Same accepted R15 anchors; use physical inverse dynamic algorithm with two target-force allocation variants.
prefix=SRC[SRC.index('src=loop.replace'):SRC.index("exec('def anchored")]
exec(prefix)
# Old-foot downward preload transferred from new support, no external force addition.
src=src.replace('Q[3:6]-=Q.reshape(3,3).sum(0);af=',"Q[3:6]-=Q.reshape(3,3).sum(0);u=t/T;smooth=10*u**3-15*u**4+6*u**5;load=l0+(l1-l0)*smooth;Q[7]-=load;Q[4]+=load;af=")
def project16(M,af,vfree,dat,points,gaps,J,dt,limit,mode,slide_v,safe,q,track,w,fallback):
 a=projection14(M,af,vfree,dat,points,gaps,J,dt,limit,mode,slide_v,safe,q,track,w)
 if a is None and fallback:
  a=projection14(M,af,vfree,dat,points,gaps,J,dt,limit,mode,slide_v,safe,q,None)
  if a is not None:a['diag']['fallback_min_relative_force']=True
 return a
src=src.replace('alt=projection14(M,af,vfree,dat,[Pn,Po],[gn,go],J,dt,limit,mode,slide_v,safe,q,track,1500.*n/120)','alt=project16(M,af,vfree,dat,[Pn,Po],[gn,go],J,dt,limit,mode,slide_v,safe,q,track,1500.*n/120,fallback)')
src=src.replace('active=newactive))','active=newactive,fallback_min_relative_force=diag.get("fallback_min_relative_force",False)))')
exec('def integrate16(n,limit,q,v,phases,active,fallback=False):\n J=np.eye(9)[3:9];rows=[];events=[]\n'+src+' return rows,events,q,v\n')
def route16(n,case,limit=20):
 r=R15END[n];assert r['terminal_hold_pass'];q=np.array(r['endpoint']);v=np.array(r['velocity']);new=q[3:6].copy();old=q[6:].copy();feet=np.r_[new,old]
 cnew=np.array([.665,new[2]]);cmid=np.array([.675,(new[2]+old[2])/2])
 initial=q.copy();startv=v.copy()
 centerq=centered(.532,feet,cmid,q[[0,2]]);print('center',centerq,flush=True);riseq=centered(.54,feet,cmid,[centerq[0]+.002,1e-5])
 # keep new-foot existing support, place old ankle farther laterally with clearance (no new fixture or reposition).
 soleq=centered(.532,feet,cnew,q[[0,2]])
 oldup=old.copy();oldup[1]+=.025;liftq=centered(.532,np.r_[new,oldup],cnew,soleq[[0,2]])
 oldside=oldup.copy();oldside[2]+=.10;sideq=centered(.532,np.r_[new,oldside],cnew,liftq[[0,2]])
 oldland=oldside.copy();oldland[1]=.038;landq=centered(.532,np.r_[new,oldland],cnew,sideq[[0,2]])
 newmid=np.array([.672,(new[2]+oldland[2])/2]);balanceq=centered(.532,np.r_[new,oldland],newmid,[.62,.06])
 # Both foot normals independently checked. No assumption that phase label guarantees a contact.
 phases=[('equalize',4.8,initial,centerq,0.,156.,'auto'),('stand',2.4,centerq,riseq,156.,156.,'auto'),('balance-hold',2.4,riseq,riseq,156.,156.,'auto')]
 if case in ('flat','flat-step','robust-flat','robust-step'):
  riseq=centerq.copy();phases=[('equalize',4.8,initial,centerq,0.,156.,'auto'),('balance-hold',2.4,centerq,centerq,156.,156.,'auto')]
 if case=='no-load':
  phases=[(a,T,b,c,0.,0.,f) for a,T,b,c,d,e,f in phases]
 elif case in ('step','flat-step','robust-step'):
  phases += [('lower-and-unload',4.8,riseq,soleq,156.,-5.,'auto'),('old-lift',2.4,soleq,liftq,-5.,-5.,'auto'),('old-side',3.6,liftq,sideq,0.,0.,'auto'),('old-land',2.4,sideq,landq,0.,5.,'auto'),('rebalance',4.8,landq,balanceq,5.,156.,'auto'),('terminal',2.4,balanceq,balanceq,156.,156.,'auto')]
 rows,events,q,v=integrate16(n,limit,q,v,phases,[True,True],case.startswith('robust'));full=len(rows)==len(phases) and all(p['completed'] for p in rows);last=rows[-1];dwell=[h for h in last['history'] if (1-(h['k']+1)/n)*last['duration_s']<=.5];balanced=bool(full and last['active_samples']==[n,n] and max(np.max(abs(np.array(h['v']))) for h in dwell)<=.001 and all(min(h['normal_force_N'])>=.4*32*9.81 and max(h['normal_force_N'])<=.6*32*9.81 for h in dwell))
 return dict(steps=n,case=case,limit_N=limit,initial_q=initial.tolist(),initial_v=startv.tolist(),completed=full,balanced_terminal_pass=balanced,events=events,phases=rows,endpoint=q.tolist(),velocity=v.tolist(),targets=[dict(phase=t[0],q=t[3].tolist(),load_N=[t[4],t[5]]) for t in phases],prior_sha256=hashlib.sha256((P15/f'R15-anchor-{n}.json').read_bytes()).hexdigest())
if __name__=='__main__':
 n=int(sys.argv[1]);case=sys.argv[2];r=route16(n,case);(OUT16/f'R16-{case}-{n}.json').write_text(json.dumps(r,indent=2,default=lambda x:x.item())+'\n');(OUT16/'SOURCE-LOCK.json').write_text(json.dumps(LOCK16,indent=2)+'\n');print(n,case,r['completed'],r['balanced_terminal_pass'],[(p['name'],p['accepted_steps'],p['active_samples'],p['first_fail']['reason'] if p['first_fail'] else None) for p in r['phases']],r['endpoint'],r['velocity'],flush=True)
