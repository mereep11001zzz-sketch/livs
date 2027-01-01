# Independent pre-centered fixture: separate start condition, not a continuation or a teleport within the R12 operation.
import pathlib,json,numpy as np
D=pathlib.Path(__file__).resolve().parent;src=(D/'run.py').read_text().split('\nresults=[]\n')[0];exec(compile(src,str(D/'centered_fixture.py'),'exec'));C=json.load(open(D/'CENTER-CANDIDATES.json'));target=np.array(next(x['hip_target_m'] for x in C['rows'] if abs(x['drop_m']-.03)<1e-12));ground=b1.copy();ground[0]+=.006;up=ground.copy();up[1]+=.01;qstart=np.r_[target,ground,A];vstart=np.zeros(9)
# Starting center uses true R12 fixed fixture geometry; both feet at respective support planes, zero velocity. Initial active labels both valid here.
src2=(D/'run.py').read_text().split('\nresults=[]\n')[0] # no reexecution; replace trial function source's initial state flag via recompile of the function only.
import ast
node=next(x for x in ast.parse(src2).body if isinstance(x,ast.FunctionDef) and x.name=='trial13');ftext=ast.get_source_segment(src2,node).replace('active=[False,True]','active=[True,True]');exec(compile(ftext,str(D/'centered_fixture.py'),'exec'))
def plan13(kind):return [('hold',.6,target,target,ground,ground,12.,12.),('unload',.9,target,target,ground,ground,12.,0.),('lift',1.2,target,target,ground,up,0.,0.)]
rows=[]
for lim in [0,20]:
 r=trial13(120,'precentered-fixture',lim);rows.append(r);print(120,lim,r['completed'],[(p['name'],p['accepted_steps'],p['active_samples'],p['correction_steps'],p['first_fail']['reason'] if p['first_fail'] else None) for p in r['phases']],flush=True)
best=max(rows,key=lambda r:(r['completed'],sum(p['duration_s']*p['accepted_steps']/r['steps'] for p in r['phases'] if p['name']=='lift'),len(r['phases']),sum(p['accepted_steps']/r['steps'] for p in r['phases'])))
for n in [240,480]:
 r=trial13(n,'precentered-fixture',best['correction_limit_N']);rows.append(r);print('refine',n,best['correction_limit_N'],r['completed'],[(p['name'],p['accepted_steps'],p['active_samples'],p['correction_steps'],p['first_fail']['reason'] if p['first_fail'] else None) for p in r['phases']],flush=True)
(D/'R13-CENTERED-FIXTURE.json').write_text(json.dumps(dict(scope='independent initial static COM-centered fixture; no claim of reaching it from R12; actual integrated hold/unload/lift',initial_q=qstart.tolist(),initial_v=vstart.tolist(),results=rows,selected_limit_N=best['correction_limit_N']),indent=2,default=lambda x:x.item())+'\n')
