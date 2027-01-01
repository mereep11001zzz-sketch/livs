# Explicit control candidates: same geometry and 1um tolerance; force ramp and longer posture phases distinct from old failures.
import pathlib,json
D=pathlib.Path(__file__).resolve().parent
src=(D/'run.py').read_text().split('\nbaseline=[]\n')[0]
# run.py loads and executes R11 src; modify trial source BEFORE exec to preserve original comparator logic otherwise.
old="exec(compile(src,str(D/'run.py'),'exec'))"
patch="""src=src.replace('def trial(steps,redistribute):','def trial(steps,redistribute,phase_T=.6,preload=5.,shift_override=(.02,0,-.005)):')
src=src.replace('below[1]-=.002;','below[1]-=0.;').replace('shift=np.array([.02,0,-.02]) if redistribute else np.zeros(3)','shift=np.array(shift_override) if redistribute else np.zeros(3)').replace('dt=.3/steps','dt=phase_T/steps').replace('ref(t,.3,q0,q1)','ref(t,phase_T,q0,q1)').replace('tau=Mr@(ra+400*(r-relative)+40*(rv-relv))+br;Q=',"tau=Mr@(ra+(36/phase_T**2)*(r-relative)+(12/phase_T)*(rv-relv))+br;u=t/phase_T;tramp=10*u**3-15*u**4+6*u**5;tau[4]-=preload*(tramp if name=='settle' else 1. if name=='hold' else 1.-tramp);Q=")
exec(compile(src,str(D/'run.py'),'exec'))"""
assert old in src
src=src.replace(old,patch)
exec(compile(src,str(D/'controller.py'),'exec'))
# Candidate set predeclared, do not alter old scenarios. At 120, dt=.005s or .0025s.
CASES=[(.6,5.,(.02,0,-.005)),(.6,15.,(.02,0,-.005)),(.6,10.,(.01,0,0)),(1.2,10.,(.02,0,-.005)),(.6,10.,(.02,0,.005)),(.6,0.,(.01,0,0))];rows=[]
for T,f,sh in CASES:
 r=trial(120,True,T,f,sh);r.update(phase_T_s=T,requested_preload_N=f,controller='force ramp + unchanged ground target');rows.append(r);print(T,f,sh,r['completed'],[(p['name'],p['accepted_steps'],p['active_samples'],p['first_fail']['reason'] if p['first_fail'] else None) for p in r['phases']],flush=True)
# Predeclare refinement of longest accepted operation, preferring actual both foot contact + release rather than time alone.
best=max(rows,key=lambda r:(r['completed'],sum(p['active_samples'][0] for p in r['phases']),sum(p['accepted_steps'] for p in r['phases'])));T=best['phase_T_s'];f=best['requested_preload_N'];sh=best['hip_target_shift_m'];r=trial(240,True,T,f,sh);r.update(phase_T_s=T,requested_preload_N=f,controller='matched finer');rows.append(r);print('fine',T,f,sh,r['completed'],[(p['name'],p['accepted_steps'],p['active_samples'],p['first_fail']['reason'] if p['first_fail'] else None) for p in r['phases']],flush=True)
(D/'R12-CONTROLLER.json').write_text(json.dumps(dict(scope='reduced 9-coordinate rigid contact; position target exactly floor, separate relative actuator preload, timing and hip shift comparison',results=rows,selection={'phase_T_s':T,'preload_N':f,'hip_shift_m':sh}),indent=2,default=lambda x:x.item())+'\n')
