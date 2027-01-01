# Add explicit tangential nonpositive work constraints; do not relax acceptance or overwrite earlier simultaneous solve.
import pathlib
D=pathlib.Path(__file__).resolve().parent
src=(D/'coupled.py').read_text()
src=src.replace("fit=minimize(fun,z.x,jac=jac,method='SLSQP',constraints=[LinearConstraint(E,rhs,rhs),LinearConstraint(Bub,-np.inf,bub)],bounds=Bounds(lo,hi),options={'ftol':1e-11,'maxiter':80});", "fit=minimize(fun,z.x,jac=jac,method='SLSQP',constraints=[LinearConstraint(E,rhs,rhs),LinearConstraint(Bub,-np.inf,bub),{'type':'ineq','fun':lambda x:np.array([-((G@x)[3*i:3*i+3][[0,2]]@(u+W@x)[3*i:3*i+3][[0,2]]) for i in range(2)])}],bounds=Bounds(lo,hi),options={'ftol':1e-13,'maxiter':200});")
src=src.replace("R11-COUPLED-CORNER.json","R11-DISSIPATIVE.json").replace("simultaneous corner impulse and active set, moment conservation, conservative friction, both feet free","simultaneous corner impulse active set plus explicit per-foot dissipative tangent work constraints")
exec(compile(src,str(D/'coupled.py'),'exec'))
