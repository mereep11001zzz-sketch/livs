# Time-resolution-consistent velocity objective: scaling weight by inverse step duration (relative to 120 subdivisions).
import pathlib,json
D=pathlib.Path(__file__).resolve().parent;src=(D/'scaled.py').read_text().split('\nresults=[]\n')[0]
# scaled.py nests tracked.py source; modify tracked.py text before it is executed, not physical tolerances.
marker="src=(D/'tracked.py').read_text().split('\\nresults=[]\\n')[0]"
assert marker in src;src=src.replace(marker,marker+"\nsrc=src.replace('safe,q,track,1500.)','safe,q,track,1500.*n/120)')")
exec(compile(src,str(D/'normalized.py'),'exec'))
results=[]
for n in [480,240,120]:
 r=ext_trial(n,'bridge',20);results.append(r);print(n,r['completed'],r['terminal_hold_pass'],[(p['name'],p['accepted_steps'],p['active_samples'],p['max_correction_N'],p['first_fail']) for p in r['phases']],flush=True);(D/f'R14-NORMALIZED-{n}.json').write_text(json.dumps(r,indent=2,default=lambda x:x.item())+'\n')
(D/'R14-NORMALIZED.json').write_text(json.dumps(dict(scope='velocity row conditioning plus inverse-resolution tracking weight, same force bounds/geometry/terminal criteria',results=results,selected=dict(case='bridge',limit_N=20)),indent=2,default=lambda x:x.item())+'\n')
