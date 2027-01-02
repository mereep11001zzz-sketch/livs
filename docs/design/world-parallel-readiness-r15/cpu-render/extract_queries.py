#!/usr/bin/env python3
from pathlib import Path
import json,sys
C=Path(sys.argv[1]);R=Path(sys.argv[2]);R.mkdir(parents=True,exist_ok=True)
for n in ['A-alt78','A-hidden','A-blocked','A-expired','A-permission','A-no-progress']:
 p=C/'evidence'/n/'trace.jsonl';q=[]
 for l in p.read_text().splitlines():
  d=json.loads(l);v=d.get('route')
  if v:q.append([v['tick'],*v['heading'],v['known'],v['unknown'],v['occluded'],v['grid_hash']])
 (R/(n+'.queries.tsv')).write_text(''.join('\t'.join(map(str,x))+'\n' for x in q))
