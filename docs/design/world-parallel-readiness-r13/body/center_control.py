# Geometry-derived COM-centered single-support target, not an arbitrary stance coordinate reset.
import pathlib,json,numpy as np
D=pathlib.Path(__file__).resolve().parent;src=(D/'run.py').read_text().split('\nresults=[]\n')[0];exec(compile(src,str(D/'center_control.py'),'exec'))
CENTER=json.loads((D/'CENTER-CANDIDATES.json').read_text());old_plan=plan13

def plan13(kind):
 if not kind.startswith('com-'):return old_plan(kind)
 drop=float(kind.split('-')[1])/100;target=np.array(next(x['hip_target_m'] for x in CENTER['rows'] if abs(x['drop_m']-drop)<1e-12));ground=b1.copy();away=ground.copy();away[0]+=.006;up=away.copy();up[1]+=.01;mid=h1+np.array([.02,0,-.005]);lowmid=mid.copy();lowmid[1]=target[1]
 return [('settle',.6,h1,mid,ground,ground,0.,15.),('hold',.6,mid,mid,ground,ground,15.,15.),('lower',.6,mid,lowmid,ground,ground,15.,15.),('center',.9,lowmid,target,ground,away,15.,12.),('unload',.9,target,target,away,away,12.,0.),('lift',1.2,target,target,away,up,0.,0.)]
rows=[]
for kind,lim in [('com-2',0),('com-3',0),('com-2',20),('com-3',20)]:
 r=trial13(120,kind,lim);rows.append(r);print(kind,lim,r['completed'],[(p['name'],p['accepted_steps'],p['active_samples'],p['correction_steps'],p['first_fail']['reason'] if p['first_fail'] else None) for p in r['phases']],flush=True)
best=max(rows,key=lambda r:(r['completed'],sum(p['duration_s']*p['accepted_steps']/r['steps'] for p in r['phases'] if p['name']=='lift'),len(r['phases']),sum(p['accepted_steps']/r['steps'] for p in r['phases'])))
for n in [240,480]:
 r=trial13(n,best['plan'],best['correction_limit_N']);rows.append(r);print('refine',n,best['plan'],best['correction_limit_N'],r['completed'],[(p['name'],p['accepted_steps'],p['active_samples'],p['correction_steps'],p['first_fail']['reason'] if p['first_fail'] else None) for p in r['phases']],flush=True)
(D/'R13-CENTER-CONTROL.json').write_text(json.dumps(dict(scope='lower hip to preserve reach, then align COM above old patch from geometric root; actual forward control separate',results=rows,selected=dict(plan=best['plan'],correction_limit_N=best['correction_limit_N'])),indent=2,default=lambda x:x.item())+'\n')
