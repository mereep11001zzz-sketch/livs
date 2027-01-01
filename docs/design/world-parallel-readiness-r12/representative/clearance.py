# Distinct geometric control, not geometry change: unload while moving the new foot target +6mm away from platform edge.
import pathlib,json,ast
D=pathlib.Path(__file__).resolve().parent
cs=(D/'controller.py').read_text();patch=next(ast.literal_eval(x.value) for x in ast.parse(cs).body if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='patch' for t in x.targets));marker="exec(compile(src,str(D/'run.py'),'exec'))"
addition="src=src.replace(\"mid=h1+shift;phases=\",\"mid=h1+shift;away=below.copy();away[0]+=.006;up_away=up.copy();up_away[0]+=.006;phases=\").replace(\"('release',mid,mid,below,up)\",\"('unload',mid,h1,below,away),('release',h1,h1,away,up_away)\").replace(\"1. if name=='hold' else 1.-tramp\",\"1. if name=='hold' else (1.-tramp if name=='unload' else 0.)\").replace('completed=len(rows)==3','completed=len(rows)==len(phases)')\n"
patch=patch.replace(marker,addition+marker);base=(D/'run.py').read_text().split('\nbaseline=[]\n')[0];base=base.replace(marker,patch);exec(compile(base,str(D/'clearance.py'),'exec'))
rows=[]
for n in [120,240]:
 r=trial(n,True,.6,15.,(.02,0,-.005));r.update(phase_T_s=.6,requested_preload_N=15.,controller='unload hip return and 6mm forward foot target');rows.append(r);print(n,r['completed'],[(p['name'],p['accepted_steps'],p['active_samples'],p['first_fail']['reason'] if p['first_fail'] else None) for p in r['phases']],r['events'],flush=True)
(D/'R12-CLEARANCE.json').write_text(json.dumps(dict(scope='selected force ramp + unload clearance target +6mm, same geometry and acceptance, no actual clipping',results=rows),indent=2,default=lambda x:x.item())+'\n')
