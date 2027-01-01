import pathlib,json
D=pathlib.Path(__file__).resolve().parent
src=(D/'controller.py').read_text().split('\nCASES=')[0]
marker="exec(compile(src,str(D/'run.py'),'exec'))"+chr(34)*3
addition="src=src.replace(\"('release',mid,mid,below,up)\",\"('unload',mid,h1,below,below),('release',h1,h1,below,up)\").replace(\"1. if name=='hold' else 1.-tramp\",\"1. if name=='hold' else (1.-tramp if name=='unload' else 0.)\").replace('completed=len(rows)==3','completed=len(rows)==len(phases)')\n"
assert marker in src;src=src.replace(marker,addition+marker)
exec(compile(src,str(D/'release.py'),'exec'))
rows=[]
for T,n in [(.6,120),(.6,240),(1.2,240)]:
 r=trial(n,True,T,15.,(.02,0,-.005));r.update(phase_T_s=T,requested_preload_N=15.,controller='unload with hip return then lift');rows.append(r);print(T,n,r['completed'],[(p['name'],p['accepted_steps'],p['active_samples'],p['first_fail']['reason'] if p['first_fail'] else None) for p in r['phases']],r['events'],flush=True)
(D/'R12-RELEASE.json').write_text(json.dumps(dict(scope='force ramp and explicit unload with hip return then lift; independent candidate, no pose correction',results=rows),indent=2,default=lambda x:x.item())+'\n')
