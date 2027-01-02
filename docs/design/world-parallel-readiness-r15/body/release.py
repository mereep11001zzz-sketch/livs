from run import *
import sys
n=int(sys.argv[1]);load=float(sys.argv[2]);R=json.loads((OUT/f'R15-near-load-{n}.json').read_text());transfer=next(p for p in R['phases'] if p['name']=='transfer' and p['completed']);q=np.array(transfer['endpoint']);v=np.array(transfer['velocity']);old=q[6:].copy();new=q[3:6].copy();liftold=old.copy();liftold[1]+=.012
cnear=np.array([.665,-.0725]);base=centered(.53,np.r_[new,old],cnear,q[[0,2]]);lift=centered(.53,np.r_[new,liftold],cnear,base[[0,2]])
# For continuation start both contacts active, from actual phase endpoint. No coordinate reset.
src=loop
src=src.replace('  print(name,len(hist),failure,flush=True)','  print(name,len(hist),failure,flush=True)')
exec('def extend15(n,limit,q,v,phases):\n J=np.eye(9)[3:9];rows=[];events=[];active=[True,True]\n'+src+' return rows,events,q,v\n')
targets=[('old-release',2.4,base,lift,300.,load,'auto'),('old-hold',2.4,lift,lift,load,load,'auto')]
if load==314:targets=[('old-release',2.4,base,lift,300.,320.,'auto'),('old-hold',3.6,lift,lift,320.,314.,'auto'),('old-terminal',3.6,lift,lift,314.,314.,'auto')]
if load==300:targets=[('transfer-hold',2.4,base,base,300.,300.,'auto')]
rows,events,q1,v1=extend15(n,20,q.copy(),v.copy(),targets);full=len(rows)==len(targets) and all(p['completed'] for p in rows);dwell=[h for h in rows[-1]['history'] if h['k']>=n*(1-.5/rows[-1]['duration_s'])]
terminal=bool(full and rows[-1]['active_samples']==[n,0] and q1[7]-pa['ankle']-platform[1,1]>=.008 and max(np.max(abs(np.array(h['v']))) for h in dwell)<=.001)
if load==300:terminal=bool(full and rows[-1]['active_samples']==[n,n] and all(h['normal_force_N'][0]>=.9*32*9.81 for h in dwell) and max(np.max(abs(np.array(h['v']))) for h in dwell)<=.001)
r=dict(steps=n,case=f'release-{load:g}',limit_N=20,initial_q=q.tolist(),initial_v=v.tolist(),completed=full,terminal_hold_pass=terminal,events=events,phases=rows,endpoint=q1.tolist(),velocity=v1.tolist(),prior_sha256=hashlib.sha256((OUT/f'R15-near-load-{n}.json').read_bytes()).hexdigest())
(OUT/f'R15-release-{load:g}-{n}.json').write_text(json.dumps(r,indent=2,default=lambda x:x.item())+'\n');print(n,load,terminal,events,q1,v1,flush=True)
