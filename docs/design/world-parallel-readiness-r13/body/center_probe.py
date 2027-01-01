import pathlib,json,numpy as np
from scipy.optimize import root
D=pathlib.Path(__file__).resolve().parent;src=(D/'run.py').read_text().split('\nresults=[]\n')[0];exec(compile(src,str(D/'center_probe.py'),'exec'))
oldP,_=foot_bounds(np.r_[h1,b1,A],True);target=oldP[:,[0,2]].mean(0);away=b1.copy();away[0]+=.006
# Center of mass must be above support patch but knee reach, geometry and joint branches remain unchanged.
def output(x):
 h=h1.copy();h[[0,2]]=x;st=childstate(h,[A,away],p,pa);return st['com'][[0,2]]-target if st else np.array([1.,1.])
sol=root(output,h1[[0,2]]);h=h1.copy();h[[0,2]]=sol.x;st=childstate(h,[A,away],p,pa);print('root',sol.success,sol.x,h,'support target',target,'COM',st['com'] if st else None,'res',sol.fun);print([Q4.exact_space(st,o)[:2] for o in obs] if st else None)
(D/'CENTER-TARGET.json').write_text(json.dumps(dict(scope='geometric single-support target only',converged=bool(sol.success),target_com_xz_m=target.tolist(),hip_target_m=h.tolist(),residual_m=sol.fun.tolist(),geometry=[dict(clearance_lower_m=Q4.exact_space(st,o)[0],foot_collision=Q4.exact_space(st,o)[3]) for o in obs] if st else []),indent=2)+'\n')
