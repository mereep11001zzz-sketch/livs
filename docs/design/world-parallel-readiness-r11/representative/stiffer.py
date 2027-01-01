# Explicit stiffness sensitivity, same inputs and thresholds; not measured stiffness.
import pathlib,json
D=pathlib.Path(__file__).resolve().parent
src=(D/'run.py').read_text().split('\nresults11=[]\n')[0].replace('k=1e8,c=25000.','k=1e9,c=25000.')
exec(compile(src,str(D/'run.py'),'exec'))
results=[]
for n in [120,240]:
 r=trial(n,True);results.append(r);print(n,r['completed'],r['phases'][-1]['first_fail'],r['events'],flush=True)
(D/'R11-STIFFER.json').write_text(json.dumps(dict(scope='arbitrary stiffness sensitivity 1e9 N/m, same damping, same acceptance',controls=controls11,results=results),indent=2,default=lambda x:x.item())+'\n')
