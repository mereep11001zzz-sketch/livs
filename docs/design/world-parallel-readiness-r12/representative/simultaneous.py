# Independent contact formulation for selected force-control candidate: angular balance and dissipative tangent constraints simultaneous.
import pathlib,json,ast
D=pathlib.Path(__file__).resolve().parent;B=D.parents[1]
co=(B/'parallel-r11/representative/coupled.py').read_text();tree=ast.parse(co);resolver=next(ast.literal_eval(x.value) for x in tree.body if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='resolver' for t in x.targets))
resolver=resolver.replace("fit=minimize(fun,z.x,jac=jac,method='SLSQP',constraints=[LinearConstraint(E,rhs,rhs),LinearConstraint(Bub,-np.inf,bub)],bounds=Bounds(lo,hi),options={'ftol':1e-11,'maxiter':80});", "fit=minimize(fun,z.x,jac=jac,method='SLSQP',constraints=[LinearConstraint(E,rhs,rhs),LinearConstraint(Bub,-np.inf,bub),{'type':'ineq','fun':lambda x:np.array([-((G@x)[3*i:3*i+3][[0,2]]@(u+W@x)[3*i:3*i+3][[0,2]]) for i in range(2)])}],bounds=Bounds(lo,hi),options={'ftol':1e-13,'maxiter':200});")
assert "'type':'ineq'" in resolver
cs=(D/'controller.py').read_text();patch=next(ast.literal_eval(x.value) for x in ast.parse(cs).body if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='patch' for t in x.targets))
marker="exec(compile(src,str(D/'run.py'),'exec'))"
addition="src=src.replace(\"('release',mid,mid,below,up)\",\"('unload',mid,h1,below,below),('release',h1,h1,below,up)\").replace(\"1. if name=='hold' else 1.-tramp\",\"1. if name=='hold' else (1.-tramp if name=='unload' else 0.)\").replace('completed=len(rows)==3','completed=len(rows)==len(phases)')\n"
addition+="src=src.replace('def trial(steps,redistribute,phase_T=',"+repr(resolver+"\ndef trial(steps,redistribute,phase_T=")+").replace('solve_contact(M,vfree,[gn,go],J,dt)','solve_coupled(M,af,vfree,dat,[Pnew,Pold],[gn,go],J,dt)').replace('detail=type(ex).__name__','detail=str(ex)')\n"
patch=patch.replace(marker,addition+marker)
base=(D/'run.py').read_text().split('\nbaseline=[]\n')[0];base=base.replace(marker,patch);exec(compile(base,str(D/'simultaneous.py'),'exec'))
r=trial(120,True,.6,15.,(.02,0,-.005));r.update(phase_T_s=.6,requested_preload_N=15.,controller='simultaneous angular/friction + unload');print(r['completed'],[(p['name'],p['accepted_steps'],p['active_samples'],p['first_fail']) for p in r['phases']],flush=True)
(D/'R12-SIMULTANEOUS.json').write_text(json.dumps(dict(scope='same selected force control; simultaneous angular momentum and individual tangent dissipation solve',results=[r]),indent=2,default=lambda x:x.item())+'\n')
