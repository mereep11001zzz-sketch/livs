"""W109 17 and 5 contrasts + W110 30 frozen tests, same old T; new P from transport."""
import numpy as np,json,ast,subprocess,hashlib,sys
from pathlib import Path
P=Path('w139-hydro');DEST=Path(sys.argv[2]) if len(sys.argv)>2 else P;DEST.mkdir(exist_ok=True,parents=True);S=P/'source';c=np.load('w137-hydro/source/climate-candidate.npz');x=np.load(Path(sys.argv[1]) if len(sys.argv)>1 else P/'moist-enthalpy-land-arrays.npz');L=x['land_fraction'];R=1250.
lon=(np.arange(600)+.5)*.6-180;lat=np.degrees(np.arcsin(1-2*(np.arange(300)+.5)/300));X,Y=np.meshgrid(lon,lat)
def xyz(lo,la):
 lo,la=np.broadcast_arrays(np.radians(lo),np.radians(la));return np.stack([np.cos(la)*np.cos(lo),np.cos(la)*np.sin(lo),np.sin(la)],axis=-1)
Q=xyz(X,Y);tree=ast.parse(Path('w136-hydro/source/W109-build-global-climate.py').read_text())
def get(n):return next(ast.literal_eval(t.value) for t in tree.body if isinstance(t,ast.Assign) and any(isinstance(k,ast.Name) and k.id==n for k in t.targets))
targets=get('targets');contrasts=get('contrasts')
cases=[k[:-7] for k in x.files if k.endswith('_precip')]
cases=['archive_W109_L','W137_baseline']+[k for k in cases if k not in ['archive_W109_L','W137_baseline']]; cases=[k for k in cases if k==sys.argv[3]] if len(sys.argv)>3 else cases
paths=[];out={}
for name in cases:
 if name=='archive_W109_L':pr=c['precip']
 elif name=='W137_baseline':
  pr=c['precip'].copy();mask=L>0;pr[:,mask]=x['W137_baseline_land_P'][:,mask]/L[mask]
 else:pr=x[name+'_precip']
 T=x[name+'_temperature'] if name+'_temperature' in x else c['temperature']
 landT=c['land_temperature']+(T-c['temperature'])
 f=S/(name+'_P_T.npz');np.savez_compressed(f,precip=pr,land_temperature=landT);paths.append(str(f))
 rows=[]
 for k,n,lo,la,rad,spec in targets:
  d=2*R*np.arcsin(np.clip(np.linalg.norm(Q-xyz(lo,la),axis=-1)/2,0,1));sel=(d<=rad)&(L>=.5)
  ps=np.array([np.average(v[sel],weights=L[sel]) for v in pr]);ts=np.array([np.average(v[sel],weights=L[sel]) for v in T])
  vals={'p':float(ps.sum()),'p_min':float(ps.min()),'warm':float(ts.max()),'cold':float(ts.min()),'summer_winter_ratio':float(ps[1]/max(ps[3],.1))}
  ch={k2:bool(aa<=vals[k2]<=bb) for k2,(aa,bb) in spec.items()};rows.append(dict(id=k,values=vals,checks=ch,passed=all(ch.values())))
 by={q['id']:q['values'] for q in rows};cr=[]
 for n,a,b,k,v in contrasts:
  z=by[a]['p']/max(.1,by[b]['p']) if k=='p' else by[a]['warm']-by[b]['warm'];cr.append(dict(name=n,actual=z,threshold=v,passed=z>=v))
 out[name]={'old17':sum(q['passed'] for q in rows),'old5_contrasts':sum(q['passed'] for q in cr),'regions':rows,'contrasts':cr}
subprocess.run(['python','w137-hydro/source/W110-evaluate.py','--groups','w136-hydro/source/W110-groups.json','--criteria','w136-hydro/source/W110-criteria.json','--output',str(DEST/'W110-heldout-regression.json'),*paths],check=True)
qa=json.loads((DEST/'W110-heldout-regression.json').read_text())
for name,q in zip(cases,qa['results']):
 out[name]['new5_heldout']={k:{'passed':r['passed'],'count':r['count'],'failed':[v['id'] for v in r['checks'] if not v['pass']]} for k,r in q['split_results'].items()}
(DEST/'regional-regression.json').write_text(json.dumps(dict(results=out,status='W109 baseline fixed T; enthalpy candidates prognostic temperature anomaly; W110 old geography; fixed/projected old wind, one-year only; no W129 adoption'),ensure_ascii=False,indent=2))
print([(k,q['old17'],q['old5_contrasts'],q['new5_heldout']['heldout']['passed']) for k,q in out.items()])
