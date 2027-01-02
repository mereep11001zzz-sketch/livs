# Independent swept-box tests with known interior collision and separated paths.
import pathlib,json,numpy as np
D=pathlib.Path(__file__).resolve().parent;src=(D/'continuous.py').read_text().split('\nrows=[]\n')[0];exec(compile(src,str(D/'sweep_controls.py'),'exec'))
a=np.array([0.,.5,0.]);b=np.array([1.,.5,0.]);obs1=[('known_crossing',np.array([.45,.45,-.1]),np.array([.55,.55,.1]))];obs2=[('far',np.array([.45,.7,-.1]),np.array([.55,.8,.1]))];tests=[]
for name,o,exp in [('interior_sweep_collision',obs1,True),('vertically_separated',obs2,False)]:
 x=swept_foot(a,b,o);tests.append(dict(name=name,expected=exp,observed=bool(x),pass_=bool(x)==exp,evidence=x))
(D/'R14-SWEEP-CONTROLS.json').write_text(json.dumps(dict(controls=tests),indent=2)+'\n');print(tests)
