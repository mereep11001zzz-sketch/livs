#!/usr/bin/env python3
"""Matched two-repeat CPU physical tick profiles; state equality against final native baseline."""
from pathlib import Path
import sys,subprocess,json,hashlib,csv,statistics
C=Path(sys.argv[1]).resolve();O=Path(sys.argv[2]).resolve();ref=C/'evidence/A-coop20';dest=O/'paired';dest.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
files=('trace.jsonl','render-ledger.tsv','state.txt','state.txt.sha256','physics10.bin','physics19.bin','slot.bin','coop.bin','task-stats.json','render-first.ppm','render-last.ppm')
orders=[('adaptive',1,2),('rank',1,1),('duplicate',1,0),('full',0,2)]
runs=[]
for rep in range(2):
 for k in range(4):
  p,renderer,policy=orders[(k+rep*2)%4];d=dest/f'{p}-{rep}';
  with (dest/f'{p}-{rep}.log').open('w') as log:subprocess.run([str(O/'native'),'--r20',str(C/'w142-r20/FX01-original.glb'),str(C/'input/A-alt78.glb'),str(C/'input/A-alt78-fixture.tsv'),str(C/'input/A-coop-r20.txt'),'-',str(d),'0','1','1','0',str(renderer),'2',str(policy)],stdout=log,stderr=subprocess.STDOUT,check=True)
  for f in files:assert sha(d/f)==sha(ref/f),(p,rep,f)
  old=0;phys=[];ctrl=[]
  for row in csv.DictReader((d/'timing.csv').open()):
   t=int(row['tick']);(phys if t>old else ctrl).append(row);old=t
  def p95(xs):
   xs=sorted(xs);u=(len(xs)-1)*.95;i=int(u);return xs[i]+(xs[min(i+1,len(xs)-1)]-xs[i])*(u-i)
  runs.append({'policy':p,'repeat':rep,'checks':len(files),'physical_ticks':len(phys),'nonadvance':len(ctrl),'cpu_total_mean_ms':statistics.mean(float(x['total_cpu_ms']) for x in phys),'cpu_render_mean_ms':statistics.mean(float(x['render_cpu_ms']) for x in phys),'wall_total_p95_ms':p95([float(x['total_wall_ms']) for x in phys]),'timing_sha256':sha(d/'timing.csv')})
summary={}
for p,_,_ in orders:
 summary[p]={k:statistics.median(x[k] for x in runs if x['policy']==p) for k in ('cpu_total_mean_ms','cpu_render_mean_ms','wall_total_p95_ms')}
(dest/'PAIRED-VERIFICATION.json').write_text(json.dumps({'runs':runs,'checks':sum(x['checks'] for x in runs),'median':summary,'scope':'CPU actual physical ticks only, render validation disabled, no product FPS claim'},indent=2)+'\n')
