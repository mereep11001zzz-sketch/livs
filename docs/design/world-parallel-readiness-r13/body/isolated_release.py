# Separate foot clearance sliding/braking from unloading; no new geometry or coordinate reset.
import pathlib,json,numpy as np
D=pathlib.Path(__file__).resolve().parent;src=(D/'run.py').read_text().split('\nresults=[]\n')[0];exec(compile(src,str(D/'isolated_release.py'),'exec'));old_plan=plan13

def plan13(kind):
 if not kind.startswith('isolate'):return old_plan(kind)
 ground=b1.copy();away=ground.copy();away[0]+=.006;up=away.copy();up[1]+=.01;mid=h1+np.array([.02,0,-.005]);center=mid.copy()
 # Allow mild downward hip change before moving foot if requested, keeping load through a separate hold phase.
 center[1]-=.015 if kind.endswith('low') else 0.
 return [('settle',.6,h1,mid,ground,ground,0.,15.),('hold',.6,mid,mid,ground,ground,15.,15.),('clearance',.9,mid,center,ground,away,15.,15.),('brake',.6,center,center,away,away,15.,15.),('unload',.9,center,center,away,away,15.,0.),('lift',1.2,center,center,away,up,0.,0.)]
rows=[]
for kind,lim in [('isolate',0),('isolate-low',0),('isolate-low',20)]:
 r=trial13(120,kind,lim);rows.append(r);print(kind,lim,r['completed'],[(p['name'],p['accepted_steps'],p['active_samples'],p['correction_steps'],p['first_fail']['reason'] if p['first_fail'] else None) for p in r['phases']],flush=True)
best=max(rows,key=lambda r:(r['completed'],sum(p['duration_s']*p['accepted_steps']/r['steps'] for p in r['phases'] if p['name']=='lift'),len(r['phases']),sum(p['accepted_steps']/r['steps'] for p in r['phases'])))
for n in [240,480]:
 r=trial13(n,best['plan'],best['correction_limit_N']);rows.append(r);print('refine',n,best['plan'],best['correction_limit_N'],r['completed'],[(p['name'],p['accepted_steps'],p['active_samples'],p['correction_steps'],p['first_fail']['reason'] if p['first_fail'] else None) for p in r['phases']],flush=True)
(D/'R13-ISOLATED-RELEASE.json').write_text(json.dumps(dict(scope='clearance and braking under preload before unload, separate physical control comparison',results=rows,selected=dict(plan=best['plan'],correction_limit_N=best['correction_limit_N'])),indent=2,default=lambda x:x.item())+'\n')
