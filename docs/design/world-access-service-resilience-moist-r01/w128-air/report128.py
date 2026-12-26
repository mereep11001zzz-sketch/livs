import json,hashlib
from pathlib import Path
P=Path(__file__).parent
def read(p):return json.loads(p.read_text())
rows=[read(p) for p in sorted((P/'w127-baseline').glob('*.json'))]+[read(p) for p in sorted(P.glob('*-*.json')) if p.name.startswith(('muscl-','superbee-'))]
metrics=[]
for mode,method in [('native','muscl'),('projected','muscl'),('native','superbee')]:
    cases=sorted([r for r in rows if r['mode']==mode and r['method']==method and abs(r['dt']-.06*r['h']/200)<1e-12],key=lambda r:-r['h'])
    if len(cases)!=3:continue
    for k in ('net','cond','evap'):
        values=[r[k] for r in cases];d0=abs(values[1]-values[0]);d1=abs(values[2]-values[1]);rel=d1/max(abs(values[2]),1e-12)
        metrics.append(dict(mode=mode,method=method,metric=k,values=values,coarse_difference=d0,fine_difference=d1,fine_relative=rel,limited_pass=bool(d1<d0 and rel<=.1 and min(values)>0)))
half=next((r for r in rows if r['method']=='muscl' and r['mode']=='native' and r['h']==50 and r['dt']==.0075),None)
base=next(r for r in rows if r['method']=='muscl' and r['mode']=='native' and r['h']==50 and r['dt']==.015)
dt={k:dict(base=base[k],half=half[k],difference=abs(base[k]-half[k]),relative=abs(base[k]-half[k])/abs(half[k])) for k in ('net','cond','evap')} if half else {}
summary=dict(cases=rows,grid_comparisons=metrics,half_dt=dt,contact=[read(p) for p in sorted(P.glob('contact-*.json'))])
(P/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print('half',dt,'grid',[(x['mode'],x['method'],x['metric'],x['fine_relative'],x['limited_pass']) for x in metrics])
