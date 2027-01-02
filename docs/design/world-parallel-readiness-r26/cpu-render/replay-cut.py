#!/usr/bin/env python3
import pathlib,sys,json,hashlib,subprocess,shutil
C=pathlib.Path(sys.argv[1]).resolve();O=pathlib.Path(sys.argv[2]).resolve();E=C/'evidence';T=E/'r26-checks';out=O/'cuts';out.mkdir(exist_ok=True)
cases=[('moving-before-invalidation','protect26'),('route-invalidated','protect26'),('lowered','protect26'),('relifted','protect26')]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
checks=[];P=[]
files=('state.txt','state.txt.sha256','physical.bin','sync.bin','grasp.bin','safety.bin','contact.bin','fixture.txt','trace.jsonl','render-ledger.tsv','render-first.ppm','render-last.ppm','render-stats.json','task-stats.json')
for label,case in cases:
 fix=C/'input/general-open-r26-fixture.txt';first=out/(label+'-prefix');last=out/(label+'-suffix')
 for phase,kind in [('prefix','pre'),('suffix','post')]:
  name=f'{label}-{phase}';d=out/name;cmd=T/f'{label}-{kind}.txt';state='-' if phase=='prefix' else str(first/'state.txt');P.extend([cmd,fix])
  with (out/(name+'.log')).open('w') as log:subprocess.run([str(O/'native'),'--r26',str(fix),str(cmd),state,str(d),'1','0','1'],check=True,stdout=log,stderr=subprocess.STDOUT)
  for f in files+tuple(q.name for q in sorted((T/name).glob('plan-*.json'))):
   p=T/name/f;P.append(p);h=sha(p);assert h==sha(d/f),(name,f);checks.append({'case':name,'file':f,'sha256':h})
  shutil.copy2(d/'timing.csv',out/(name+'-timing.csv'))
 ref=E/case;assert sha(first/'render-last.ppm')==sha(last/'render-first.ppm') and sha(last/'render-last.ppm')==sha(ref/'render-last.ppm')
 assert (first/'trace.jsonl').read_bytes()+(last/'trace.jsonl').read_bytes()==(ref/'trace.jsonl').read_bytes()
 assert (first/'render-ledger.tsv').read_text().splitlines()+(last/'render-ledger.tsv').read_text().splitlines()[2:]==(ref/'render-ledger.tsv').read_text().splitlines()
 checks.append({'case':label,'file':'boundary+last PPM and joined trace/ledger','exact':True})
 shutil.rmtree(first);shutil.rmtree(last)
(out/'CUT-VERIFICATION.json').write_text(json.dumps({'checks':len(checks),'records':checks},indent=2)+'\n')
(out/'CUT-INPUT-LOCK.json').write_text(json.dumps({'root':'parallel-r26/contract','files':[{'path':str(p.relative_to(C)),'bytes':p.stat().st_size,'sha256':sha(p)}for p in sorted(set(P))]},indent=2)+'\n')
