import pathlib
OUT=pathlib.Path(__file__).resolve().parent
exec(compile((OUT/'base.py').read_text(),str(OUT/'base.py'),'exec'))
OUT=pathlib.Path(__file__).resolve().parent
import inspect
# Reuse exact R14 projection, derive route using the body integration loop (no direct q/v assignment).
orig=(P14/'run.py').read_text().split('def ext_trial(')[1].split('# Checkpoint every run')[0]
start=orig.index(' safe=platform')
end=orig.index(' # Terminal pass')
loop=orig[start:end]
loop=loop.replace('safe=platform[1,0]+.25*pa[\'foot_l\']','safe=None')
loop=loop.replace('dt=T/n;q0=np.r_[hx,s];q1=np.r_[hy,e]','dt=T/n;q0=np.r_[hx[:3]-hx[6:]+A,hx[3:6]-hx[6:]+A];q1=np.r_[hy[:3]-hy[6:]+A,hy[3:6]-hy[6:]+A]')
loop=loop.replace('for name,T,hx,hy,s,e,l0,l1,mode in phases:', 'for name,T,hx,hy,l0,l1,mode in phases:')
loop=loop.replace("alt=projection14(M,af,vfree,dat,[Pn,Po],[gn,go],J,dt,limit,mode,slide_v,safe,q)","goal=np.clip(rv+4.*(r-rel),-.10,.10);track=relv+np.clip(goal-relv,-.8*dt,.8*dt)\n    alt=projection14(M,af,vfree,dat,[Pn,Po],[gn,go],J,dt,limit,mode,slide_v,safe,q,track,1500.*n/120)")
loop=loop.replace('geo=geo','geo=geo')
# Add support pressure tracking and equation residual to every history row.
loop=loop.replace('actual_slide_m_s=float(vn[3])))','actual_slide_m_s=float(vn[3]),corner_points=[Pn.tolist(),Po.tolist()],corner_forces_N=sol[0].tolist(),foot_forces_N=forces.tolist(),net_force_N=F.tolist(),net_moment_Nm=N.tolist(),forward_residual=eq,translation_force_error_N=trans,friction_violation_Ns=diag["friction_violation_Ns"],normal_residual_Ns=diag["normal_residual_Ns"],max_tangent_work_J=diag["max_tangent_work_J"],active=newactive))')
loop=loop.replace('  if failure:break','  print(name,len(hist),failure,flush=True)\n  if failure:break')
exec('def integrate15(n,limit,q,v,phases):\n J=np.eye(9)[3:9];rows=[];events=[];active=[False,True]\n'+loop+' return rows,events,q,v\n')
def centered(y,feet,dest,guess):
 rr=root(lambda x:cmcenter(x,y,feet)-dest,guess);assert rr.success
 return np.r_[[rr.x[0],y,rr.x[1]],feet]
def route(n,case,limit=20):
 prev=prior15[n];q=np.array(prev['endpoint']);v=np.array(prev['velocity']);initialq=q.copy();initialv=v.copy()
 old=q[6:].copy();new=q[3:6].copy();newside=np.array([.712,.055,-.23]);near=np.array([.58,.055,-.23]);ground=near.copy();ground[1]=.038
 c0=np.array([.55,.0725]);c1=np.array([.63,-.23])
 low=centered(.53,np.r_[new,old],c0,q[[0,2]])
 side=centered(.53,np.r_[newside,old],c0,low[[0,2]])
 move=centered(.53,np.r_[near,old],c0,side[[0,2]])
 land=centered(.53,np.r_[ground,old],c0,move[[0,2]])
 midpoint=centered(.53,np.r_[ground,old],(c0+c1)/2,land[[0,2]])
 shift=centered(.53,np.r_[ground,old],c1,midpoint[[0,2]])
 oldup=old.copy();oldup[1]+=.012
 lift=centered(.53,np.r_[ground,oldup],c1,shift[[0,2]])
 oldaway=oldup.copy();oldaway[0]=.712
 away=centered(.53,np.r_[ground,oldaway],c1,lift[[0,2]])
 oldland=oldaway.copy();oldland[1]=.038
 down=centered(.53,np.r_[ground,oldland],c1,away[[0,2]])
 midfinal=centered(.53,np.r_[ground,oldland],np.array([.68,-.08]),down[[0,2]])
 targets=[('lower',1.8,q,low,0,0,'auto'),('side',2.4,low,side,0,0,'auto'),('forward-clear',1.8,side,move,0,0,'auto'),('land',1.8,move,land,0,10,'auto'),('settle',1.8,land,land,10,10,'auto'),('transfer-mid',2.4,land,midpoint,10,10,'auto'),('transfer',2.4,midpoint,shift,10,10,'auto'),('lift-old',1.8,shift,lift,10,10,'auto'),('clear-old',2.4,lift,away,10,10,'auto'),('land-old',1.8,away,down,10,10,'auto'),('terminal',2.4,down,down,10,10,'auto')]
 if case in ('near','near-load'):
  newground=np.array([.704,.038,-.0725]); contact=centered(.53,np.r_[newground,old],c0,q[[0,2]]);newhover=newground.copy();newhover[1]=.05; hover=centered(.53,np.r_[newhover,old],c0,q[[0,2]])
  cnear=np.array([.665,-.0725]); mid=centered(.53,np.r_[newground,old],(c0+cnear)/2,contact[[0,2]]); end=centered(.53,np.r_[newground,old],cnear,[.637,-.09])
  lifted=centered(.53,np.r_[newground,oldup],cnear,end[[0,2]]);cleared=centered(.53,np.r_[newground,oldaway],cnear,lifted[[0,2]]);lowered=centered(.53,np.r_[newground,oldland],cnear,cleared[[0,2]])
  targets=[('hover',1.8,q,hover,0,0,'auto'),('land',1.8,hover,contact,0,10,'auto'),('settle',1.8,contact,contact,10,10,'auto'),('transfer-mid',4.8,contact,mid,10,10,'auto'),('transfer',4.8,mid,end,10,10,'auto'),('lift-old',1.8,end,lifted,10,10,'auto'),('clear-old',4.8,lifted,cleared,10,10,'auto'),('land-old',1.8,cleared,lowered,10,10,'auto'),('terminal',2.4,lowered,lowered,10,10,'auto')]
 if case in ('near-load','side-load'):
  targets=[(a,T,b,c,10 if a=='transfer-mid' else 155 if a=='transfer' else 300 if a in ('lift-old','clear-old','land-old','terminal') else d,155 if a=='transfer-mid' else 300 if a in ('transfer','lift-old','clear-old','land-old','terminal') else e,f) for a,T,b,c,d,e,f in targets]
 if case=='slow':
  targets=[(a,6.0 if a.startswith('transfer') else T,b,c,d,e,f) for a,T,b,c,d,e,f in targets]
 if case=='direct-negative':
  fail=q.copy();fail[3]=.58;fail[4]=.04
  targets=[('cross-footrest-without-clearance',1.8,q,fail,0,0,'auto')]
 rows,events,q,v=integrate15(n,limit,q,v,targets)
 full=len(rows)==len(targets) and all(p['completed'] for p in rows);last=rows[-1]['history'];dwell=[x for x in last if (1-(x['k']+1)/n)*rows[-1]['duration_s']<=.5];terminal=full and case!='direct-negative' and rows[-1]['active_samples']==[n,n] and np.max(abs(v))<=.001 and max(np.max(abs(np.array(x['v']))) for x in dwell)<=.001
 return dict(steps=n,case=case,limit_N=limit,initial_q=initialq.tolist(),initial_v=initialv.tolist(),completed=full,terminal_hold_pass=bool(terminal),events=events,phases=rows,endpoint=q.tolist(),velocity=v.tolist(),target_q=[dict(phase=t[0],q=t[3].tolist()) for t in targets])
if __name__=='__main__':
 import sys
 n=int(sys.argv[1]);case=sys.argv[2] if len(sys.argv)>2 else 'route';r=route(n,case);print(n,case,r['completed'],r['terminal_hold_pass'],[(p['name'],p['accepted_steps'],p['active_samples'],p['first_fail']['reason'] if p['first_fail'] else None) for p in r['phases']],flush=True);print(r['endpoint'],r['velocity'],flush=True);(OUT/f'R15-{case}-{n}.json').write_text(json.dumps(r,indent=2,default=lambda x:x.item())+'\n');(OUT/'SOURCE-LOCK.json').write_text(json.dumps(LOCK15,indent=2)+'\n')
