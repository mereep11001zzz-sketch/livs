import pathlib,json,csv,sys,subprocess
r=pathlib.Path(__file__).parent;exe=pathlib.Path(sys.argv[1]).resolve();o=pathlib.Path(sys.argv[2]);o.mkdir(exist_ok=True,parents=True)
cases=list(csv.DictReader((r/'results/los-cases.tsv').open(),delimiter='\t'))
subprocess.run([str(exe),'--r23-los',str(r/'results/los-input.txt'),str(o/'los-native.jsonl')],check=True)
actual=[json.loads(l)for l in (o/'los-native.jsonl').read_text().splitlines()]
assert len(cases)==len(actual)
errors=[]
for a,b in zip(cases,actual):
 row=[int(a[k])for k in ('ax','az','bx','bz','xmin','zmin','xmax','zmax')]
 if b['input']!=row or b['hit']!=bool(int(a['expected_hit'])):errors.append(a)
summary={'cases':len(cases),'hits':sum(b['hit']for b in actual),'errors':errors,'old_corner':[x for x in actual if x['input']==[-500,-800,550,-450,-300,-650,-50,-550]]}
(o/'los-summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(summary);assert not errors
