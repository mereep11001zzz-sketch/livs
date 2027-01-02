#!/usr/bin/env python3
import argparse,csv,hashlib,json,statistics,math
from pathlib import Path
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def q(xs,f):
 xs=sorted(xs);u=(len(xs)-1)*f;i=int(u);return xs[i]+(xs[min(i+1,len(xs)-1)]-xs[i])*(u-i)
def summary(x):return {'mean':statistics.mean(x),'p50':q(x,.5),'p95':q(x,.95),'max':max(x),'sum':sum(x)}
p=argparse.ArgumentParser();p.add_argument('--evidence',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--profile',action='append',required=True)
a=p.parse_args();out={}
for n in a.profile:
 d=a.evidence/n;meta=json.loads((d/'render-stats.json').read_text());rows=list(csv.DictReader((d/'timing.csv').open()));ticks=[int(x['tick']) for x in rows];assert rows and all(b in (a,a+1) for a,b in zip(ticks,ticks[1:]))
 # The actual timing rows include nonadvancing scheduler/control commands; classify using previous physical tick.
 old=int((d/'render-ledger.tsv').read_text().splitlines()[1].split('\t')[0]);physical=[];control=[]
 for row in rows:
  t=int(row['tick']);(physical if t>old else control).append(row);old=t
 info={'metadata':meta,'rows':len(rows),'physical_steps':len(physical),'nonadvancing_commands':len(control),'timed_frames':sum(int(r['render_frames']) for r in rows),'timing_sha256':sha(d/'timing.csv')}
 for subset,rs in (('physical',physical),('nonadvancing',control),('all',rows)):
  if not rs:continue
  info[subset]={}
  for unit in ('cpu','wall'):
   total=[float(r[f'total_{unit}_ms']) for r in rs];render=[float(r[f'render_{unit}_ms']) for r in rs]
   assert all(math.isfinite(x) and x>=0 for x in total+render)
   info[subset][unit]={'total_ms':summary(total),'render_ms':summary(render),'nonrender_ms':summary([x-y for x,y in zip(total,render)])}
 out[n]=info
a.out.write_text(json.dumps({'scope':'native physical tick and nonadvancing command separated; no product FPS','profiles':out},indent=2)+'\n')
