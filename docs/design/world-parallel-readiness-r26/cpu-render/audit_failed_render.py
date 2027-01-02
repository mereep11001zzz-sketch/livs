#!/usr/bin/env python3
"""Selected real failed-attempt contact frames, kept separate from canonical pass counts."""
import pathlib,csv,sys,subprocess,os,json,tempfile,hashlib
E=pathlib.Path(sys.argv[1]);bench=pathlib.Path(sys.argv[2]).resolve();out=pathlib.Path(sys.argv[3]);result=[]
with tempfile.TemporaryDirectory()as t:
 t=pathlib.Path(t)
 for n in ('initial-main26','initial-protect26','initial-strict-onset26','second-protect26'):
  d=E/n;r=list(csv.DictReader((d/'render-ledger.tsv').open(),delimiter='\t'))
  picks=[('first',r[0]),('last',r[-1]),('peak_bench',max(r,key=lambda v:float(v['state128'])))]
  for kind,row in picks:
   p=t/(n+'-'+kind+'.tsv')
   with p.open('w',newline='')as f:w=csv.DictWriter(f,fieldnames=row,delimiter='\t',lineterminator='\n');w.writeheader();w.writerow(row)
   q=t/(n+'-'+kind)
   subprocess.run([str(bench),str(p),str(q),str(d/'fixture.txt')],check=True,env={**os.environ,'R26_ENDPOINT_ONLY':'1'})
   pp=list(q.glob('frame-*.ppm'));assert len(pp)==1
   h=hashlib.sha256(pp[0].read_bytes()).hexdigest()
   endpoint=kind in ('first','last')
   if endpoint:assert pp[0].read_bytes()==(d/f'render-{kind}.ppm').read_bytes()
   result.append({'case':n,'kind':kind,'tick':int(row['tick']),'ppm_sha256':h,'actual_native_ppm_exact':endpoint,'check':json.loads((q/'checks.json').read_text())})
out.write_text(json.dumps(result,indent=2)+'\n');print(len(result))
