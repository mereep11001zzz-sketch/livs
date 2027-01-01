# Run only targeted temporal refinements, preserving original run and acceptance thresholds.
import pathlib,json
D=pathlib.Path(__file__).resolve().parent
source=(D/'run.py').read_text();base=source.split('\nresults=[]\n')[0];exec(compile(base,str(D/'run.py'),'exec'))
rows=[]
for mult,steps in [(2,48),(4,48),(4,96)]:
 r=run_route(.04,mult,steps);rows.append(r);print(mult,steps,r['completed'],r['phases'][-1]['first_fail'],flush=True)
(D/'R09-REFINEMENT.json').write_text(json.dumps(rows,indent=2)+'\n')
