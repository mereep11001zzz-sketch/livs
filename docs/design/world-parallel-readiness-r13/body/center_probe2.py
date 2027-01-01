import pathlib,json,numpy as np
from scipy.optimize import root
D=pathlib.Path(__file__).resolve().parent;src=(D/'run.py').read_text().split('\nresults=[]\n')[0];exec(compile(src,str(D/'center_probe2.py'),'exec'))
oldP,_=foot_bounds(np.r_[h1,b1,A],True);goal=oldP[:,[0,2]].mean(0);away=b1.copy();away[0]+=.006;rows=[]
for drop in [.005,.01,.02,.03,.04]:
 h=h1.copy();h[1]-=drop
 def obj(x):
  a=h.copy();a[[0,2]]=x;st=childstate(a,[A,away],p,pa);return st['com'][[0,2]]-goal if st is not None else np.array([1.,1.])
 for x0 in [h1[[0,2]],np.array([.55,.08]),np.array([.54,.06])]:
  sol=root(obj,x0);a=h.copy();a[[0,2]]=sol.x;st=childstate(a,[A,away],p,pa)
  if st is not None and np.linalg.norm(sol.fun)<1e-6:
   geo=[dict(clearance_lower_m=Q4.exact_space(st,o)[0],foot_collision=Q4.exact_space(st,o)[3]) for o in obs]; rows.append(dict(drop_m=drop,hip_target_m=a.tolist(),COM_xz_m=st['com'][[0,2]].tolist(),residual_m=sol.fun.tolist(),geometry=geo,pass_=all(g['clearance_lower_m']>=-.001 and g['foot_collision']==[] for g in geo),reach_margin_m=st['reach_margin']));break
 print(drop,rows[-1] if rows and rows[-1]['drop_m']==drop else 'no candidate',flush=True)
(D/'CENTER-CANDIDATES.json').write_text(json.dumps(dict(scope='geometric target candidates, not actual dynamic body',goal_xz_m=goal.tolist(),rows=rows),indent=2)+'\n')
