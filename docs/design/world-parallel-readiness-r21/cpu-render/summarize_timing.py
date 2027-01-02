#!/usr/bin/env python3
from pathlib import Path
import csv,json,statistics,sys,math
R=Path(sys.argv[1]);C=Path(sys.argv[2]);O=Path(sys.argv[3])
def q(x,f):
 x=sorted(x);p=(len(x)-1)*f;i=int(p);return x[i]+(x[min(i+1,len(x)-1)]-x[i])*(p-i)
def stats(x):return {'n':len(x),'mean':statistics.mean(x),'p95':q(x,.95),'max':max(x),'sum':sum(x)}
paired=[]
for p in sorted((R/'results').glob('native-*')):
 f=p/'timing.csv'
 if not f.is_file()or p.name in ('native-mode0','native-mode2'):continue
 for r in csv.DictReader(f.open()):
  if float(r['baseline_cpu_ms'])>0:paired.append((p.name,r))
res={}
for m in range(3):
 r=[x for n,x in paired if int(x['mode'])==m]
 res[str(m)]={k:stats([float(x[k]) for x in r]) for k in ('optimized_cpu_ms','optimized_wall_ms','baseline_cpu_ms','baseline_wall_ms')}
 res[str(m)]['matched_cpu_speedup']=res[str(m)]['baseline_cpu_ms']['sum']/res[str(m)]['optimized_cpu_ms']['sum']
native={}
for n in ('r21-normal-live','r21-normal-double','support-normal21','r21-geometry','r21-instant'):
 d=C/'evidence'/n;r=list(csv.DictReader((d/'timing.csv').open()));a=[x for x in r if int(x['advanced'])];b=[x for x in r if not int(x['advanced'])]
 native[n]={'physical_ticks':len(a),'nonadvance_commands':len(b),'timed_frames':sum(int(x['frames'])for x in a),'physical_wall_ms':{k:stats([float(x[k])for x in a]) for k in ('authority_physics_wall_ms','render_wall_ms')},'scope':'render_wall_ms includes trace/ledger I/O in D implementation; no product FPS'}
O.write_text(json.dumps({'matched_isolated':res,'native':native},indent=2)+'\n')
