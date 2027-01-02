#!/usr/bin/env python3
import json,csv,sys,statistics
from pathlib import Path
p=Path(sys.argv[1]);rows=list(csv.DictReader((p/'timing.csv').open()));checks=json.loads((p/'checks.json').read_text())
def q95(x):
 x=sorted(x);a=(len(x)-1)*.95;i=int(a);return x[i]+(x[min(i+1,len(x)-1)]-x[i])*(a-i)
groups={}
for row in rows:
 key=(int(row['scenario']),row['mode'],int(row['repeat']));groups.setdefault(key,[]).append(row)
result={}
for s in checks['scenarios']:
 n=s['scenario'];result[n]={}
 for m in ('adaptive','rank','duplicate'):
  q=[]
  for key,r in groups.items():
   if key[:2]!=(n,m):continue
   assert len(r)==s['frames']
   q.append({'repeat':key[2],'frames':len(r),'cpu_mean_ms':statistics.mean(float(x['cpu_ms']) for x in r),'wall_p95_ms':q95([float(x['wall_ms']) for x in r])})
  result[n][m]={'runs':q,'median_cpu_mean_ms':statistics.median(x['cpu_mean_ms'] for x in q),'median_wall_p95_ms':statistics.median(x['wall_p95_ms'] for x in q)}
Path(sys.argv[2]).write_text(json.dumps({'scope':'isolated render from exact committed ledger; not full runtime or product FPS','raw_frame_comparisons':sum(x['frames']*3 for x in checks['scenarios']),'errors':checks['total_errors'],'timing':result},indent=2)+'\n')
